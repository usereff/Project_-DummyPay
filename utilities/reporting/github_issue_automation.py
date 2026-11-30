"""Synchronize pytest failures with GitHub issues and a report pull request."""

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

from utilities.reporting.dashboard_generator import generate_dashboard
from utilities.reporting.sanitization import sanitize_report_data


REPORT_FILE = Path(os.environ.get(
    "DUMMYPAY_TEST_REPORT_PATH",
    Path("reports") / "test_results.json",
))
SEVERITY = "medium"
ERROR_LIMIT = 12000


def _node_marker(test_key):
    return f"<!-- pytest-nodeid-sha256: {test_key} -->"


class GitHubAPI:
    def __init__(self, repository, token, api_url, session=None):
        owner, separator, name = repository.partition("/")
        if not separator or not owner or not name:
            raise ValueError("GITHUB_REPOSITORY must have the form owner/repo.")

        self.owner = owner
        self.repository = "/".join((quote(owner), quote(name)))
        self.api_url = api_url.rstrip("/")
        self.session = session or requests.Session()
        self.headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def _request(self, method, path, payload=None):
        response = self.session.request(
            method,
            f"{self.api_url}/repos/{self.repository}/{path}",
            headers=self.headers,
            json=payload,
            timeout=30,
        )
        response.raise_for_status()
        return response.json() if response.content else None

    def list_issues(self):
        issues = []
        page = 1
        while True:
            page_issues = self._request(
                "GET",
                f"issues?state=all&per_page=100&page={page}",
            )
            issues.extend(
                issue for issue in page_issues if "pull_request" not in issue
            )
            if len(page_issues) < 100:
                return issues
            page += 1

    def create_issue(self, title, body):
        return self._request("POST", "issues", {"title": title, "body": body})

    def add_comment(self, issue_number, body):
        return self._request(
            "POST",
            f"issues/{issue_number}/comments",
            {"body": body},
        )

    def find_open_report_pr(self, head, base):
        query = (
            f"pulls?state=open&head={quote(f'{self.owner}:{head}', safe='')}"
            f"&base={quote(base, safe='')}"
        )
        return self._request("GET", query)

    def create_pull_request(self, title, body, head, base):
        return self._request(
            "POST",
            "pulls",
            {"title": title, "body": body, "head": head, "base": base},
        )


def _failure_details(test, report, run_url):
    node_id = test["test_id"]
    error = test.get("error") or "No traceback was captured."
    return (
        f"**Latest failure ({datetime.now(timezone.utc).isoformat()})**\n\n"
        f"- Test: `{node_id}`\n"
        f"- Priority: {test.get('priority', 'unassigned')}\n"
        f"- Severity: Medium\n"
        f"- Commit: `{report.get('commit', 'unknown')}`\n"
        f"- Workflow run: {run_url or 'Not available'}\n\n"
        f"```text\n{error[:ERROR_LIMIT]}\n```"
    )


def _issue_body(test, report, run_url, previous_issue=None):
    expected_behavior = (
        test.get("description") or "The test's assertions should pass."
    )
    previous_note = (
        f"\nThis is a recurring failure; the previous issue "
        f"#{previous_issue['number']} is closed: {previous_issue['html_url']}.\n"
        if previous_issue
        else ""
    )
    return f"""{_node_marker(test['test_key'])}
Automated test node id: `{test['test_id']}`

## Describe the bug

Pytest reported a failure in `{test['test_id']}`. See the captured assertion or error below.

## To Reproduce

1. Check out commit `{report.get('commit', 'unknown')}`.
2. Run `python -m pytest -q "{test['test_id']}"`.
3. Observe the failure details below.

## Expected behavior

{expected_behavior}

## Screenshots

Not captured by the automated test-failure reporter.

## Desktop

- OS: {report.get('environment', {}).get('platform', 'Not available')}
- Browser: Playwright Chromium (when applicable)
- Version: Python {report.get('environment', {}).get('python', 'unknown')}; pytest {report.get('environment', {}).get('pytest', 'unknown')}

## Smartphone

Not applicable to this automated test report.

## Priority and Severity

- Priority: {test.get('priority', 'unassigned')}
- Severity: Medium

## Additional context

{previous_note}
{_failure_details(test, report, run_url)}
"""


def _matches_node(issue, test):
    body = issue.get("body") or ""
    title = issue.get("title") or ""
    test_key = test.get("test_key") or hashlib.sha256(
        test["test_id"].encode("utf-8")
    ).hexdigest()
    marker = _node_marker(test_key)
    node_id = test["test_id"]
    node_base = node_id.replace("[parameters]", "")
    contains_node = any(
        re.search(
            rf"{re.escape(node_base)}(?=$|[\[\]` \t\r\n])",
            text,
        )
        for text in (body, title)
    )
    return marker in body or contains_node


