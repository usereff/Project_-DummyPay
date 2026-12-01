import hashlib
import json
from pathlib import Path

import pytest
import requests

from utilities.reporting import github_issue_automation as automation
from utilities.reporting import dashboard_generator
from utilities.reporting import local_failure_automation
from utilities.reporting import pytest_dashboard
from utilities.reporting.pytest_dashboard import (
    _SCREENSHOT_REDACTION_SCRIPT,
    _build_test_results,
    _capture_failure_screenshot,
    _stable_test_key,
)
from utilities.reporting.sanitization import sanitize_report_data


NODE_ID = "tests/test_sample.py::test_example"


class FakeGitHubAPI:
    def __init__(self, issues=None, pull_requests=None):
        self.issues = list(issues or [])
        self.pull_requests = list(pull_requests or [])
        self.comments = []
        self.created_issues = []
        self.created_pull_requests = []
        self.issue_bodies = {
            issue["number"]: issue.get("body", "")
            for issue in self.issues
        }
        self.updated_issues = []

    def list_issues(self):
        return list(self.issues)

    def add_comment(self, issue_number, body):
        self.comments.append((issue_number, body))

    def get_issue(self, issue_number):
        return {
            "number": issue_number,
            "body": self.issue_bodies.get(issue_number, ""),
        }

    def update_issue_body(self, issue_number, body):
        self.issue_bodies[issue_number] = body
        self.updated_issues.append((issue_number, body))

    def create_issue(self, title, body):
        issue = {
            "number": 99,
            "state": "open",
            "title": title,
            "body": body,
            "html_url": "https://github.com/example/project/issues/99",
        }
        self.created_issues.append(issue)
        self.issue_bodies[issue["number"]] = body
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


def _diagnosed_bug_report():
    report = _report()
    report["tests"][0].update({
        "failure_phase": "call",
        "failure_type": "AssertionError",
        "xfail_marker_present": False,
    })
    return report


class FakePage:
    def __init__(self, sanitized=True, screenshot_error=None):
        self.sanitized = sanitized
        self.screenshot_error = screenshot_error
        self.evaluate_calls = []
        self.screenshot_calls = []

    def evaluate(self, script):
        self.evaluate_calls.append(script)
        return self.sanitized

    def screenshot(self, path, full_page):
        self.screenshot_calls.append((path, full_page))
        if self.screenshot_error:
            raise self.screenshot_error
        Path(path).write_bytes(b"\x89PNG\r\n\x1a\nmock-image")


class FakeItem:
    def __init__(self, root, page=None, nodeid=NODE_ID, keywords=None):
        self.funcargs = {"page": page} if page else {}
        self.config = type("Config", (), {"rootpath": root})()
        self.nodeid = nodeid
        self.keywords = keywords or set()
        self.warnings = []

    def warn(self, warning):
        self.warnings.append(warning)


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


def test_only_diagnosed_call_assertions_are_xfail_candidates():
    test = _diagnosed_bug_report()["tests"][0]

    assert "Observed assertion failure: assert 1 == 2" in (
        automation._application_bug_description(test)
    )

    test["failure_phase"] = "setup"
    assert automation._application_bug_description(test) is None

    test["failure_phase"] = "call"
    test["failure_type"] = "TimeoutError"
    assert automation._application_bug_description(test) is None

    test["failure_type"] = "AssertionError"
    test["error"] = "Connection timed out while loading the page"
    assert automation._application_bug_description(test) is None

    test["error"] = "assert 1 == 2"
    test["xfail_marker_present"] = True
    assert automation._application_bug_description(test) is None


def test_diagnosed_failure_reuses_manual_issue_and_builds_issue_linked_xfail():
    github = FakeGitHubAPI([_issue(7, "open", marker=False)])
    report = _diagnosed_bug_report()

    automation.sync_issues(report, github, "https://github.com/run/3")

    test = report["tests"][0]
    assert test["xfail_eligible"] is True
    assert test["issue_url"].endswith("/issues/7")
    assert "[example/project#7](https://github.com/example/project/issues/7)" in (
        test["xfail_reason"]
    )
    assert "History filters clear back to their defaults." in (
        test["bug_description"]
    )
    assert github.created_issues == []


