"""Opt-in local pytest integration for GitHub failure reporting."""

import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import pytest
import requests

from utilities.reporting import github_issue_automation as automation


_AUTOMATION_BRANCH_PREFIX = "automation/local-failure-reports/"


class LocalAutomationError(Exception):
    """A safe, user-facing local automation failure."""


def pytest_addoption(parser):
    group = parser.getgroup("github")
    group.addoption(
        "--github-failure-automation",
        action="store_true",
        default=False,
        help=(
            "After pytest, sync diagnosed failures to GitHub and create or "
            "update a review PR."
        ),
    )


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    if not session.config.getoption("--github-failure-automation"):
        return
    if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
        print(
            "\nGitHub failure automation skipped: "
            "GitHub Actions already handles report publishing."
        )
        return

    root = Path(session.config.rootpath)
    report_file = Path(os.environ.get(
        "DUMMYPAY_TEST_REPORT_PATH",
        root / "reports" / "test_results.json",
    ))
    dashboard_file = Path(os.environ.get(
        "DUMMYPAY_DASHBOARD_PATH",
        root / "reports" / "dashboard.html",
    ))
    try:
        run_local_failure_automation(root, report_file, dashboard_file)
    except (LocalAutomationError, OSError) as error:
        reason = (
            str(error)
            if isinstance(error, LocalAutomationError)
            else type(error).__name__
        )
        print(f"\nGitHub failure automation failed: {reason}")
        _record_local_failure(report_file, dashboard_file, reason)