def _matching_issue(issues, test, state):
    matches = [
        issue for issue in issues
        if issue.get("state") == state and _matches_node(issue, test)
    ]
    return max(matches, key=lambda issue: issue["number"], default=None)


def _set_output(values):
    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as output:
            for name, value in values.items():
                output.write(f"{name}={str(value).lower()}\n")


def _write_report(report):
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        json.dumps(sanitize_report_data(report), indent=4, ensure_ascii=False),
        encoding="utf-8",
    )
    generate_dashboard()


def sync_issues(report, github, run_url):
    sanitized_report = sanitize_report_data(report)
    report.clear()
    report.update(sanitized_report)
    failing_tests = [
        test for test in report.get("tests", [])
        if test.get("status") in {"failed", "xpassed"}
    ]
    report["automation"] = {"issue_sync": "not_needed"}
    if not failing_tests:
        return False

    report["automation"]["issue_sync"] = "in_progress"
    issues = github.list_issues()
    for test in failing_tests:
        open_issue = _matching_issue(issues, test, "open")
        if open_issue:
            github.add_comment(
                open_issue["number"],
                _failure_details(test, report, run_url),
            )
            issue = open_issue
        else:
            closed_issue = _matching_issue(issues, test, "closed")
            issue = github.create_issue(
                f"[Test Failure] {test['test_name']}",
                _issue_body(test, report, run_url, closed_issue),
            )
            issues.append(issue)

        test["issue_url"] = issue["html_url"]
        test["issue_number"] = issue["number"]
        test["severity"] = SEVERITY

    report["automation"]["issue_sync"] = "completed"
    return True


def ensure_report_pr(github, head, base):
    existing = github.find_open_report_pr(head, base)
    if existing:
        return existing[0], False

    pull_request = github.create_pull_request(
        "QA: report failed test run",
        (
            "This pull request records failed test results in the QA dashboard. "
            "Tests remain failures; no tests are marked XFAIL automatically."
        ),
        head,
        base,
    )
    return pull_request, True


def _load_report():
    report = json.loads(REPORT_FILE.read_text(encoding="utf-8"))
    report["commit"] = os.environ.get("GITHUB_SHA", "unknown")
    return sanitize_report_data(report)


def _sync_issues_main():
    report = _load_report()
    has_failures = any(
        test.get("status") in {"failed", "xpassed"}
        for test in report.get("tests", [])
    ) or report.get("summary", {}).get("exit_status", 0) != 0

    # Persist a sanitized report and dashboard before any GitHub API calls.
    report["automation"] = {
        "issue_sync": "pending" if has_failures else "not_needed"
    }
    _write_report(report)
    _set_output({"has_failures": has_failures, "automation_failed": False})

    if not has_failures:
        return 0

    try:
        github = GitHubAPI(
            os.environ["GITHUB_REPOSITORY"],
            os.environ["GITHUB_TOKEN"],
            os.environ.get("GITHUB_API_URL", "https://api.github.com"),
        )
        sync_issues(
            report,
            github,
            os.environ.get("GITHUB_RUN_URL", ""),
        )
    except (requests.RequestException, KeyError, ValueError) as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        safe_reason = f"HTTP {status}" if status else type(error).__name__
        report["automation"]["issue_sync"] = "failed"
        report["automation"]["issue_sync_error"] = safe_reason
        _write_report(report)
        _set_output({"has_failures": True, "automation_failed": True})
        print(f"::error::GitHub issue synchronization failed ({safe_reason}).")
        return 1

    _write_report(report)
    _set_output({"has_failures": True, "automation_failed": False})
    return 0


def _create_pr_main():
    report = _load_report()
    has_failures = any(
        test.get("status") in {"failed", "xpassed"}
        for test in report.get("tests", [])
    ) or report.get("summary", {}).get("exit_status", 0) != 0
    if not has_failures:
        return 0

    try:
        github = GitHubAPI(
            os.environ["GITHUB_REPOSITORY"],
            os.environ["GITHUB_TOKEN"],
            os.environ.get("GITHUB_API_URL", "https://api.github.com"),
        )
        head = os.environ["REPORT_BRANCH"]
        base = os.environ["BASE_BRANCH"]
        pull_request, created = ensure_report_pr(github, head, base)
    except (requests.RequestException, KeyError, ValueError) as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        safe_reason = f"HTTP {status}" if status else type(error).__name__
        _set_output({"pr_created": False, "automation_failed": True})
        print(f"::error::Report pull request synchronization failed ({safe_reason}).")
        return 1

    _set_output({"pr_created": created, "automation_failed": False})
    action = "Created" if created else "Reused existing"
    print(f"{action} report PR #{pull_request['number']}.")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "sync-issues"
    if mode == "sync-issues":
        return _sync_issues_main()
    if mode == "create-pr":
        return _create_pr_main()
    raise ValueError(f"Unknown automation mode: {mode}")


if __name__ == "__main__":
    raise SystemExit(main())
