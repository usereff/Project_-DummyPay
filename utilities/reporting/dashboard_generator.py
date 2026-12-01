
import json
import os
from pathlib import Path


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = PROJECT_ROOT / "reports"
REPORTING_DIR = Path(__file__).resolve().parent

DATA_FILE = Path(os.environ.get(
    "DUMMYPAY_TEST_REPORT_PATH",
    REPORTS_DIR / "test_results.json",
))
TEMPLATE_FILE = REPORTING_DIR / "dashboard_template.html"
CSS_FILE = REPORTING_DIR / "dashboard.css"
OUTPUT_FILE = Path(os.environ.get(
    "DUMMYPAY_DASHBOARD_PATH",
    REPORTS_DIR / "dashboard.html",
))


def load_report_data(data_file=None):
    """Load test execution results from the JSON file."""

    report_file = Path(data_file) if data_file else DATA_FILE
    if not report_file.exists():
        raise FileNotFoundError(
            f"Test results file was not found: {report_file}"
        )

    with report_file.open("r", encoding="utf-8") as file:
        return json.load(file)


def generate_dashboard(data_file=None, output_file=None):
    """Generate a standalone HTML dashboard."""

    report_data = load_report_data(data_file)

    template = TEMPLATE_FILE.read_text(encoding="utf-8")
    css = CSS_FILE.read_text(encoding="utf-8")

    # Prevent HTML/script injection from JSON values.
    report_json = json.dumps(
        report_data,
        ensure_ascii=False,
        indent=2,
    )

    report_json = (
        report_json
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )

    html = template.replace("__DASHBOARD_CSS__", css)
    html = html.replace("__REPORT_DATA__", report_json)

    dashboard_file = Path(output_file) if output_file else OUTPUT_FILE
    dashboard_file.parent.mkdir(parents=True, exist_ok=True)

    dashboard_file.write_text(html, encoding="utf-8")

    print(f"\nDashboard generated successfully: {dashboard_file}")

    return dashboard_file


if __name__ == "__main__":
    generate_dashboard()
