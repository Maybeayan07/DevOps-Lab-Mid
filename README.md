# Assignment Submission Portal

**CSC418 DevOps · Lab final · FA23-BAI-027**

[Midterm repository](https://github.com/Maybeayan07/DevOps-Lab-Mid) · [Earlier Assignment 3 instructions](https://github.com/Maybeayan07/DevOps-Lab-Mid/blob/b460b763526d0d7a05bd479ae327f459b802675c/README.md)

This version keeps the Flask form and the three original test cases. SQLite replaces the in-memory list. The portal reads `DATA_DIR` and `PORT`, binds to `0.0.0.0` and stores records in `submissions.sqlite3`. Local Docker examples expose the form only on [127.0.0.1:8091](http://127.0.0.1:8091). This is a local teaching demo. Use sample records. Email is off by default. The earlier workflow and report receiver are separate from the final Jenkins job.

## 1. Prepare

Use PowerShell from the root of the updated clone, Git, Docker Desktop in Linux containers mode and its Docker Compose plugin. Windows and Jenkins must use the same Docker engine. Keep port 8091 free. Run sections 2 and 3 before the Jenkins demonstration. Once Jenkins deploys, use only the read-only commands in section 6 to view the running version.

```powershell
git status -sb
docker version
docker compose version
docker compose config --quiet
```

The default lab names are project `csc418-027`, volume `csc418-027-submissions` and container data directory `/data`. If a volume with this name exists, inspect its ownership and contents before continuing. Keep the same volume for the whole demonstration. Clear any unrelated overrides of `PORTAL_IMAGE`, `PORTAL_PULL_POLICY` and `COMPOSE_PROJECT_NAME`. The test service has no live volume mount and each pytest case uses its own `tmp_path`.

## 2. Dockerfile method

Create a new lab volume once. These labels identify it to the Compose project in section 3.

```powershell
docker volume create --label com.docker.compose.project=csc418-027 --label com.docker.compose.volume=submissions csc418-027-submissions
docker build -t csc418-027-portal:cli .
docker run -d --name csc418-027-cli -p 127.0.0.1:8091:5000 -e DATA_DIR=/data -e PORT=5000 -v csc418-027-submissions:/data csc418-027-portal:cli
docker run --rm -e DATA_DIR=/tmp/portal-tests csc418-027-portal:cli python -m pytest -q -p no:cacheprovider tests
docker inspect --format '{{.Id}} {{.Config.Image}} {{json .Mounts}}' csc418-027-cli
```

Expect three passing tests. Open the portal and save a record. For example, use `Lab Student`, `FA23-BAI-027`, `Docker proof 027` and `https://github.com/Maybeayan07/DevOps-Lab-Mid`. Capture the record and the container ID. Now remove and recreate just this lab container.

```powershell
docker stop csc418-027-cli
docker rm csc418-027-cli
docker run -d --name csc418-027-cli -p 127.0.0.1:8091:5000 -e DATA_DIR=/data -e PORT=5000 -v csc418-027-submissions:/data csc418-027-portal:cli
docker inspect --format '{{.Id}} {{.Config.Image}} {{json .Mounts}}' csc418-027-cli
```

Refresh the portal without submitting again. The ID should change while the image, mount and saved record stay the same. After capturing both views, release the port for Compose.

```powershell
docker stop csc418-027-cli
docker rm csc418-027-cli
```

## 3. Compose method

The portal service builds the Dockerfile on local startup. The profiled test service uses that same image and runs only when requested. A separate fresh Compose installation can also start here with `docker compose up -d`.

```powershell
docker compose up -d
docker compose ps
docker compose run --rm --no-deps test
docker compose ps -q portal
```

Save another record titled `Compose proof 027`. Capture it and the current ID. Then run these commands in sequence.

```powershell
docker compose down
docker volume ls
docker compose up -d
docker compose ps -q portal
docker compose ps
docker volume inspect csc418-027-submissions
```

Refresh the browser and find the same title. The container is replaceable. The named volume stores the SQLite file independently. **Avoid `docker compose down -v`.** The `-v` option also requests removal of this declared non-external volume and its saved records. Leave the healthy Compose portal running for Jenkins.

## 4. Jenkins and GitHub

1. Use a trusted Jenkins agent with Git, Docker CLI and Compose access to the same engine used above. Assign the label `csc418-docker`. Keep controller executors at zero. The earlier `Dockerfile.agent` only installs Python, Git and curl in addition to its base. Check both Docker commands on the selected node.
2. Install or check Pipeline, Git, GitHub and JUnit plugins. Create one Pipeline job using **Pipeline script from SCM**, **Git**, `https://github.com/Maybeayan07/DevOps-Lab-Mid.git`, branch `*/main` and script path `Jenkinsfile`. Use the Jenkins credentials store for any private checkout.
3. Enable **GitHub hook trigger for GITScm polling** on the job. Configure a signed GitHub push webhook via an HTTPS tunnel or relay to the controller's `/github-webhook/` endpoint. Only forward that endpoint. Keep the tunnel and agent running. A successful ping alone does not demonstrate an automatic build. Check an actual push delivery and the matching build cause and SHA.
4. Push one change at a time to `main`. Wait for each build to finish before the next push. Use the webhook for the assessed builds. A timed Poll SCM schedule is only the fallback described in Task 4.
5. The older GitHub Actions and Assignment 3 Jenkins jobs are independent. Avoid a second job deploying the same Compose project. Do not grant this agent access to untrusted pull requests.

## 5. What the Jenkinsfile checks

1. Checkout records the Git SHA. Docker tools prints `docker version` and `docker compose version`.
2. Build tags one image with the full SHA. Test with Docker runs the three tests in that image. Test with Compose runs them through the test service with `--no-deps`. Each publishes a separate JUnit report, even for failed assertions. The pipeline removes the temporary containers in `finally` blocks.
3. A failed suite marks the build failed. Both test stages can report results but Deploy and health verification require success. The currently running portal stays untouched on a test failure.
4. Deploy uses `docker compose up -d --no-build --pull never portal` with the tested SHA and existing volume. The last stage checks the running image tag, waits up to 90 seconds for healthy status and requires HTTP 200 from both `/health` and `/`. Health failure fails the build. There is no automatic rollback after a deployment has started.
5. After both test suites, deployment and HTTP health checks succeed, Jenkins publishes the tested image to [Docker Hub](https://hub.docker.com/r/ayanaleem07/csc418-portal/tags) as `ayanaleem07/csc418-portal:<full-commit-SHA>`. The Docker Pipeline plugin uses the Jenkins username and password credential `dockerhub-ci`. Store the write-enabled token only in Jenkins. To disable publishing, set `HUB_REPO` to `disabled` in the Jenkinsfile.

## 6. Live demonstration

Use the following commands after each push. These inspect the deployment without changing it.

```powershell
docker compose ps
$id = docker compose ps -q portal
docker inspect --format '{{.Id}} {{.Config.Image}} {{.State.Health.Status}} {{json .Mounts}}' $id
docker volume ls
docker volume inspect csc418-027-submissions
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8091/health).StatusCode
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8091/).StatusCode
```

- **Passing push.** Verify a green build triggered by GitHub, two JUnit results and deployment. Save `Jenkins proof 027` in the deployed portal. Capture the browser, ID, image SHA and volume.
- **Defect push.** In `app.py` temporarily remove just `or not reg_no` from the required-field check. Keep the tests intact. Commit that change separately, push and wait. The missing-registration test should fail. Capture the red build, skipped Deploy and unchanged live ID, SHA, volume and record.
- **Fixed push.** Restore the check in a separate commit and push. Confirm green tests, the corrected image SHA, healthy status and the exact original record after refreshing. Do not save it again.

## 7. Submission checklist

Submit this repository URL and README, real webhook push delivery, green / red / corrected Jenkins results, Docker and Compose before-and-after persistence checks and volume details. Include the Docker Hub URL and health evidence for attempted bonuses. Redact credentials, agent secrets, personal information and private URLs. Screenshots must come from the actual lab machine.

## References

- Instructor handout **CSC418 Lab Final**, pages 1–2, Tasks 1–6 and bonus criteria. Original [application](https://github.com/Maybeayan07/DevOps-Lab-Mid/blob/b460b763526d0d7a05bd479ae327f459b802675c/app.py) and [tests](https://github.com/Maybeayan07/DevOps-Lab-Mid/blob/b460b763526d0d7a05bd479ae327f459b802675c/tests/test_app.py).
- [SQLite](https://docs.python.org/3/library/sqlite3.html) · [Flask testing](https://flask.palletsprojects.com/en/stable/testing/) · [pytest temporary paths](https://docs.pytest.org/en/stable/how-to/tmp_path.html)
- [Docker volumes](https://docs.docker.com/engine/storage/volumes/) · [Compose up](https://docs.docker.com/reference/cli/docker/compose/up/) · [Compose run](https://docs.docker.com/reference/cli/docker/compose/run/) · [Compose down](https://docs.docker.com/reference/cli/docker/compose/down/) · [Compose profiles](https://docs.docker.com/compose/how-tos/profiles/)
- [Jenkins pipeline from SCM](https://www.jenkins.io/doc/book/pipeline/getting-started/) · [GitHub plugin](https://plugins.jenkins.io/github/) · [JUnit](https://www.jenkins.io/doc/pipeline/steps/junit/) · [Docker Pipeline](https://www.jenkins.io/doc/pipeline/steps/docker-workflow/) · [Webhook deliveries](https://docs.github.com/en/webhooks/testing-and-troubleshooting-webhooks/viewing-webhook-deliveries)