def test_diagnosed_failure_creates_issue_before_xfail_reason():
    github = FakeGitHubAPI()
    report = _diagnosed_bug_report()

    automation.sync_issues(report, github, "https://github.com/run/4")

    test = report["tests"][0]
    assert len(github.created_issues) == 1
    assert test["issue_url"].endswith("/issues/99")
    assert test["xfail_eligible"] is True
    assert test["status"] == "failed"
    assert test["issue_url"] in test["xfail_reason"]
    assert test["bug_description"] in github.created_issues[0]["body"]


def test_existing_xfail_marker_is_not_marked_for_another_xfail():
    report = _diagnosed_bug_report()
    report["tests"][0]["xfail_marker_present"] = True
    github = FakeGitHubAPI()

    automation.sync_issues(report, github, "")

    assert report["tests"][0]["xfail_eligible"] is False
    assert "xfail_reason" not in report["tests"][0]


def test_xfail_source_update_is_strict_issue_linked_and_idempotent():
    source = (
        '"""Test module."""\n'
        "from __future__ import annotations\n\n"
        "\n"
        "def test_example():\n"
        "    assert False\n"
    )
    reason = (
        "Known bug: amount is not reset. GitHub Issue: "
        "[example/project#7](https://github.com/example/project/issues/7)"
    )

    updated, changed = automation.add_xfail_marker_to_source(
        source,
        NODE_ID,
        reason,
    )

    assert changed
    assert updated.index("from __future__") < updated.index("import pytest")
    assert "@pytest.mark.xfail(" in updated
    assert "strict=True" in updated
    assert reason in updated
    compile(updated, "test_sample.py", "exec")

    repeated, changed_again = automation.add_xfail_marker_to_source(
        updated,
        NODE_ID,
        reason,
    )
    assert not changed_again
    assert repeated == updated


def test_xfail_source_update_handles_class_methods_and_existing_marker():
    source = (
        "import pytest\n\n"
        "class TestHistory:\n"
        "    @pytest.mark.parametrize('value', [1, 2])\n"
        "    def test_example(self, value):\n"
        "        assert value\n"
    )
    updated, changed = automation.add_xfail_marker_to_source(
        source,
        "tests/test_sample.py::TestHistory::test_example[parameters]",
        "Known bug: documented issue.",
    )

    assert changed
    assert updated.index("@pytest.mark.xfail") < updated.index(
        "@pytest.mark.parametrize"
    )
    assert updated.count("@pytest.mark.xfail") == 1


def test_xfail_persistence_requires_issue_url_and_eligible_diagnosis(tmp_path):
    test_file = tmp_path / "tests" / "test_sample.py"
    test_file.parent.mkdir()
    test_file.write_text("def test_example():\n    assert False\n", encoding="utf-8")
    report = {
        "tests": [
            {
                "test_id": NODE_ID,
                "file": "tests/test_sample.py",
                "xfail_eligible": True,
                "xfail_reason": "Known bug: issue-linked reason.",
                "issue_url": None,
            }
        ]
    }

    changed, errors = automation.apply_xfail_markers(report, tmp_path)

    assert changed == []
    assert errors == []
    assert "@pytest.mark.xfail" not in test_file.read_text(encoding="utf-8")


