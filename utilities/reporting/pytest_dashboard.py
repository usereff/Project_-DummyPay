
import hashlib
import inspect
import json
import os
import platform
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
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


_SCREENSHOT_REDACTION_SCRIPT = r"""
() => {
    if (document.querySelector("canvas, video, iframe")) {
        return false;
    }

    const sensitivePatterns = [
        /\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b/g,
        /\b(?:\d[\s-]*){6,19}\b/g,
        /[$€£]\s*[\d,.]+/g,
        /\b(?:account|card|iban|cvv|cvc|payment|balance|amount|recipient|wallet)\b.{0,50}/gi,
        /\b(?:visa|mastercard|amex|american express|discover)\b.{0,32}/gi,
        /\b(?:card ending in|last four digits?)\b.{0,32}/gi,
        /\b(?:hello|hi|welcome(?: back)?)\s+[^.!?\n]{1,60}/gi,
        /\b(?:password|passwd|token|secret|api[_-]?key)\s*[:=]\s*\S+/gi,
        /\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}(?:\.[A-Za-z0-9_-]+)?\b/g
    ];
    const walker = document.createTreeWalker(
        document.body,
        NodeFilter.SHOW_TEXT
    );

    while (walker.nextNode()) {
        let text = walker.currentNode.nodeValue;
        for (const pattern of sensitivePatterns) {
            text = text.replace(pattern, "[REDACTED]");
        }
        walker.currentNode.nodeValue = text;
    }

    document.querySelectorAll(
        "input, textarea, select, [contenteditable='true']"
    ).forEach(element => {
        if ("value" in element) {
            element.value = "";
        }
        element.setAttribute("value", "");
        element.setAttribute("placeholder", "");
        element.setAttribute("aria-label", "[REDACTED]");
        element.textContent = "";
    });

    document.querySelectorAll(
        "header, [role='banner'], table tbody, [role='grid'], " +
        "[data-testid*='transaction' i], [data-testid*='account' i], " +
        "[data-testid*='payment' i], [data-testid*='card' i], " +
        "[data-testid*='wallet' i], [data-testid*='profile' i], " +
        "[data-testid*='user' i], [class*='profile' i], " +
        "[class*='user' i], [class*='account' i], [class*='card' i], " +
        "[class*='payment' i], [class*='user-menu' i]"
    ).forEach(element => {
        element.textContent = "[REDACTED]";
    });

    document.querySelectorAll("img").forEach(image => {
        image.removeAttribute("src");
        image.setAttribute("alt", "[REDACTED IMAGE]");
    });

    document.querySelectorAll("[title]").forEach(element => {
        element.removeAttribute("title");
    });

    document.querySelectorAll(
        "[name*='password' i], [id*='password' i], " +
        "[name*='token' i], [id*='token' i], " +
        "[name*='secret' i], [id*='secret' i], " +
        "[autocomplete*='cc-' i]"
    ).forEach(element => {
        element.textContent = "[REDACTED]";
    });

    const remainingText = document.body.innerText;
    return !sensitivePatterns.some(pattern => {
        pattern.lastIndex = 0;
        return pattern.test(remainingText);
    });
}
"""


def _find_playwright_page(item):
    for value in item.funcargs.values():
        if callable(getattr(value, "screenshot", None)) and callable(
            getattr(value, "evaluate", None)
        ):
            return value

        page = getattr(value, "page", None)
        if callable(getattr(page, "screenshot", None)) and callable(
            getattr(page, "evaluate", None)
        ):
            return page

    return None


def _warn_screenshot_failure(item, message):
    try:
        item.warn(pytest.PytestWarning(message))
    except Exception as error:
        print(
            "Failure screenshot warning could not be recorded "
            f"({type(error).__name__})."
        )


