# Project_-DummyPay

## Test plans

- [STP — תוכנית בדיקות מערכת](docs/test-plans/STP.md)
- [STD — תיאור בדיקות מערכת](docs/test-plans/STD.md) (כולל את כל שבע הלשוניות שבגיליון המקור)

## CI

GitHub Actions runs the full pytest suite on pushes and manual dispatches. Create a GitHub environment named `myEnv` and add `DUMMYPAY_EMAIL`, `DUMMYPAY_PASSWORD`, and `DUMMYPAY_RECIPIENT_EMAIL` as secrets for that environment before enabling the workflow. Pull requests run only the focused tests that do not require credentials; fork PRs are never given environment secrets or write permissions.

The read-only test job stores a sanitized pytest report, dashboard, and eligible UI failure screenshots even if pytest fails. On trusted pushes (or opted-in manual runs), a separate write job creates or updates an issue for each failed test and opens or reuses one report PR. Existing manual issues are matched by the test node id in their title/body; issues created by automation also carry a stable node-id marker. Closed matches cause a new issue marked as recurring. Failures get Severity Medium by default, shown in issues and the dashboard. The pytest job remains red independently of issue/PR automation failures.

Only call-phase `AssertionError` failures with assertion evidence and no known network, timeout, authentication, or browser-environment indicators are eligible for automatic XFAIL. The first run remains failed. After an Issue is linked, a strict XFAIL annotation is added to the report PR for manual review; it takes effect only after that PR is manually merged. Existing XFAIL markers are not duplicated, and an unexpected pass remains a strict XPASS failure. Report PRs are never merged automatically.

Parameterized cases retain unique, hashed node-id markers without exporting parameter values. They can receive Issues, but automatic XFAIL is skipped for them because a function-level marker would suppress every parameter case; annotate such cases individually during review.

Playwright screenshots are captured before fixture teardown, with form values and common personal/payment data masked. Screenshots are skipped if sanitization cannot be verified or the page contains canvas/video/iframe content; API-marked tests are not screenshotted. The write job stores eligible PNGs in `reports/failure_screenshots/` on the report branch, then appends a Markdown image reference to the matching Issue without replacing its existing description or screenshots. Image hashes prevent repeat uploads. A screenshot upload/attachment failure is logged and does not undo the Issue or report.

Pushes to the report branch do not trigger the push workflow. The generated PR can run the focused, read-only pull-request checks (including when its XFAIL test file changes); it never starts the write job. Report-only PR updates are ignored by the path filters. To validate the generated report PR with the full suite, manually run the workflow on branch `automation/test-failure-reports` with `run_automation_pr_checks` enabled; this starts the test job without GitHub write permissions.

The dedicated report job uses `GITHUB_TOKEN` with `contents`, `issues`, and `pull-requests` write permissions. Enable **Allow GitHub Actions to create and approve pull requests** in repository Actions settings. The pytest jobs receive only read access; fork PR checks receive no secrets.

### Local failure automation

Local test runs do not write to GitHub unless explicitly enabled. To run pytest
and then synchronize failures, add `--github-failure-automation`:

```powershell
gh auth login
python -m pytest --github-failure-automation
```

The authenticated GitHub account needs permission to write repository contents,
issues, and pull requests. The automation reuses or creates matching Issues,
and creates or updates an isolated report branch and review PR. It does not
commit to or switch the current branch, and never merges a PR. The initial test
run keeps its original exit status; an eligible bug's strict XFAIL is proposed
for review in the PR and applies after that PR is merged. Without the option,
pytest remains local and read-only with respect to GitHub.

## API transfer test

The API transfer test performs a permanent 100-minor-unit transfer through the
backend. The intended `DUMMYPAY_RUN_API_TESTS` skip guard is currently
commented out in the test, so the test is **not skipped by default** and the
environment variable does not gate it. Full-suite runs with configured
credentials execute both the UI transfer and this API transfer. Use dedicated
test accounts and recipient credentials only; never use production accounts.
The test also requires `DUMMYPAY_ANON_KEY` containing the Supabase publishable
key.

To run the test intentionally with dedicated test accounts:

```powershell
python -m pytest tests/test_sendmoney_api.py
```

Do not use a service-role key.

## Payment cards UI test

Run the Payment Cards browser test with the configured test account:

```powershell
python -m pytest tests/test_payment_cards.py
```

The tests cover successful and rejected card additions, plus removal of a
test-created card. Cards created by these tests are removed after verification.