def _git(repository_root, *arguments, check=True, env=None):
    try:
        result = subprocess.run(
            ["git", *arguments],
            cwd=repository_root,
            env=env,
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as error:
        raise LocalAutomationError("Git is unavailable.") from error

    if check and result.returncode:
        raise LocalAutomationError(
            f"Git operation failed ({arguments[0]})."
        )
    return result


def _github_token():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        return token.strip()
    try:
        result = subprocess.run(
            ["gh", "auth", "token"],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as error:
        raise LocalAutomationError(
            "Set GH_TOKEN or sign in with GitHub CLI (gh auth login)."
        ) from error
    if result.returncode or not result.stdout.strip():
        raise LocalAutomationError(
            "Set GH_TOKEN or sign in with GitHub CLI (gh auth login)."
        )
    return result.stdout.strip()


def _repository_from_remote(repository_root):
    result = _git(repository_root, "remote", "get-url", "origin")
    remote = result.stdout.strip()
    ssh_match = re.fullmatch(
        r"git@github\.com:([^/]+)/([^/]+?)(?:\.git)?",
        remote,
    )
    if ssh_match:
        return f"{ssh_match.group(1)}/{ssh_match.group(2)}"

    https_match = re.fullmatch(
        r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?",
        remote,
    )
    if https_match:
        return f"{https_match.group(1)}/{https_match.group(2)}"
    raise LocalAutomationError(
        "The origin remote must point to a GitHub repository."
    )


def _report_branch(base_branch, default_branch):
    base_key = re.sub(r"[^A-Za-z0-9._-]+", "-", base_branch).strip("-")
    base_key = base_key[:40] or "branch"
    digest = hashlib.sha256(base_branch.encode("utf-8")).hexdigest()[:10]
    return f"{_AUTOMATION_BRANCH_PREFIX}{base_key}-{digest}"


def _record_local_failure(report_file, dashboard_file, reason):
    try:
        report = json.loads(report_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    report.setdefault("automation", {})["local_automation"] = "failed"
    report["automation"]["local_automation_error"] = reason
    if report.get("automation", {}).get("issue_sync") == "pending":
        report["automation"]["issue_sync"] = "failed"
    try:
        automation._write_report(report, report_file, dashboard_file)
    except (OSError, ValueError):
        print("The local test report could not record the automation error.")


def _report_has_failures(report):
    return any(
        test.get("status") in {"failed", "xpassed"}
        for test in report.get("tests", [])
    ) or report.get("summary", {}).get("exit_status", 0) != 0


def _sync_diagnosed_issues(report, github):
    candidates = []
    for test in report.get("tests", []):
        bug_description = automation._application_bug_description(test)
        if bug_description:
            candidate = dict(test)
            candidate["bug_description"] = bug_description
            candidates.append(candidate)

    if not candidates:
        report.setdefault("automation", {})["issue_sync"] = "not_needed"
        return False

    candidate_report = dict(report)
    candidate_report["tests"] = candidates
    automation.sync_issues(candidate_report, github, "")
    candidates_by_key = {
        test.get("test_key") or test["test_id"]: test
        for test in candidate_report["tests"]
    }
    issue_fields = (
        "issue_url",
        "issue_number",
        "severity",
        "bug_description",
        "xfail_eligible",
        "xfail_reason",
    )
    for test in report.get("tests", []):
        key = test.get("test_key") or test["test_id"]
        candidate = candidates_by_key.get(key)
        if candidate:
            for field in issue_fields:
                if field in candidate:
                    test[field] = candidate[field]
    report["automation"].update(candidate_report.get("automation", {}))
    return True


def _source_matches_workspace(test, repository_root, worktree):
    relative_file = test.get("test_id", "").split("::", 1)[0]
    if not relative_file:
        return False
    source = (repository_root / relative_file).resolve()
    target = (worktree / relative_file).resolve()
    tests_root = (repository_root / "tests").resolve()
    worktree_tests_root = (worktree / "tests").resolve()
    if (
        source == tests_root
        or target == worktree_tests_root
        or tests_root not in source.parents
        or worktree_tests_root not in target.parents
    ):
        return False
    try:
        return source.read_bytes() == target.read_bytes()
    except OSError:
        return False


def _prepare_worktree(
    repository_root,
    worktree,
    report,
    github,
    repository,
    base_branch,
    report_branch,
    token,
):
    _git(
        repository_root,
        "fetch",
        "origin",
        f"+refs/heads/{base_branch}:refs/remotes/origin/{base_branch}",
    )
    remote_report = _git(
        repository_root,
        "ls-remote",
        "--heads",
        "origin",
        f"refs/heads/{report_branch}",
    ).stdout.strip()
    report_branch_exists = bool(remote_report)
    if report_branch_exists:
        _git(
            repository_root,
            "fetch",
            "origin",
            f"+refs/heads/{report_branch}:refs/remotes/origin/{report_branch}",
        )
        start_ref = f"refs/remotes/origin/{report_branch}"
    else:
        start_ref = f"refs/remotes/origin/{base_branch}"

    _git(
        repository_root,
        "worktree",
        "add",
        "--detach",
        str(worktree),
        start_ref,
    )

    source_mismatches = []
    for test in report.get("tests", []):
        if test.get("xfail_eligible") and not _source_matches_workspace(
            test,
            repository_root,
            worktree,
        ):
            test["xfail_eligible"] = False
            test["xfail_persistence_status"] = "source_mismatch"
            source_mismatches.append(test.get("test_id", "unknown"))

    screenshots_root = repository_root / "reports" / "failure_screenshots"
    automation.prepare_failure_assets(
        report,
        worktree,
        screenshots_root,
        repository=repository,
        branch=report_branch,
    )
    changed_files, errors = automation.apply_xfail_markers(report, worktree)
    report.setdefault("automation", {})["xfail_persistence"] = (
        "failed" if errors else "partial" if source_mismatches else "completed"
    )
    persistence_messages = errors + [
        f"Source differs from the PR base: {test_id}"
        for test_id in source_mismatches
    ]
    if persistence_messages:
        report["automation"]["xfail_persistence_error"] = "; ".join(
            persistence_messages
        )

    branch_report = worktree / "reports" / "test_results.json"
    branch_dashboard = worktree / "reports" / "dashboard.html"
    automation._write_report(report, branch_report, branch_dashboard)

    staged_paths = list(changed_files)
    staged_paths.extend([
        "reports/test_results.json",
        "reports/dashboard.html",
    ])
    for test in report.get("tests", []):
        asset_path = test.get("screenshot_asset_path")
        if asset_path:
            staged_paths.append(asset_path)
    _git(
        worktree,
        "add",
        "-f",
        "--",
        *sorted(set(staged_paths)),
    )
    staged = _git(
        worktree,
        "diff",
        "--cached",
        "--quiet",
        check=False,
    )
    if staged.returncode not in {0, 1}:
        raise LocalAutomationError("Could not inspect staged report changes.")

    git_env = os.environ.copy()
    git_env["GH_TOKEN"] = token
    if staged.returncode == 1:
        _git(worktree, "config", "user.name", "DummyPay QA Automation")
        _git(
            worktree,
            "config",
            "user.email",
            "41898282+Copilot@users.noreply.github.com",
        )
        _git(
            worktree,
            "commit",
            "-m",
            "docs: update local test failure report",
        )
        _setup_git_auth(worktree, git_env)
        _git(
            worktree,
            "push",
            "origin",
            f"HEAD:refs/heads/{report_branch}",
            env=git_env,
        )
        report_branch_exists = True
    elif not report_branch_exists:
        raise LocalAutomationError(
            "No report changes were produced, so a report PR cannot be opened."
        )

    automation.attach_screenshots_to_issues(report, github)
    automation._write_report(report, branch_report, branch_dashboard)
    _git(worktree, "add", "-f", "--", "reports/test_results.json", "reports/dashboard.html")
    staged = _git(
        worktree,
        "diff",
        "--cached",
        "--quiet",
        check=False,
    )
    if staged.returncode == 1:
        _git(worktree, "commit", "-m", "docs: record screenshot status")
        _git(
            worktree,
            "push",
            "origin",
            f"HEAD:refs/heads/{report_branch}",
            env=git_env,
        )

    pull_request, created = automation.ensure_report_pr(
        github,
        report_branch,
        base_branch,
    )
    action = "Created" if created else "Reused existing"
    print(
        f"{action} GitHub failure-report PR "
        f"#{pull_request['number']}: {pull_request.get('html_url', '')}"
    )


def _setup_git_auth(repository_root, env):
    try:
        result = subprocess.run(
            ["gh", "auth", "setup-git"],
            cwd=repository_root,
            env=env,
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as error:
        raise LocalAutomationError(
            "GitHub CLI (gh) is required to push the report branch."
        ) from error
    if result.returncode:
        raise LocalAutomationError(
            "GitHub CLI could not configure authenticated Git access."
        )


def run_local_failure_automation(
    repository_root,
    report_file,
    dashboard_file,
):
    """Sync a local pytest failure and publish isolated review changes."""

    repository_root = Path(repository_root).resolve()
    report_file = Path(report_file).resolve()
    dashboard_file = Path(dashboard_file).resolve()
    try:
        report = json.loads(report_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise LocalAutomationError(
            "The sanitized pytest report could not be read."
        ) from error
    if not _report_has_failures(report):
        return False

    report["automation"] = {"issue_sync": "pending", "local_automation": "running"}
    automation._write_report(report, report_file, dashboard_file)

    token = _github_token()
    repository = _repository_from_remote(repository_root)
    current_branch = _git(
        repository_root,
        "branch",
        "--show-current",
    ).stdout.strip()
    github = automation.GitHubAPI(
        repository,
        token,
        os.environ.get("GITHUB_API_URL", "https://api.github.com"),
    )

    try:
        repository_data = github.get_repository()
        default_branch = repository_data["default_branch"]
        base_branch = current_branch or default_branch
        if base_branch.startswith("automation/"):
            base_branch = default_branch
        if not re.fullmatch(r"[A-Za-z0-9._/-]+", base_branch):
            raise LocalAutomationError("The Git base branch name is invalid.")
        _git(repository_root, "check-ref-format", "--branch", base_branch)

        report["commit"] = _git(
            repository_root,
            "rev-parse",
            "HEAD",
        ).stdout.strip()
        if not _sync_diagnosed_issues(report, github):
            report["automation"]["local_automation"] = "completed"
            automation._write_report(report, report_file, dashboard_file)
            print(
                "No diagnosed application bug was eligible for "
                "GitHub Issue/PR automation."
            )
            return False
        report["automation"]["local_automation"] = "publishing"
        automation._write_report(report, report_file, dashboard_file)

        report_branch = _report_branch(base_branch, default_branch)
        with tempfile.TemporaryDirectory(
            prefix="dummypay-failure-automation-"
        ) as temporary_directory:
            worktree = Path(temporary_directory) / "worktree"
            try:
                _prepare_worktree(
                    repository_root,
                    worktree,
                    report,
                    github,
                    repository,
                    base_branch,
                    report_branch,
                    token,
                )
            finally:
                if worktree.exists():
                    cleanup = _git(
                        repository_root,
                        "worktree",
                        "remove",
                        "--force",
                        str(worktree),
                        check=False,
                    )
                    if cleanup.returncode:
                        _git(
                            repository_root,
                            "worktree",
                            "prune",
                            check=False,
                        )

        report["automation"]["local_automation"] = "completed"
        automation._write_report(report, report_file, dashboard_file)
        return True
    except (requests.RequestException, KeyError, ValueError) as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        safe_reason = f"HTTP {status}" if status else type(error).__name__
        report.setdefault("automation", {})["issue_sync"] = "failed"
        report["automation"]["local_automation"] = "failed"
        report["automation"]["local_automation_error"] = safe_reason
        automation._write_report(report, report_file, dashboard_file)
        raise LocalAutomationError(
            f"GitHub reporting failed ({safe_reason})."
        ) from error
    except LocalAutomationError as error:
        report.setdefault("automation", {})["local_automation"] = "failed"
        report["automation"]["local_automation_error"] = str(error)
        automation._write_report(report, report_file, dashboard_file)
        raise
