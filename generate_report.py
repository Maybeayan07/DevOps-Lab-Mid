import json
import os
import subprocess
import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).parent
XML_FILE = BASE_DIR / "pytest-results.xml"
REPORT_FILE = BASE_DIR / "test-report.json"


def git_value(*args):
    result = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def main():
    tests = []
    report_errors = []

    if not XML_FILE.exists():
        report_errors.append("JUnit XML file was not generated.")
    else:
        try:
            root = ET.parse(XML_FILE).getroot()

            for case in root.findall(".//testcase"):
                failure = case.find("failure")
                error = case.find("error")
                skipped = case.find("skipped")

                if failure is not None:
                    result = "failed"
                    message = failure.get("message") or failure.text or "Test failed"
                elif error is not None:
                    result = "failed"
                    message = error.get("message") or error.text or "Test error"
                elif skipped is not None:
                    result = "skipped"
                    message = skipped.get("message") or "Test skipped"
                else:
                    result = "passed"
                    message = ""

                tests.append({
                    "name": f"{case.get('classname', '')}::{case.get('name', '')}",
                    "result": result,
                    "failure_message": message
                })

        except (ET.ParseError, OSError) as exc:
            report_errors.append(f"Could not read JUnit XML: {exc}")

    total = len(tests)
    passed = sum(t["result"] == "passed" for t in tests)
    failed = sum(t["result"] == "failed" for t in tests)
    skipped = sum(t["result"] == "skipped" for t in tests)

    test_exit_code = os.getenv("TEST_EXIT_CODE", "0")

    status = (
        "failed"
        if failed > 0 or test_exit_code != "0" or total == 0 or report_errors
        else "passed"
    )

    repository = os.getenv("GIT_URL") or git_value("remote", "get-url", "origin")
    repository = repository.removesuffix(".git")

    report = {
        "repository": repository,
        "branch": os.getenv("GIT_BRANCH") or git_value("branch", "--show-current"),
        "commit_sha": os.getenv("GIT_COMMIT") or git_value("rev-parse", "HEAD"),
        "run_id": os.getenv("BUILD_TAG") or "local-run",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tests": tests,
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "report_errors": report_errors,
        "status": status
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()