def test_xfail_persistence_modifies_test_once_after_issue_is_linked(tmp_path):
    test_file = tmp_path / "tests" / "test_sample.py"
    test_file.parent.mkdir()
    test_file.write_text("def test_example():\n    assert False\n", encoding="utf-8")
    report = {
        "tests": [
            {
                "test_id": NODE_ID,
                "file": "tests/test_sample.py",
                "status": "failed",
                "xfail_eligible": True,
                "xfail_marker_present": False,
                "xfail_reason": (
                    "Known bug: assertion evidence. GitHub Issue: "
                    "[example/project#7]"
                    "(https://github.com/example/project/issues/7)"
                ),
                "issue_url": "https://github.com/example/project/issues/7",
            }
        ]
    }

    changed, errors = automation.apply_xfail_markers(report, tmp_path)

    assert changed == ["tests/test_sample.py"]
    assert errors == []
    assert report["tests"][0]["xfail_persistence_status"] == "added"
    updated = test_file.read_text(encoding="utf-8")
    assert "strict=True" in updated
    assert "https://github.com/example/project/issues/7" in updated
    compile(updated, str(test_file), "exec")

    changed_again, errors_again = automation.apply_xfail_markers(
        report,
        tmp_path,
    )
    assert changed_again == []
    assert errors_again == []
    assert report["tests"][0]["xfail_persistence_status"] == "already_present"


def test_failure_screenshot_is_sanitized_and_uses_test_id_and_timestamp(
    tmp_path,
):
    page = FakePage()
    item = FakeItem(tmp_path, page)

    result = _capture_failure_screenshot(item)

    assert result["screenshot_status"] == "captured"
    assert result["screenshot_path"].startswith(
        "reports/failure_screenshots/"
    )
    assert "test_sample.py__test_example" in result["screenshot_path"]
    assert page.evaluate_calls == [_SCREENSHOT_REDACTION_SCRIPT]
    assert page.screenshot_calls[0][1] is True
    assert Path(tmp_path, result["screenshot_path"]).is_file()


def test_failure_screenshot_is_not_taken_for_api_only_tests(tmp_path):
    page = FakePage()
    item = FakeItem(tmp_path, page, keywords={"api"})

    result = _capture_failure_screenshot(item)

    assert result["screenshot_status"] == "not_applicable"
    assert page.evaluate_calls == []
    assert page.screenshot_calls == []


def test_unsafe_or_failed_screenshot_does_not_mask_test_failure(
    tmp_path, capsys
):
    unsafe_page = FakePage(sanitized=False)
    unsafe_item = FakeItem(tmp_path, unsafe_page)

    def reject_warning(_warning):
        raise RuntimeError("warning output unavailable")

    unsafe_item.warn = reject_warning

    unsafe_result = _capture_failure_screenshot(unsafe_item)

    assert unsafe_result["screenshot_status"] == "unsafe_skipped"
    assert unsafe_page.screenshot_calls == []
    assert "warning could not be recorded" in capsys.readouterr().out

    broken_page = FakePage(screenshot_error=OSError("disk unavailable"))
    broken_item = FakeItem(tmp_path, broken_page)
    broken_result = _capture_failure_screenshot(broken_item)

    assert broken_result["screenshot_status"] == "capture_failed"
    assert broken_item.warnings


def test_failure_asset_upload_reuses_identical_png_and_builds_raw_url(
    tmp_path, monkeypatch
):
    screenshots_dir = tmp_path / "artifact" / "failure_screenshots"
    screenshots_dir.mkdir(parents=True)
    node_hash = hashlib.sha256(NODE_ID.encode()).hexdigest()[:12]
    screenshot = screenshots_dir / (
        f"tests_test_sample.py__test_example__"
        f"20261130T100000Z__{node_hash}.png"
    )
    screenshot.write_bytes(b"\x89PNG\r\n\x1a\nsame-image")
    repository_root = tmp_path / "repo"
    (repository_root / "reports" / "failure_screenshots").mkdir(parents=True)
    monkeypatch.setenv("GITHUB_REPOSITORY", "example/project")
    monkeypatch.setenv("REPORT_BRANCH", "automation/test-failure-reports")
    report = {
        "tests": [
            {
                "test_id": NODE_ID,
                "status": "failed",
                "screenshot_path": (
                    "reports/failure_screenshots/"
                    f"{screenshot.name}"
                ),
                "screenshot_status": "captured",
            }
        ]
    }

    repeated_screenshot = screenshots_dir / (
        f"tests_test_sample.py__test_example__"
        f"20261130T100001Z__{node_hash}.png"
    )
    repeated_screenshot.write_bytes(screenshot.read_bytes())
    report["tests"][0]["screenshot_path"] = (
        "reports/failure_screenshots/"
        f"{repeated_screenshot.name}"
    )
    automation.prepare_failure_assets(
        report,
        repository_root,
        screenshots_dir,
    )
    first_asset = report["tests"][0]["screenshot_asset_path"]
    first_url = report["tests"][0]["screenshot_url"]

    automation.prepare_failure_assets(
        report,
        repository_root,
        screenshots_dir,
    )

    assert report["tests"][0]["screenshot_asset_path"] == first_asset
    assert report["tests"][0]["screenshot_url"] == first_url
    assert first_url.startswith(
        "https://raw.githubusercontent.com/example/project/"
        "automation/test-failure-reports/reports/failure_screenshots/"
    )
    assert len(list(
        (repository_root / "reports" / "failure_screenshots").glob("*.png")
    )) == 1


