import hashlib
import json
from pathlib import Path

import pytest
import requests

from utilities.reporting import github_issue_automation as automation
from utilities.reporting import dashboard_generator
from utilities.reporting.pytest_dashboard import _build_test_results
from utilities.reporting.sanitization import sanitize_report_data


NODE_ID = "tests/test_sample.py::test_example"


class FakeGitHubAPI:
    def __init__(self, issues=None, pull_requests=None):
        self.issues = list(issues or [])
        self.pull_requests = list(pull_requests or [])
        self.comments = []
        self.created_issues = []
        self.created_pull_requests = []

    def list_issues(self):
        return list(self.issues)

    def add_comment(self, issue_number, body):
        self.comments.append((issue_number, body))

    def create_issue(self, title, body):
        issue = {
            "number": 99,
            "state": "open",
            "title": title,
            "body": body,
            "html_url": "https://github.com/example/project/issues/99",
        }
        self.created_issues.append(issue)
        return issue

    def find_open_report_pr(self, head, base):
        return list(self.pull_requests)

    def create_pull_request(self, title, body, head, base):
        pull_request = {"number": 8, "title": title, "head": head, "base": base}
        self.created_pull_requests.append(pull_request)
        return pull_request


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self.payload = payload
        self.content = b"{}" if payload is not None else b""

    def raise_for_status(self):
        if self.status_code >= 400:
            response = requests.Response()
            response.status_code = self.status_code
            raise requests.HTTPError(
                f"HTTP {self.status_code}",
                response=response,
            )

    def json(self):
        return self.payload


class FakeHTTPSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def _report():
    return {
        "commit": "abc123",
        "environment": {
            "platform": "Windows",
            "python": "3.12",
            "pytest": "8.0",
        },
        "tests": [
            {
                "test_id": NODE_ID,
                "test_key": hashlib.sha256(NODE_ID.encode()).hexdigest(),
                "test_name": "test_example",
                "status": "failed",
                "priority": "high",
                "severity": "medium",
                "description": "History filters clear back to their defaults.",
                "error": "assert 1 == 2",
            }
        ],
    }


def _issue(number, state, node_id=NODE_ID, marker=True):
    digest = hashlib.sha256(node_id.encode()).hexdigest()
    body = f"Automated test node id: `{node_id}`"
    if marker:
        body = f"<!-- pytest-nodeid-sha256: {digest} -->\n{body}"
    return {
        "number": number,
        "state": state,
        "title": f"Failure in {node_id}",
        "body": body,
        "html_url": f"https://github.com/example/project/issues/{number}",
    }


def test_failure_updates_open_manual_issue_without_duplicate():
    github = FakeGitHubAPI([_issue(7, "open", marker=False)])
    report = _report()

    has_failures = automation.sync_issues(
        report, github, "https://github.com/run/1"
    )

    assert has_failures
    assert github.comments[0][0] == 7
    assert "assert 1 == 2" in github.comments[0][1]
    assert "- Severity: Medium" in github.comments[0][1]
    assert report["tests"][0]["issue_url"].endswith("/7")
    assert github.created_issues == []


def test_closed_manual_issue_causes_new_recurring_issue():
    github = FakeGitHubAPI([_issue(7, "closed", marker=False)])
    report = _report()

    automation.sync_issues(report, github, "https://github.com/run/2")

    assert len(github.created_issues) == 1
    assert "recurring failure" in github.created_issues[0]["body"]
    assert "issues/7" in github.created_issues[0]["body"]
    assert "Severity: Medium" in github.created_issues[0]["body"]


def test_matching_open_issue_uses_automation_marker():
    github = FakeGitHubAPI([_issue(7, "open")])

    automation.sync_issues(_report(), github, "")

    assert len(github.comments) == 1
    assert github.created_issues == []


def test_xfail_and_strict_xpass_keep_correct_report_state_and_severity():
    reason = (
        "known currency reset bug "
        "https://github.com/example/project/issues/12"
    )
    phases = {
        NODE_ID: [
            {
                "outcome": "skipped",
                "wasxfail": reason,
                "duration": 0.1,
                "error": None,
                "markers": [],
            }
        ]
    }
    xfailed = _build_test_results(phases)[0]
    assert xfailed["status"] == "xfailed"
    assert xfailed["severity"] == "medium"
    assert xfailed["issue_url"].endswith("/12")

    strict_xpass = _build_test_results(
        {
            NODE_ID: [
                {
                    "outcome": "failed",
                    "wasxfail": "known issue",
                    "duration": 0.1,
                    "error": "XPASS(strict)",
                    "markers": [],
                }
            ]
        }
    )[0]
    assert strict_xpass["status"] == "xpassed"
    assert strict_xpass["severity"] == "medium"


