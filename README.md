# DevOps Lab Mid Assignment

## Assignment Submission Portal with Jenkins CI/CD Pipeline

**Course:** DevOps for Cloud Computing (CSC418)  
**University:** COMSATS University Islamabad – Attock Campus  
**Registration Number:** FA23-BAI-027  
**Repository:** [Maybeayan07/DevOps-Lab-Mid](https://github.com/Maybeayan07/DevOps-Lab-Mid)

---

## 1. Project Overview

This project implements a Flask-based Assignment Submission Portal with automated testing and a Jenkins CI pipeline.

The application allows students to submit assignment details, validates the required information, and displays valid submissions.

For Assignment 3, the project uses a separate Jenkins Controller and Linux Agent running in Docker containers. The Jenkins pipeline automatically checks the GitHub repository, installs dependencies, executes Pytest test cases, generates a JSON test report, archives build artifacts, and sends the report to a local Flask receiver running on the Windows host.

The pipeline also handles failed test executions: reports are generated, archived, and delivered before the build is marked as failed.

## 2. Application Features

- Assignment submission form.
- Student name, registration number, assignment title, and submission URL fields.
- Required-field validation.
- HTTP/HTTPS URL validation.
- Display of successfully submitted assignments.
- Automated testing using Pytest.
- JSON test report generation.
- Local HTTP report receiver.
- Jenkins-based continuous integration.
- Separate Jenkins Controller and Agent.
- Automatic GitHub change detection through SCM polling.
- Build artifact archiving.
- Reporting for both successful and failed test executions.

## 3. Technologies Used

- Python 3.13
- Flask
- Pytest
- Jenkins
- Docker
- Git and GitHub
- Linux Jenkins Agent
- Groovy (Jenkinsfile)
- JSON
- PowerShell

## 4. Project Structure

```text
DevOps-Lab-Mid/
│
├── app.py
├── report_receiver.py
├── generate_report.py
├── run_tests.py
├── requirements.txt
├── Jenkinsfile
├── Dockerfile.agent
├── README.md
├── .gitignore
│
├── templates/
│   └── index.html
│
├── tests/
│   └── test_app.py
│
└── Assignment-3-Evidence/
```

## 5. Installation and Application Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/Maybeayan07/DevOps-Lab-Mid.git
cd DevOps-Lab-Mid
```

### Step 2: Create a Virtual Environment

```powershell
python -m venv venv
```

Activate it:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Run the Application

```powershell
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

## 6. Automated Tests

Run the test suite locally:

```powershell
python -m pytest tests/ -v
```

### Test Cases

1. **Valid Submission:** Verifies that a valid assignment submission is accepted and displayed.
2. **Missing Registration Number:** Verifies that a submission without a registration number is rejected.
3. **Invalid Submission URL:** Verifies that an invalid URL is rejected and not saved.

## 7. Jenkins Architecture

The Assignment 3 CI environment uses two separate Docker containers.

### Jenkins Controller

- Container: `fa23-bai-027-jenkins-controller`
- Manages jobs, build queues, configuration, and build history.
- Built-in executors configured to `0`.
- Uses a separate persistent Docker volume.

### Jenkins Agent

- Container: `fa23-bai-027-jenkins-agent`
- Node and label: `fa23-bai-027-linux`
- Configured with one executor.
- Executes pipeline stages and automated tests.
- Uses a separate persistent workspace volume.

### Docker Resources

| Resource | Configuration |
|---|---|
| Docker Network | `fa23-bai-027-jenkins-network` |
| Controller Volume | `fa23-bai-027-jenkins-home` |
| Agent Volume | `fa23-bai-027-agent-workspace` |
| Controller CPU Limit | 1 CPU |
| Controller Memory Limit | 1200 MB |
| Agent CPU Limit | 1 CPU |
| Agent Memory Limit | 768 MB |

The Controller manages pipeline execution while the connected Agent performs the actual build tasks.

## 8. Jenkins Pipeline

The root `Jenkinsfile` defines exactly seven stages:

1. **Checkout** – Retrieves the latest source code from GitHub.
2. **Environment Check** – Displays build, agent, workspace, and environment information.
3. **Install Dependencies** – Creates a Python virtual environment and installs project dependencies.
4. **Test** – Executes the Pytest test suite and generates JUnit XML results.
5. **Generate Report** – Generates a JSON report using actual test results.
6. **Archive Artifacts** – Archives `test-report.json` and `pytest-results.xml`.
7. **Send Report** – Sends the JSON report to the local Flask receiver.

The pipeline runs on the agent labelled:

```text
fa23-bai-027-linux
```

### Automatic Trigger

The Jenkins job uses SCM polling:

```groovy
pollSCM('H/2 * * * *')
```

Jenkins checks the GitHub repository for changes approximately every two minutes.

## 9. Local Test Report Receiver

The Flask report receiver runs on the Windows host, outside the Docker containers.

Start it in a separate PowerShell terminal:

```powershell
python report_receiver.py
```

The receiver listens on:

```text
http://0.0.0.0:5001
```

Health check:

```text
http://127.0.0.1:5001/health
```

The Jenkins Agent sends reports to:

```text
http://host.docker.internal:5001/report
```

The receiver accepts POST requests and saves the received JSON report as:

```text
test-report.json
```

The report file is excluded from Git through `.gitignore`.

## 10. Test Report Contents

Each generated JSON report contains:

- Repository name
- Branch name
- Commit SHA
- Jenkins build run ID
- Timestamp
- Individual test names and results
- Failure messages
- Total tests
- Passed tests
- Failed tests
- Skipped tests
- Overall test status

Example report summary:

```json
{
  "total": 3,
  "passed": 3,
  "failed": 0,
  "skipped": 0,
  "status": "passed"
}
```

The pipeline generates, archives, and sends the report even when tests fail. After report delivery, a failed test execution causes the Jenkins build to be marked as failed.

## 11. Pipeline Execution and Verification

The Jenkins pipeline was verified through successful and failed executions.

### Successful Execution

The final corrected execution completed with:

- Total tests: 3
- Passed: 3
- Failed: 0
- Skipped: 0
- Overall status: Passed

### Intentional Failure

A temporary defect was introduced in the registration-number validation logic.

The pipeline detected the failing test, generated the failure report, archived the artifacts, and delivered the report to the local receiver. The Jenkins build was correctly marked as failed.

### Bug Fix and Final Successful Execution

The registration-number validation was restored and the corrected code was pushed to GitHub.

The final successful Jenkins execution confirmed that all three tests passed.

## 12. Agent Availability and Queue Verification

The Controller and Agent were tested separately to demonstrate distributed execution.

- The Agent container was stopped while the Controller remained running.
- A pipeline build was triggered while the Agent was offline.
- Jenkins displayed the build waiting for the required Agent.
- The Agent container was restarted.
- The queued build was assigned to the Agent and executed successfully.

This verified that the Controller manages the queue and the Agent executes the pipeline.

## 13. Resource Monitoring

Docker resource usage was inspected using:

```powershell
docker stats
```

This verified CPU and memory consumption for the separate Jenkins Controller and Agent containers.

## 14. Build Artifacts

The Jenkins pipeline archives the following files:

| Artifact | Description |
|---|---|
| `pytest-results.xml` | JUnit XML test execution results |
| `test-report.json` | Generated JSON report with actual test results |

These artifacts are available in the Jenkins build record.

## 15. Evidence

Screenshots and verification results for Assignment 3 are documented in:

```text
Assignment-3-Evidence.pdf
```

The evidence includes Docker containers, Controller and Agent configuration, pipeline stages, successful and failed builds, archived artifacts, report delivery, Agent queue behavior, and Docker resource monitoring.

## 16. Repository

GitHub Repository:

https://github.com/Maybeayan07/DevOps-Lab-Mid