def test_screenshot_attachment_preserves_issue_body_and_prevents_duplicates():
    issue = _issue(7, "open", marker=False)
    issue["body"] = "Original issue description.\n\n![old screenshot](old.png)"
    github = FakeGitHubAPI([issue])
    report = _report()
    report["tests"][0].update({
        "issue_url": issue["html_url"],
        "issue_number": 7,
        "screenshot_upload_status": "pending",
        "screenshot_sha256": "a" * 64,
        "screenshot_url": "https://raw.githubusercontent.com/example/project/branch/reports/failure_screenshots/test.png",
        "failure_timestamp": "2026-11-30T10:00:00+00:00",
        "bug_description": "Displayed amount was incorrect.",
    })

    automation.attach_screenshots_to_issues(report, github)
    report["tests"][0]["screenshot_upload_status"] = "pending"
    automation.attach_screenshots_to_issues(report, github)

    body = github.issue_bodies[7]
    assert body.startswith("Original issue description.")
    assert "![old screenshot](old.png)" in body
    assert "![Sanitized failure screenshot" in body
    assert "Displayed amount was incorrect." in body
    assert body.count("failure-screenshot-sha256") == 1
    assert len(github.updated_issues) == 1
    assert report["tests"][0]["screenshot_upload_status"] == "already_attached"


def test_screenshot_is_added_to_newly_created_issue():
    github = FakeGitHubAPI()
    report = _diagnosed_bug_report()

    automation.sync_issues(report, github, "https://github.com/run/5")
    report["tests"][0].update({
        "screenshot_upload_status": "pending",
        "screenshot_sha256": "c" * 64,
        "screenshot_url": "https://raw.githubusercontent.com/example/project/branch/test.png",
        "failure_timestamp": "2026-11-30T10:00:00+00:00",
    })

    automation.attach_screenshots_to_issues(report, github)

    assert len(github.created_issues) == 1
    body = github.issue_bodies[99]
    assert "failure-screenshot-sha256" in body
    assert "![Sanitized failure screenshot" in body
    assert report["tests"][0]["screenshot_upload_status"] == "uploaded"


def test_screenshot_attachment_failure_is_logged_without_stopping_reporting(
    capsys,
):
    class UnavailableGitHub(FakeGitHubAPI):
        def get_issue(self, issue_number):
            raise requests.ConnectionError("private token must not be logged")

    report = _report()
    report["tests"][0].update({
        "issue_url": "https://github.com/example/project/issues/7",
        "issue_number": 7,
        "screenshot_upload_status": "pending",
        "screenshot_sha256": "b" * 64,
        "screenshot_url": "https://raw.githubusercontent.com/example/project/branch/test.png",
    })

    automation.attach_screenshots_to_issues(report, UnavailableGitHub())

    output = capsys.readouterr().out
    assert "could not be attached" in output
    assert "private token" not in output
    assert report["automation"]["screenshot_upload"] == "failed"
    assert report["tests"][0]["screenshot_upload_status"] == "failed"