def test_parameter_values_are_not_exported_in_test_ids():
    parameterized_id = "tests/test_login.py::test_login[user@example.com-secret]"
    result = _build_test_results(
        {
            parameterized_id: [
                {
                    "outcome": "failed",
                    "wasxfail": None,
                    "duration": 0.1,
                    "error": "assert False",
                    "markers": [],
                }
            ]
        }
    )[0]

    safe_node_id = "tests/test_login.py::test_login[parameters]"
    assert result["test_id"] == safe_node_id
    assert result["test_key"] == hashlib.sha256(safe_node_id.encode()).hexdigest()
    assert result["severity"] == "medium"
    assert "user@example.com" not in json.dumps(result)
    assert "secret" not in json.dumps(result)


def test_report_sanitization_covers_ids_tracebacks_and_personal_data():
    report = {
        "tests": [
            {
                "test_id": "test_login[user@example.com]",
                "error": (
                    "email=user@example.com password='my secret value' "
                    "Bearer tokenvalue C:\\Users\\Alice\\repo "
                    "callback 123-456-7890"
                ),
                "description": "Contact admin@example.com",
            }
        ]
    }

    safe_report = sanitize_report_data(
        report,
        secrets=["my secret value", "private-api-key"],
    )
    serialized = json.dumps(safe_report)

    assert "user@example.com" not in serialized
    assert "admin@example.com" not in serialized
    assert "my secret value" not in serialized
    assert "tokenvalue" not in serialized
    assert "Alice" not in serialized
    assert "123-456-7890" not in serialized


def test_api_unavailable_still_writes_sanitized_dashboard(
    tmp_path, monkeypatch, capsys
):
    report_file = tmp_path / "test_results.json"
    report_file.write_text(json.dumps(_report()), encoding="utf-8")
    dashboard_calls = []
    dashboard_file = tmp_path / "dashboard.html"
    output_file = tmp_path / "github-output.txt"
    real_generate_dashboard = dashboard_generator.generate_dashboard

    monkeypatch.setattr(automation, "REPORT_FILE", report_file)
    monkeypatch.setattr(dashboard_generator, "DATA_FILE", report_file)
    monkeypatch.setattr(dashboard_generator, "OUTPUT_FILE", dashboard_file)
    monkeypatch.setattr(
        automation,
        "generate_dashboard",
        lambda: (
            dashboard_calls.append(True),
            real_generate_dashboard(),
        ),
    )
    monkeypatch.setattr(
        automation,
        "GitHubAPI",
        lambda *args: (_ for _ in ()).throw(requests.ConnectionError()),
    )
    monkeypatch.setenv("GITHUB_REPOSITORY", "example/project")
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))
    monkeypatch.setenv("GITHUB_SHA", "abc123")
    monkeypatch.delenv("GITHUB_RUN_URL", raising=False)

    result = automation._sync_issues_main()

    saved_report = json.loads(report_file.read_text(encoding="utf-8"))
    assert result == 1
    assert len(dashboard_calls) == 2
    dashboard_html = dashboard_file.read_text(encoding="utf-8")
    assert "Issue reporting failed" in dashboard_html
    assert saved_report["automation"]["issue_sync"] == "failed"
    assert "HTTP" not in saved_report["automation"]["issue_sync_error"]
    assert "has_failures=true" in output_file.read_text(encoding="utf-8")
    assert "automation_failed=true" in output_file.read_text(encoding="utf-8")
    assert "issue synchronization failed" in capsys.readouterr().out


def test_missing_issue_permission_is_reported_after_dashboard_is_saved(
    tmp_path, monkeypatch
):
    report_file = tmp_path / "test_results.json"
    report_file.write_text(json.dumps(_report()), encoding="utf-8")
    dashboard_calls = []
    session = FakeHTTPSession([
        FakeResponse(payload=[]),
        FakeResponse(status_code=403),
    ])
    output_file = tmp_path / "github-output.txt"
    api_class = automation.GitHubAPI

    monkeypatch.setattr(automation, "REPORT_FILE", report_file)
    monkeypatch.setattr(automation, "generate_dashboard", lambda: dashboard_calls.append(1))
    monkeypatch.setattr(
        automation,
        "GitHubAPI",
        lambda repository, token, api_url: api_class(
            repository, token, api_url, session=session
        ),
    )
    monkeypatch.setenv("GITHUB_REPOSITORY", "example/project")
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

    assert automation._sync_issues_main() == 1
    assert len(dashboard_calls) == 2
    saved_report = json.loads(report_file.read_text(encoding="utf-8"))
    assert saved_report["automation"]["issue_sync"] == "failed"
    assert saved_report["automation"]["issue_sync_error"] == "HTTP 403"


