# Project_-DummyPay

## Test plans

- [STP — תוכנית בדיקות מערכת](docs/test-plans/STP.md)
- [STD — תיאור בדיקות מערכת](docs/test-plans/STD.md) (כולל את כל שבע הלשוניות שבגיליון המקור)

## CI

GitHub Actions runs the full pytest suite on pushes and manual dispatches. Create a GitHub environment named `myEnv` and add `DUMMYPAY_EMAIL`, `DUMMYPAY_PASSWORD`, and `DUMMYPAY_RECIPIENT_EMAIL` as secrets for that environment before enabling the workflow. Pull requests run only the focused tests that do not require credentials; fork PRs are never given environment secrets or write permissions.

The read-only test job stores a sanitized pytest report and dashboard artifact even if pytest fails. On trusted pushes (or opted-in manual runs), a separate write job creates or updates an issue for each failed test and opens or reuses one report PR. Existing manual issues are matched by the test node id in their title/body; issues created by automation also carry a stable node-id marker. Closed matches cause a new issue marked as recurring. Failures get Severity Medium by default, shown in issues and the dashboard. The pytest job remains red independently of issue/PR automation failures. Tests are never changed to XFAIL automatically, and report PRs are never merged automatically.

Report PR branch pushes and report-only PR changes do not trigger another CI run. To validate the generated report PR, manually run the workflow on branch `automation/test-failure-reports` with `run_automation_pr_checks` enabled; this starts the read-only test job only.

The dedicated report job uses `GITHUB_TOKEN` with `contents`, `issues`, and `pull-requests` write permissions. Enable **Allow GitHub Actions to create and approve pull requests** in repository Actions settings. The pytest jobs receive only read access; fork PR checks receive no secrets.

## API transfer test

The API transfer test uses the same sender and recipient credentials, plus
`DUMMYPAY_ANON_KEY` containing the Supabase publishable key. It is skipped by
default because successful transfers are permanent ledger entries. To run it
locally, set those variables and explicitly opt in:

```powershell
$env:DUMMYPAY_RUN_API_TESTS = "true"
python -m pytest tests/test_sendmoney_api.py
```

The test sends 100 minor units (1.00 in the sending currency). Use dedicated
test accounts; do not use a service-role key.

## Payment cards UI test

Run the Payment Cards browser test with the configured test account:

```powershell
python -m pytest tests/test_payment_cards.py
```

The tests cover successful and rejected card additions, plus removal of a
test-created card. Cards created by these tests are removed after verification.