def test_github_api_reads_and_updates_issue_body():
    session = FakeHTTPSession([
        FakeResponse(payload={"number": 7, "body": "Existing description"}),
        FakeResponse(payload={"number": 7, "body": "Updated description"}),
    ])
    github = automation.GitHubAPI(
        "example/project",
        "token",
        "https://api.github.com",
        session=session,
    )

    issue = github.get_issue(7)
    updated = github.update_issue_body(7, "Updated description")

    assert issue["body"] == "Existing description"
    assert updated["body"] == "Updated description"
    assert session.calls[0][0:2] == (
        "GET",
        "https://api.github.com/repos/example/project/issues/7",
    )
    assert session.calls[1][0] == "PATCH"
    assert session.calls[1][2]["json"] == {"body": "Updated description"}


def test_github_api_reads_repository_default_branch():
    session = FakeHTTPSession([
        FakeResponse(payload={"default_branch": "main"}),
    ])
    github = automation.GitHubAPI(
        "example/project",
        "token",
        "https://api.github.com",
        session=session,
    )

    assert github.get_repository()["default_branch"] == "main"
    assert session.calls[0][0:2] == (
        "GET",
        "https://api.github.com/repos/example/project",
    )


def test_local_report_branches_are_stable_and_separate_from_ci_branch():
    assert local_failure_automation._report_branch("main", "main") == (
        "automation/local-failure-reports/main-"
        + hashlib.sha256(b"main").hexdigest()[:10]
    )
    assert local_failure_automation._report_branch("feature/qa", "main") == (
        "automation/local-failure-reports/feature-qa-"
        + hashlib.sha256(b"feature/qa").hexdigest()[:10]
    )


def test_local_issue_sync_ignores_environment_failures():
    diagnosed = _diagnosed_bug_report()["tests"][0]
    setup_error = dict(diagnosed)
    setup_error.update({
        "test_id": "tests/test_sample.py::test_setup_error",
        "test_key": "setup-error",
        "failure_phase": "setup",
        "failure_type": "RuntimeError",
        "error": "Browser fixture could not start.",
    })
    report = {"tests": [diagnosed, setup_error], "automation": {}}
    github = FakeGitHubAPI()

    assert local_failure_automation._sync_diagnosed_issues(report, github)

    assert len(github.created_issues) == 1
    assert github.created_issues[0]["title"].endswith("test_example")
    assert setup_error.get("issue_url") is None


def test_local_issue_sync_skips_when_no_application_bug_is_diagnosed():
    report = _diagnosed_bug_report()
    report["tests"][0].update({
        "failure_phase": "setup",
        "failure_type": "TimeoutError",
        "error": "Browser setup timed out.",
    })
    github = FakeGitHubAPI()

    assert not local_failure_automation._sync_diagnosed_issues(report, github)

    assert github.created_issues == []
    assert report["automation"]["issue_sync"] == "not_needed"