def _capture_failure_screenshot(item):
    if "api" in item.keywords:
        return {"screenshot_status": "not_applicable"}

    failure_time = datetime.now(timezone.utc)
    try:
        page = _find_playwright_page(item)
        if page is None:
            return {"screenshot_status": "not_available"}

        sanitized = page.evaluate(_SCREENSHOT_REDACTION_SCRIPT)
        if sanitized is not True:
            _warn_screenshot_failure(
                item,
                "Screenshot skipped because sensitive content could not "
                "be safely sanitized.",
            )
            return {
                "failure_timestamp": failure_time.isoformat(),
                "screenshot_status": "unsafe_skipped",
            }

        node_id = _safe_node_id(item.nodeid)
        node_hash = (_dashboard_data or {}).get("test_keys", {}).get(
            item.nodeid,
            _stable_test_key(item.nodeid),
        )[:12]
        slug = re.sub(r"[^A-Za-z0-9._-]+", "_", node_id.replace("::", "__"))
        timestamp = failure_time.strftime("%Y%m%dT%H%M%S.%fZ")
        filename = f"{slug[:100]}__{timestamp}__{node_hash}.png"
        screenshot_dir = (
            Path(item.config.rootpath)
            / "reports"
            / "failure_screenshots"
        )
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = screenshot_dir / filename
        page.screenshot(path=str(screenshot_path), full_page=True)
        relative_path = screenshot_path.relative_to(
            Path(item.config.rootpath)
        ).as_posix()
        return {
            "failure_timestamp": failure_time.isoformat(),
            "screenshot_path": relative_path,
            "screenshot_status": "captured",
        }
    except Exception as error:
        _warn_screenshot_failure(
            item,
            f"Failure screenshot could not be captured "
            f"({type(error).__name__}).",
        )
        return {
            "failure_timestamp": failure_time.isoformat(),
            "screenshot_status": "capture_failed",
        }


def _safe_node_id(nodeid):
    parts = nodeid.split("::")
    test_name = parts[-1]
    function_name = test_name.split("[", 1)[0]
    if function_name != test_name:
        function_name = f"{function_name}[parameters]"
    parts[-1] = function_name
    return "::".join(parts)


def _stable_test_key(nodeid, parameter_index=1):
    safe_nodeid = _safe_node_id(nodeid)
    if safe_nodeid != nodeid:
        safe_nodeid = f"{safe_nodeid}::parameter-case-{parameter_index}"
    return hashlib.sha256(safe_nodeid.encode("utf-8")).hexdigest()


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
        "failure_type": getattr(report, "failure_type", None),
        "screenshot": getattr(report, "failure_screenshot", {}),
        "markers": [
            marker
            for marker in KNOWN_MARKERS
            if marker in report.keywords
        ],
    })


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call":
        return

    report.failure_type = (
        call.excinfo.type.__name__
        if call.excinfo is not None
        else None
    )
    report.failure_screenshot = (
        _capture_failure_screenshot(item)
        if report.failed
        else {}
    )


_dashboard_data = None


def pytest_sessionstart(session):
    """Initialize dashboard data at the beginning of the test session."""

    global _dashboard_data

    _dashboard_data = {
        "started_at": datetime.now().astimezone().isoformat(),
        "tests": defaultdict(list),
        "descriptions": {},
        "xfail_markers": {},
        "test_keys": {},
    }


def pytest_collection_modifyitems(session, config, items):
    """Keep test documentation with each result for issue reports."""

    if _dashboard_data is None:
        return

    parameter_counts = defaultdict(int)
    for item in items:
        safe_nodeid = _safe_node_id(item.nodeid)
        parameter_counts[safe_nodeid] += 1
        indices = getattr(getattr(item, "callspec", None), "indices", None)
        parameter_identity = (
            json.dumps(sorted(indices.items()), separators=(",", ":"))
            if indices is not None
            else parameter_counts[safe_nodeid]
        )
        _dashboard_data["test_keys"][item.nodeid] = _stable_test_key(
            item.nodeid,
            parameter_identity,
        )
        _dashboard_data["descriptions"][item.nodeid] = (
            inspect.getdoc(getattr(item, "obj", None)) or ""
        )
        _dashboard_data["xfail_markers"][item.nodeid] = (
            item.get_closest_marker("xfail") is not None
        )


def _build_test_results(
    raw_tests,
    descriptions=None,
    xfail_markers=None,
    test_keys=None,
):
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
        failed_phase = next(
            (phase for phase in phases if phase["outcome"] == "failed"),
            {},
        )
        screenshot_data = next(
            (
                phase["screenshot"]
                for phase in phases
                if phase.get("screenshot")
            ),
            {},
        )

        safe_nodeid = _safe_node_id(nodeid)
        test_file = safe_nodeid.split("::")[0]
        test_name = safe_nodeid.split("::")[-1]

        test = {
            "test_id": safe_nodeid,
            "test_key": (test_keys or {}).get(
                nodeid,
                _stable_test_key(nodeid),
            ),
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
            "failure_phase": failed_phase.get("phase"),
            "failure_type": failed_phase.get("failure_type"),
            "xfail_marker_present": (xfail_markers or {}).get(nodeid, False),
            "failure_timestamp": screenshot_data.get("failure_timestamp"),
            "screenshot_path": screenshot_data.get("screenshot_path"),
            "screenshot_status": screenshot_data.get(
                "screenshot_status",
                "not_captured",
            ),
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
        _dashboard_data["xfail_markers"],
        _dashboard_data["test_keys"],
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
