"""Synchronize pytest failures with GitHub issues and a report pull request."""

import ast
import hashlib
import json
import os
import re
import shutil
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
_ENVIRONMENT_FAILURE_RE = re.compile(
    r"(?i)(timed?\s*out|timeout|connection|network|dns|socket|ssl|"
    r"\b401\b|\b403\b|unauthori[sz]ed|forbidden|credential|"
    r"authentication|auth state|login failed|target closed|"
    r"browser has been closed|page crashed|net::err)"
)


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
        url = f"{self.api_url}/repos/{self.repository}"
        if path:
            url = f"{url}/{path}"
        response = self.session.request(
            method,
            url,
            headers=self.headers,
            json=payload,
            timeout=30,
        )
        response.raise_for_status()
        return response.json() if response.content else None

    def get_repository(self):
        return self._request("GET", "")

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

    def get_issue(self, issue_number):
        return self._request("GET", f"issues/{issue_number}")

    def update_issue_body(self, issue_number, body):
        return self._request(
            "PATCH",
            f"issues/{issue_number}",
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


def _application_bug_description(test):
    if (
        test.get("status") != "failed"
        or test.get("failure_phase") != "call"
        or test.get("failure_type") != "AssertionError"
        or test.get("xfail_marker_present")
        or "[parameters]" in test.get("test_id", "")
    ):
        return None

    error = test.get("error") or ""
    if _ENVIRONMENT_FAILURE_RE.search(error) or "assert" not in error.lower():
        return None

    evidence = next(
        (
            re.sub(r"^E\s+", "", line.strip()).strip()
            for line in error.splitlines()
            if "assert" in line.lower()
        ),
        "",
    )
    if not evidence:
        return None

    description = (test.get("description") or "").strip()
    if description:
        return (
            f"{description} Observed assertion failure: "
            f"{evidence[:400]}"
        )
    return f"Application behavior did not satisfy the assertion: {evidence[:400]}"


def _issue_body(test, report, run_url, previous_issue=None):
    expected_behavior = (
        test.get("description") or "The test's assertions should pass."
    )
    bug_description = test.get("bug_description") or (
        f"Pytest reported a failure in `{test['test_id']}`."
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

{bug_description}
See the captured assertion or error below.

## To Reproduce

1. Check out commit `{report.get('commit', 'unknown')}`.
2. Run `python -m pytest -q "{test['test_id']}"`.
3. Observe the failure details below.

## Expected behavior

{expected_behavior}

## Screenshots

A sanitized failure screenshot may be added after this issue is created.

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
    if "[parameters]" in node_id:
        legacy_key = hashlib.sha256(node_id.encode("utf-8")).hexdigest()
        return (
            marker in body
            or _node_marker(legacy_key) in body
        )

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


def _is_xfail_decorator(expression):
    if isinstance(expression, ast.Call):
        expression = expression.func
    return (
        isinstance(expression, ast.Attribute)
        and expression.attr == "xfail"
    ) or (
        isinstance(expression, ast.Name)
        and expression.id == "xfail"
    )


def _imports_pytest(module):
    for node in ast.walk(module):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "pytest":
                    return alias.asname or "pytest"
    return None


def add_xfail_marker_to_source(source, test_id, reason):
    """Return updated source with one strict XFAIL decorator for a test."""

    parts = test_id.split("::")
    if len(parts) < 2:
        raise ValueError("A full pytest node id is required.")

    _, *node_parts = parts
    function_name = node_parts[-1].split("[", 1)[0]
    class_names = node_parts[:-1]
    module = ast.parse(source)
    scopes = [module]
    body = module.body

    for class_name in class_names:
        class_node = next(
            (
                node for node in body
                if isinstance(node, ast.ClassDef) and node.name == class_name
            ),
            None,
        )
        if class_node is None:
            raise ValueError(f"Test class was not found: {class_name}")
        scopes.append(class_node)
        body = class_node.body

    function_node = next(
        (
            node for node in body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == function_name
        ),
        None,
    )
    if function_node is None:
        raise ValueError(f"Test function was not found: {function_name}")
    scopes.append(function_node)

    if any(
        _is_xfail_decorator(decorator)
        for scope in scopes
        for decorator in getattr(scope, "decorator_list", [])
    ):
        return source, False

    for scope in scopes[:-1]:
        for statement in getattr(scope, "body", []):
            targets = (
                statement.targets
                if isinstance(statement, ast.Assign)
                else [statement.target]
                if isinstance(statement, ast.AnnAssign)
                else []
            )
            if any(
                isinstance(target, ast.Name) and target.id == "pytestmark"
                for target in targets
            ) and any(
                _is_xfail_decorator(node)
                for node in ast.walk(statement.value)
            ):
                return source, False

    pytest_name = _imports_pytest(module)
    lines = source.splitlines(keepends=True)
    newline = "\r\n" if "\r\n" in source else "\n"

    if pytest_name is None:
        pytest_name = "pytest"
        insertion_line = 0
        if module.body and isinstance(module.body[0], ast.Expr):
            expression = module.body[0].value
            if isinstance(expression, ast.Constant) and isinstance(
                expression.value, str
            ):
                insertion_line = module.body[0].end_lineno
        future_imports = [
            node.end_lineno
            for node in module.body
            if isinstance(node, ast.ImportFrom) and node.module == "__future__"
        ]
        if future_imports:
            insertion_line = max(insertion_line, max(future_imports))
        while insertion_line < len(lines) and (
            lines[insertion_line].startswith("#!")
            or "coding" in lines[insertion_line]
        ):
            insertion_line += 1
        lines.insert(insertion_line, f"import pytest{newline}")
        source = "".join(lines)
        module = ast.parse(source)

        body = module.body
        for class_name in class_names:
            class_node = next(
                node for node in body
                if isinstance(node, ast.ClassDef) and node.name == class_name
            )
            body = class_node.body
        function_node = next(
            node for node in body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == function_name
        )
        lines = source.splitlines(keepends=True)

    insertion_line = min(
        (decorator.lineno for decorator in function_node.decorator_list),
        default=function_node.lineno,
    ) - 1
    indent = " " * function_node.col_offset
    decorator = (
        f"{indent}@{pytest_name}.mark.xfail("
        f"reason={json.dumps(reason, ensure_ascii=False)}, strict=True){newline}"
    )
    lines.insert(insertion_line, decorator)
    return "".join(lines), True


def apply_xfail_markers(report, repository_root):
    """Apply approved, issue-linked XFAIL annotations to the report branch."""

    root = Path(repository_root).resolve()
    changed_files = set()
    errors = []

    for test in report.get("tests", []):
        if (
            not test.get("xfail_eligible")
            or not test.get("xfail_reason")
            or not test.get("issue_url")
            or test.get("xfail_marker_present")
        ):
            continue

        node_parts = test["test_id"].split("::")
        relative_file = Path(node_parts[0])
        if relative_file.is_absolute() or ".." in relative_file.parts:
            errors.append(f"Unsafe test path for {test['test_id']}.")
            continue

        target = (root / relative_file).resolve()
        tests_root = (root / "tests").resolve()
        if os.path.commonpath((str(tests_root), str(target))) != str(tests_root):
            errors.append(f"Test path is outside tests/: {test['test_id']}.")
            continue

        try:
            source = target.read_text(encoding="utf-8")
            updated, changed = add_xfail_marker_to_source(
                source,
                test["test_id"],
                test["xfail_reason"],
            )
            if changed:
                target.write_text(updated, encoding="utf-8")
                changed_files.add(relative_file.as_posix())
                test["xfail_persistence_status"] = "added"
            else:
                test["xfail_persistence_status"] = "already_present"
        except (OSError, SyntaxError, ValueError, StopIteration) as error:
            errors.append(
                f"{test['test_id']}: {type(error).__name__}"
            )
            test["xfail_persistence_status"] = "failed"

    report.setdefault("automation", {})["xfail_persistence"] = (
        "failed" if errors else "completed"
    )
    if errors:
        report["automation"]["xfail_persistence_error"] = "; ".join(errors)
    return sorted(changed_files), errors


def _raw_screenshot_url(repository, branch, asset_path):
    owner, separator, name = repository.partition("/")
    if not separator or not owner or not name:
        raise ValueError("GITHUB_REPOSITORY must have the form owner/repo.")
    return (
        "https://raw.githubusercontent.com/"
        f"{quote(owner)}/{quote(name)}/"
        f"{quote(branch, safe='/')}/{quote(asset_path, safe='/')}"
    )


def prepare_failure_assets(
    report,
    repository_root,
    screenshots_root,
    repository=None,
    branch=None,
):
    """Copy sanitized screenshots to the report branch and set stable URLs."""

    root = Path(repository_root).resolve()
    source_root = Path(screenshots_root).resolve()
    asset_root = root / "reports" / "failure_screenshots"
    asset_root.mkdir(parents=True, exist_ok=True)
    repository = repository or os.environ.get("GITHUB_REPOSITORY", "")
    branch = branch or os.environ.get("REPORT_BRANCH", "")

    for test in report.get("tests", []):
        relative_path = test.get("screenshot_path")
        if not relative_path or test.get("screenshot_status") != "captured":
            continue

        source = (source_root / Path(relative_path).name).resolve()
        if os.path.commonpath((str(source_root), str(source))) != str(source_root):
            test["screenshot_upload_status"] = "unsafe_path"
            continue
        if not source.is_file():
            test["screenshot_upload_status"] = "missing"
            continue

        data = source.read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            test["screenshot_upload_status"] = "invalid_image"
            continue

        digest = hashlib.sha256(data).hexdigest()
        node_hash = (
            test.get("test_key")
            or hashlib.sha256(
                test.get("test_id", "").encode("utf-8")
            ).hexdigest()
        )[:12]
        existing = next(
            asset_root.glob(f"*__{node_hash}__{digest}.png"),
            None,
        )
        if existing is None:
            target = asset_root / f"{source.stem}__{digest}.png"
            shutil.copyfile(source, target)
        else:
            target = existing

        asset_path = target.relative_to(root).as_posix()
        test["screenshot_asset_path"] = asset_path
        test["screenshot_sha256"] = digest
        test["screenshot_upload_status"] = "pending"
        if repository and branch:
            test["screenshot_url"] = _raw_screenshot_url(
                repository,
                branch,
                asset_path,
            )

    return report


def attach_screenshots_to_issues(report, github):
    """Append screenshot references without replacing existing issue content."""

    statuses = []
    for test in report.get("tests", []):
        if (
            test.get("screenshot_upload_status") != "pending"
            or not test.get("issue_url")
            or not test.get("screenshot_url")
        ):
            continue

        digest = test.get("screenshot_sha256")
        issue_number = test.get("issue_number")
        if not digest or not issue_number:
            test["screenshot_upload_status"] = "missing_issue_reference"
            statuses.append("failed")
            continue

        marker = f"<!-- failure-screenshot-sha256: {digest} -->"
        try:
            issue = github.get_issue(issue_number)
            body = issue.get("body") or ""
            if marker in body:
                test["screenshot_upload_status"] = "already_attached"
                statuses.append("completed")
                continue

            details = (
                f"{marker}\n"
                f"### Failure screenshot: `{test['test_id']}`\n\n"
                f"- Failure time: {test.get('failure_timestamp', 'unknown')}\n"
                f"- Test status: {test.get('status', 'failed').upper()}\n"
                f"- Description: {test.get('bug_description') or test.get('description') or 'Assertion failure'}\n\n"
                f"![Sanitized failure screenshot for "
                f"{test['test_id']}]({test['screenshot_url']})"
            )
            updated_body = f"{body.rstrip()}\n\n{details}".strip()
            github.update_issue_body(
                issue_number,
                sanitize_report_data(updated_body),
            )
            test["screenshot_upload_status"] = "uploaded"
            statuses.append("completed")
        except (requests.RequestException, KeyError, ValueError) as error:
            status = getattr(
                getattr(error, "response", None),
                "status_code",
                None,
            )
            safe_reason = f"HTTP {status}" if status else type(error).__name__
            test["screenshot_upload_status"] = "failed"
            test["screenshot_upload_error"] = safe_reason
            statuses.append("failed")
            print(
                "::warning::Failure screenshot could not be attached "
                f"to issue #{issue_number} ({safe_reason})."
            )

    report.setdefault("automation", {})["screenshot_upload"] = (
        "failed"
        if "failed" in statuses
        else "completed"
        if statuses
        else "not_needed"
    )
    return report


def _set_output(values):
    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as output:
            for name, value in values.items():
                output.write(f"{name}={str(value).lower()}\n")


def _write_report(report, report_file=None, dashboard_file=None):
    output_report = Path(report_file) if report_file else REPORT_FILE
    output_report.parent.mkdir(parents=True, exist_ok=True)
    output_report.write_text(
        json.dumps(sanitize_report_data(report), indent=4, ensure_ascii=False),
        encoding="utf-8",
    )
    if report_file or dashboard_file:
        generate_dashboard(
            data_file=output_report,
            output_file=dashboard_file,
        )
    else:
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
        bug_description = _application_bug_description(test)
        if bug_description:
            test["bug_description"] = bug_description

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
        if bug_description and not test.get("xfail_marker_present"):
            owner_repo = issue["html_url"].split("github.com/", 1)[-1]
            issue_label = owner_repo.rsplit("/issues/", 1)[0]
            test["xfail_eligible"] = True
            test["xfail_reason"] = (
                f"Known bug: {bug_description} "
                f"GitHub Issue: [{issue_label}#{issue['number']}]"
                f"({issue['html_url']})"
            )
        else:
            test["xfail_eligible"] = False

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
            "Eligible assertion failures include strict, Issue-linked XFAIL "
            "annotations for review. The triggering test run remains failed; "
            "no changes are merged automatically."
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
    _set_output({
        "has_failures": has_failures,
        "has_xfails": False,
        "automation_failed": False,
    })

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
        _set_output({
            "has_failures": True,
            "has_xfails": any(
                test.get("xfail_eligible") and test.get("issue_url")
                for test in report.get("tests", [])
            ),
            "automation_failed": True,
        })
        print(f"::error::GitHub issue synchronization failed ({safe_reason}).")
        return 1

    _write_report(report)
    _set_output({
        "has_failures": True,
        "has_xfails": any(
            test.get("xfail_eligible") and test.get("issue_url")
            for test in report.get("tests", [])
        ),
        "automation_failed": False,
    })
    return 0


def _prepare_failure_assets_main():
    report = _load_report()
    screenshots_root = Path(os.environ.get(
        "DUMMYPAY_SCREENSHOTS_PATH",
        Path("reports") / "failure_screenshots",
    ))
    prepare_failure_assets(
        report,
        Path.cwd(),
        screenshots_root,
    )
    _write_report(report)
    failed_assets = [
        test for test in report.get("tests", [])
        if test.get("screenshot_upload_status") in {
            "unsafe_path",
            "missing",
            "invalid_image",
        }
    ]
    if failed_assets:
        print(
            "::warning::Could not prepare "
            f"{len(failed_assets)} failure screenshot asset(s)."
        )
        return 1
    return 0


def _apply_xfails_main():
    report = _load_report()
    changed_files, errors = apply_xfail_markers(report, Path.cwd())
    _write_report(report)
    for path in changed_files:
        print(f"Added issue-linked strict XFAIL to {path}.")
    for error in errors:
        print(f"::warning::XFAIL annotation skipped ({error}).")
    _set_output({
        "xfail_changes": len(changed_files),
        "xfail_apply_failed": bool(errors),
    })
    return 1 if errors else 0


def _attach_screenshots_main():
    report = _load_report()
    pending = [
        test for test in report.get("tests", [])
        if test.get("screenshot_upload_status") == "pending"
    ]
    if not pending:
        return 0

    try:
        github = GitHubAPI(
            os.environ["GITHUB_REPOSITORY"],
            os.environ["GITHUB_TOKEN"],
            os.environ.get("GITHUB_API_URL", "https://api.github.com"),
        )
        attach_screenshots_to_issues(report, github)
    except (requests.RequestException, KeyError, ValueError) as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        safe_reason = f"HTTP {status}" if status else type(error).__name__
        for test in pending:
            test["screenshot_upload_status"] = "failed"
            test["screenshot_upload_error"] = safe_reason
        report.setdefault("automation", {})["screenshot_upload"] = "failed"
        print(
            "::warning::Failure screenshots could not be attached "
            f"({safe_reason})."
        )

    _write_report(report)
    _set_output({
        "screenshot_upload_failed": (
            report.get("automation", {}).get("screenshot_upload") == "failed"
        )
    })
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
    if mode == "prepare-failure-assets":
        return _prepare_failure_assets_main()
    if mode == "apply-xfails":
        return _apply_xfails_main()
    if mode == "attach-screenshots":
        return _attach_screenshots_main()
    if mode == "create-pr":
        return _create_pr_main()
    raise ValueError(f"Unknown automation mode: {mode}")


if __name__ == "__main__":
    raise SystemExit(main())