def test_local_report_worktree_creates_branch_pr_without_live_git(
    tmp_path, monkeypatch
):
    repository_root = tmp_path / "repository"
    repository_root.mkdir()
    source_test = repository_root / "tests" / "test_sample.py"
    source_test.parent.mkdir()
    source_test.write_text("def test_example():\n    assert True\n", encoding="utf-8")
    worktree = tmp_path / "worktree"
    github = FakeGitHubAPI()
    git_calls = []
    diff_calls = iter([1, 0])

    def fake_git(_root, *arguments, **_kwargs):
        git_calls.append(arguments)
        if arguments[:2] == ("worktree", "add"):
            target = Path(arguments[3])
            target.mkdir()
            (target / "tests").mkdir()
            (target / "tests" / "test_sample.py").write_text(
                source_test.read_text(encoding="utf-8"),
                encoding="utf-8",
            )
        return type(
            "GitResult",
            (),
            {
                "stdout": "",
                "returncode": next(diff_calls)
                if arguments[:2] == ("diff", "--cached")
                else 0,
            },
        )()

    monkeypatch.setattr(local_failure_automation, "_git", fake_git)
    monkeypatch.setattr(
        local_failure_automation,
        "_setup_git_auth",
        lambda *_args: None,
    )
    monkeypatch.setattr(
        automation,
        "prepare_failure_assets",
        lambda *args, **_kwargs: args[0],
    )
    monkeypatch.setattr(
        automation,
        "apply_xfail_markers",
        lambda *_args: ([], []),
    )
    monkeypatch.setattr(automation, "_write_report", lambda *args: None)
    monkeypatch.setattr(
        automation,
        "attach_screenshots_to_issues",
        lambda *_args: None,
    )

    local_failure_automation._prepare_worktree(
        repository_root,
        worktree,
        {"tests": []},
        github,
        "example/project",
        "main",
        "automation/local-failure-reports/main-test",
        "mock-token",
    )

    assert any(call[0] == "push" for call in git_calls)
    assert len(github.created_pull_requests) == 1


def test_local_pytest_hook_requires_explicit_opt_in_and_skips_actions(
    tmp_path, monkeypatch, capsys
):
    class Config:
        rootpath = tmp_path

        def __init__(self, enabled):
            self.enabled = enabled

        def getoption(self, _name):
            return self.enabled

    class Session:
        def __init__(self, enabled):
            self.config = Config(enabled)

    calls = []
    monkeypatch.setattr(
        local_failure_automation,
        "run_local_failure_automation",
        lambda *args: calls.append(args),
    )
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("DUMMYPAY_TEST_REPORT_PATH", raising=False)
    monkeypatch.delenv("DUMMYPAY_DASHBOARD_PATH", raising=False)

    local_failure_automation.pytest_sessionfinish(Session(False), 1)
    assert calls == []

    local_failure_automation.pytest_sessionfinish(Session(True), 1)
    assert len(calls) == 1
    assert calls[0][1:] == (
        tmp_path / "reports" / "test_results.json",
        tmp_path / "reports" / "dashboard.html",
    )

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    local_failure_automation.pytest_sessionfinish(Session(True), 1)
    assert len(calls) == 1
    assert "already handles report publishing" in capsys.readouterr().out


def test_local_automation_processes_failures_without_touching_live_git(
    tmp_path, monkeypatch
):
    report_file = tmp_path / "test_results.json"
    dashboard_file = tmp_path / "dashboard.html"
    report = _diagnosed_bug_report()
    report_file.write_text(json.dumps(report), encoding="utf-8")

    class LocalGitHub(FakeGitHubAPI):
        def get_repository(self):
            return {"default_branch": "main"}

    github = LocalGitHub()
    monkeypatch.setattr(
        local_failure_automation,
        "_github_token",
        lambda: "mock-token",
    )
    monkeypatch.setattr(
        local_failure_automation,
        "_repository_from_remote",
        lambda _root: "example/project",
    )
    git_calls = iter(["feature/qa", "", "abc123"])
    monkeypatch.setattr(
        local_failure_automation,
        "_git",
        lambda *_args, **_kwargs: type(
            "GitResult",
            (),
            {"stdout": next(git_calls)},
        )(),
    )
    monkeypatch.setattr(automation, "GitHubAPI", lambda *_args: github)
    monkeypatch.setattr(
        automation,
        "sync_issues",
        lambda value, api, _run_url: (
            api.create_issue("failure", "details"),
            value["tests"][0].update({
                "issue_url": "https://github.com/example/project/issues/99",
                "issue_number": 99,
                "xfail_eligible": True,
            }),
        ),
    )
    publish_calls = []
    monkeypatch.setattr(
        local_failure_automation,
        "_prepare_worktree",
        lambda *args: publish_calls.append(args),
    )
    report_writes = []
    monkeypatch.setattr(
        automation,
        "_write_report",
        lambda value, report_path, dashboard_path: report_writes.append(
            (value.copy(), report_path, dashboard_path)
        ),
    )

    assert local_failure_automation.run_local_failure_automation(
        tmp_path,
        report_file,
        dashboard_file,
    )
    assert len(publish_calls) == 1
    assert publish_calls[0][5:7] == (
        "feature/qa",
        local_failure_automation._report_branch("feature/qa", "main"),
    )
    assert report_writes[-1][0]["automation"]["local_automation"] == "completed"
    assert report_writes[-1][1:] == (
        report_file.resolve(),
        dashboard_file.resolve(),
    )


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
    assert result["test_key"] == _stable_test_key(parameterized_id)
    assert "user@example.com" not in result["test_key"]
    assert result["severity"] == "medium"
    assert "user@example.com" not in json.dumps(result)
    assert "secret" not in json.dumps(result)
    assert automation._application_bug_description(result) is None
    assert not automation._matches_node(
        {
            "title": safe_node_id,
            "body": safe_node_id,
            "state": "open",
        },
        result,
    )
    assert automation._matches_node(
        _issue(7, "open", node_id=safe_node_id),
        result,
    )


