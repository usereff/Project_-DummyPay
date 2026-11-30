
import hashlib
import inspect
import json
import os
import platform
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pytest

from utilities.reporting.sanitization import sanitize_report_data


# Markers that we want to display in the dashboard
KNOWN_MARKERS = {
    "smoke",
    "regression",
    "positive",
    "negative",
    "high",
    "medium",
    "low",
    "api",
}

def _safe_node_id(nodeid):
    parts = nodeid.split("::")
    test_name = parts[-1]
    function_name = test_name.split("[", 1)[0]
    if function_name != test_name:
        function_name = f"{function_name}[parameters]"
    parts[-1] = function_name
    return "::".join(parts)


def pytest_runtest_logreport(report):
    """Collect reports from all test execution phases."""

    # Access the plugin's active session data
    data = _dashboard_data

    if data is None:
        return

    data["tests"][report.nodeid].append({
        "phase": report.when,
        "outcome": report.outcome,
        "duration": report.duration,
        "error": str(report.longrepr) if report.failed else None,
        "wasxfail": getattr(report, "wasxfail", None),
        "markers": [
            marker
            for marker in KNOWN_MARKERS
            if marker in report.keywords
        ],
    })


_dashboard_data = None


def pytest_sessionstart(session):
    """Initialize dashboard data at the beginning of the test session."""

    global _dashboard_data

    _dashboard_data = {
        "started_at": datetime.now().astimezone().isoformat(),
        "tests": defaultdict(list),
        "descriptions": {},
    }


def pytest_collection_modifyitems(session, config, items):
    """Keep test documentation with each result for issue reports."""

    if _dashboard_data is None:
        return

    _dashboard_data["descriptions"] = {
        item.nodeid: inspect.getdoc(getattr(item, "obj", None)) or ""
        for item in items
    }


def _build_test_results(raw_tests, descriptions=None):
    """Convert individual phase reports into one result per test."""

    results = []

    for nodeid, phases in raw_tests.items():
        outcomes = [phase["outcome"] for phase in phases]

        xfail_reason = next(
            (phase["wasxfail"] for phase in phases if phase["wasxfail"]),
            None,
        )

        strict_xpass = any(
            phase["outcome"] == "failed" and phase["wasxfail"]
            for phase in phases
        )

        if strict_xpass:
            status = "xpassed"
        elif "failed" in outcomes:
            status = "failed"
        elif xfail_reason:
            status = "xfailed"
        elif "skipped" in outcomes:
            status = "skipped"
        else:
            status = "passed"

        markers = sorted({
            marker
            for phase in phases
            for marker in phase["markers"]
        })

        errors = [
            phase["error"]
            for phase in phases
            if phase["error"]
        ]

        safe_nodeid = _safe_node_id(nodeid)
        test_file = safe_nodeid.split("::")[0]
        test_name = safe_nodeid.split("::")[-1]

        test = {
            "test_id": safe_nodeid,
            "test_key": hashlib.sha256(
                safe_nodeid.encode("utf-8")
            ).hexdigest(),
            "test_name": test_name,
            "file": test_file,
            "module": Path(test_file).stem,
            "status": status,
            "duration": round(
                sum(phase["duration"] for phase in phases), 3
            ),
            "markers": markers,
            "test_type": [
                marker for marker in markers
                if marker in {"smoke", "regression", "api"}
            ],
            "category": [
                marker for marker in markers
                if marker in {"positive", "negative"}
            ],
            "priority": next(
                (
                    marker for marker in ("high", "medium", "low")
                    if marker in markers
                ),
                "unassigned",
            ),
            "severity": (
                "medium"
                if status in {"failed", "xfailed", "xpassed"}
                else "unassigned"
            ),
            "error": errors[0] if errors else None,
            "xfail_reason": xfail_reason,
            "description": (descriptions or {}).get(nodeid, ""),
        }

        if xfail_reason:
            issue_match = re.search(
                r"https://github\.com/[^/\s]+/[^/\s]+/issues/\d+",
                xfail_reason,
            )
            if issue_match:
                test["issue_url"] = issue_match.group(0)
                test["issue_number"] = int(
                    issue_match.group(0).rsplit("/", 1)[1]
                )

        results.append(test)

    return results


def pytest_sessionfinish(session, exitstatus):
    """Create the raw JSON report after the test session finishes."""

    if _dashboard_data is None:
        return

    tests = _build_test_results(
        _dashboard_data["tests"],
        _dashboard_data["descriptions"],
    )

    passed = sum(test["status"] == "passed" for test in tests)
    failed = sum(test["status"] == "failed" for test in tests)
    xfailed = sum(test["status"] == "xfailed" for test in tests)
    xpassed = sum(test["status"] == "xpassed" for test in tests)
    skipped = sum(test["status"] == "skipped" for test in tests)

    finished_at = datetime.now().astimezone()

    report_data = {
        "project": "DummyPay",
        "started_at": _dashboard_data["started_at"],
        "finished_at": finished_at.isoformat(),
        "duration": round(
            sum(test["duration"] for test in tests), 3
        ),
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "pytest": pytest.__version__,
        },
        "summary": {
            "total": len(tests),
            "passed": passed,
            "failed": failed,
            "xfailed": xfailed,
            "xpassed": xpassed,
            "skipped": skipped,
            "pass_rate": round(
                passed / len(tests) * 100, 2
            ) if tests else 0,
            "exit_status": int(exitstatus),
        },
        "tests": tests,
    }
    report_data = sanitize_report_data(report_data)

    output_file = Path(os.environ.get(
        "DUMMYPAY_TEST_REPORT_PATH",
        session.config.rootpath / "reports" / "test_results.json",
    ))
    output_file.parent.mkdir(parents=True, exist_ok=True)

    output_file.write_text(
        json.dumps(report_data, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\nDashboard data generated: {output_file}")