def test_report_pull_request_permission_failure_is_nonzero(
    tmp_path, monkeypatch
):
    report_file = tmp_path / "test_results.json"
    report_file.write_text(json.dumps(_report()), encoding="utf-8")
    output_file = tmp_path / "github-output.txt"
    session = FakeHTTPSession([
        FakeResponse(payload=[]),
        FakeResponse(status_code=403),
    ])
    api_class = automation.GitHubAPI

    monkeypatch.setattr(automation, "REPORT_FILE", report_file)
    monkeypatch.setattr(
        automation,
        "GitHubAPI",
        lambda repository, token, api_url: api_class(
            repository, token, api_url, session=session
        ),
    )
    monkeypatch.setenv("GITHUB_REPOSITORY", "example/project")
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    monkeypatch.setenv("REPORT_BRANCH", "automation/test-failure-reports")
    monkeypatch.setenv("BASE_BRANCH", "main")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

    assert automation._create_pr_main() == 1
    assert "automation_failed=true" in output_file.read_text(encoding="utf-8")


def test_existing_report_pr_is_reused():
    existing = {"number": 12, "html_url": "https://github.com/example/project/pull/12"}
    github = FakeGitHubAPI(pull_requests=[existing])

    pull_request, created = automation.ensure_report_pr(
        github,
        "automation/test-failure-reports",
        "main",
    )

    assert pull_request == existing
    assert not created
    assert github.created_pull_requests == []


def test_new_report_pr_is_created_only_when_none_is_open():
    github = FakeGitHubAPI()

    pull_request, created = automation.ensure_report_pr(
        github,
        "automation/test-failure-reports",
        "main",
    )

    assert created
    assert pull_request["number"] == 8
    assert len(github.created_pull_requests) == 1


def test_github_api_url_encodes_pr_filters_and_propagates_403():
    session = FakeHTTPSession([
        FakeResponse(status_code=403),
    ])
    github = automation.GitHubAPI(
        "example/project",
        "token",
        "https://api.github.com",
        session=session,
    )

    with pytest.raises(requests.HTTPError):
        github.find_open_report_pr(
            "automation/test-failure-reports",
            "main",
        )

    assert "head=example%3Aautomation%2Ftest-failure-reports" in session.calls[0][1]


def test_workflow_keeps_failed_pytest_red_and_scopes_write_permissions():
    workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    read_only_pr_job = workflow.split(
        "  pull-request-checks:", 1
    )[1].split("  tests:", 1)[0]
    tests_job = workflow.split("  tests:", 1)[1].split(
        "  report-failures:", 1
    )[0]

    assert "continue-on-error: true" in workflow
    assert "- name: Preserve pytest failure status" in workflow
    assert "if: ${{ always() && steps.pytest.outcome == 'failure' }}" in workflow
    assert "pull-request-checks:" in workflow
    assert "secrets." not in read_only_pr_job
    assert "contents: read" in workflow
    assert "contents: write" not in tests_job
    assert "contents: write" in workflow
    assert "issues: write" in workflow
    assert "pull-requests: write" in workflow
    assert "persist-credentials: false" in workflow
    assert "branches-ignore:" in workflow
    assert "paths-ignore:" in workflow
    assert "Report automation failures separately" in workflow
    dashboard_template = Path(
        "utilities/reporting/dashboard_template.html"
    ).read_text(encoding="utf-8")
    assert "<th>SEVERITY</th>" in dashboard_template
    assert 'test.severity || "medium"' in dashboard_template


def test_workflow_uses_downloaded_artifact_root_paths():
    workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")

    assert workflow.count(
        "DUMMYPAY_TEST_REPORT_PATH: "
        "${{ runner.temp }}/pytest-report/test_results.json"
    ) == 2
    assert workflow.count(
        "DUMMYPAY_DASHBOARD_PATH: "
        "${{ runner.temp }}/pytest-report/dashboard.html"
    ) == 2
    assert (
        'cp "$RUNNER_TEMP/pytest-report/test_results.json" '
        "reports/test_results.json"
    ) in workflow
    assert (
        'cp "$RUNNER_TEMP/pytest-report/dashboard.html" '
        "reports/dashboard.html"
    ) in workflow