def test_parameterized_node_ids_have_distinct_issues_without_exposing_values():
    first, second = _report()["tests"][0], _report()["tests"][0].copy()
    safe_node_id = "tests/test_login.py::test_login[parameters]"
    first["test_id"] = second["test_id"] = safe_node_id
    first["test_name"] = second["test_name"] = "test_login[parameters]"
    first["test_key"] = _stable_test_key(
        "tests/test_login.py::test_login[user-a]",
        parameter_index=1,
    )
    second["test_key"] = _stable_test_key(
        "tests/test_login.py::test_login[user-b]",
        parameter_index=2,
    )
    report = {"tests": [first, second]}
    github = FakeGitHubAPI()

    automation.sync_issues(report, github, "https://example/run/1")

    assert len(github.created_issues) == 2
    assert "user-a" not in json.dumps(github.created_issues)
    assert "user-b" not in json.dumps(github.created_issues)
    assert (
        automation._node_marker(first["test_key"])
        != automation._node_marker(second["test_key"])
    )


def test_collection_assigns_stable_private_keys_to_parameterized_nodes():
    parameter_ids = [
        "tests/test_login.py::test_login[user-a@example.com]",
        "tests/test_login.py::test_login[user-b@example.com]",
    ]
    original_data = pytest_dashboard._dashboard_data
    pytest_dashboard._dashboard_data = {
        "descriptions": {},
        "xfail_markers": {},
        "test_keys": {},
    }

    class CollectedItem:
        def __init__(self, nodeid, parameter_index):
            self.nodeid = nodeid
            self.obj = None
            self.callspec = type(
                "CallSpec",
                (),
                {"indices": {"email": parameter_index}},
            )()

        def get_closest_marker(self, name):
            return None

    try:
        pytest_dashboard.pytest_collection_modifyitems(
            None,
            None,
            [
                CollectedItem(nodeid, parameter_index)
                for parameter_index, nodeid in enumerate(parameter_ids)
            ],
        )
        keys = pytest_dashboard._dashboard_data["test_keys"]

        assert len(set(keys.values())) == 2
        assert all(
            "user-a" not in key and "user-b" not in key
            for key in keys.values()
        )
    finally:
        pytest_dashboard._dashboard_data = original_data


def test_report_sanitization_covers_ids_tracebacks_and_personal_data():
    report = {
        "tests": [
            {
                "test_id": "test_login[user@example.com]",
                "started_at": "2026-11-30T20:10:00+02:00",
                "error": (
                    "email=user@example.com password='my secret value' "
                    "Bearer tokenvalue C:\\Users\\Alice\\repo "
                    "callback 123-456-7890 Visa ending in 4567"
                ),
                "description": "Contact admin@example.com",
                "payment_details": {
                    "card_number": "4111111111111111",
                    "cvv": "123",
                    "account_number": "12345678",
                    "contact_email": "private@example.com",
                },
            }
        ]
    }

    safe_report = sanitize_report_data(
        report,
        secrets=["my secret value", "private-api-key"],
    )
    serialized = json.dumps(safe_report)

    assert "user@example.com" not in serialized
    assert "2026-11-30T20:10:00+02:00" in serialized
    assert "admin@example.com" not in serialized
    assert "my secret value" not in serialized
    assert "tokenvalue" not in serialized
    assert "Alice" not in serialized
    assert "123-456-7890" not in serialized
    assert "4111111111111111" not in serialized
    assert "12345678" not in serialized
    assert "private@example.com" not in serialized
    assert "Visa ending in 4567" not in serialized
    assert safe_report["tests"][0]["payment_details"] == "[REDACTED]"


def test_dashboard_renders_xfail_issue_and_sanitized_screenshot_links(
    tmp_path, monkeypatch
):
    report_file = tmp_path / "test_results.json"
    dashboard_file = tmp_path / "dashboard.html"
    report_file.write_text(
        json.dumps({
            "summary": {
                "total": 1,
                "passed": 0,
                "failed": 0,
                "xfailed": 1,
                "xpassed": 0,
                "skipped": 0,
                "exit_status": 0,
            },
            "tests": [{
                "test_id": NODE_ID,
                "test_name": "test_example",
                "file": "tests/test_sample.py",
                "module": "test_sample",
                "status": "xfailed",
                "priority": "high",
                "severity": "medium",
                "duration": 0.1,
                "test_type": ["regression"],
                "bug_description": "The displayed balance is incorrect.",
                "xfail_reason": (
                    "Known bug: The displayed balance is incorrect. "
                    "GitHub Issue: "
                    "https://github.com/usereff/Project_-DummyPay/issues/42"
                ),
                "issue_url": (
                    "https://github.com/usereff/Project_-DummyPay/issues/42"
                ),
                "issue_number": 42,
                "screenshot_url": (
                    "https://raw.githubusercontent.com/usereff/"
                    "Project_-DummyPay/automation/test-failure-reports/"
                    "reports/failure_screenshots/failure.png"
                ),
            }],
        }),
        encoding="utf-8",
    )
    monkeypatch.setattr(dashboard_generator, "DATA_FILE", report_file)
    monkeypatch.setattr(dashboard_generator, "OUTPUT_FILE", dashboard_file)

    dashboard_generator.generate_dashboard()
    html = dashboard_file.read_text(encoding="utf-8")

    assert '"status": "xfailed"' in html
    assert 'String(test.status || "unknown").toUpperCase()' in html
    assert "The displayed balance is incorrect." in html
    assert "https://github.com/usereff/Project_-DummyPay/issues/42" in html
    assert (
        "https://raw.githubusercontent.com/usereff/Project_-DummyPay/"
        "automation/test-failure-reports/reports/"
        "failure_screenshots/failure.png"
    ) in html
    assert (
        'View GitHub issue #${escapeHTML(test.issue_number || "")}'
        in html
    )
    assert (
        'src="${escapeHTML(safeScreenshotUrl(test.screenshot_url))}"'
        in html
    )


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
    assert "reports/failure_screenshots/" in workflow
    assert "prepare-failure-assets" in workflow
    assert "apply-xfails" in workflow
    assert "automation/local-failure-reports/**" in workflow
    assert "attach-screenshots" in workflow
    assert "git add -f reports/failure_screenshots" in workflow
    dashboard_template = Path(
        "utilities/reporting/dashboard_template.html"
    ).read_text(encoding="utf-8")
    assert "<th>SEVERITY</th>" in dashboard_template
    assert "<th>TEST ID / NODE ID</th>" in dashboard_template
    assert 'test.severity || "medium"' in dashboard_template
    assert "safeScreenshotUrl(test.screenshot_url)" in dashboard_template
    assert "test.xfail_reason" in dashboard_template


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
