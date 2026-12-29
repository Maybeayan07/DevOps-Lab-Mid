// One trusted Docker Desktop agent for the entire job. Works with Windows bat or Unix sh.
def runCommand(String line) {
    if (isUnix()) {
        sh(script: line)
    } else {
        bat(script: line)
    }
}

def statusOf(String line) {
    if (isUnix()) {
        return sh(script: line, returnStatus: true)
    }
    return bat(script: line, returnStatus: true)
}

def outputOf(String line) {
    if (isUnix()) {
        return sh(script: line, returnStdout: true).trim()
    }
    return bat(script: '@' + line, returnStdout: true).trim()
}

// Preserve the stopped test container just long enough to collect its JUnit report.
def runSuite(String mode) {
    String key = "csc418-027-${env.BUILD_NUMBER}-${env.LAB_SHA.take(10)}-${mode}"
    String xml = "csc418-junit-${env.BUILD_NUMBER}-${mode}.xml"
    String cmd
    if (mode == 'docker') {
        cmd = "docker run --name ${key} -e DATA_DIR=/tmp/portal-tests -e SEND_EMAIL=0 " +
              "${env.PORTAL_IMAGE} python -m pytest -q -p no:cacheprovider " +
              "--junitxml=/tmp/results.xml --junit-prefix=docker tests"
    } else {
        cmd = "docker compose run -T --no-deps --pull never --name ${key} test"
    }

    try {
        int result = statusOf(cmd)
        runCommand("docker cp ${key}:/tmp/results.xml ${xml}")
        def report = junit(testResults: xml, allowEmptyResults: false)
        if (result != 0 || report.failCount != 0 || report.totalCount < 3 || report.skipCount != 0) {
            error("${mode} did not pass all three tests. Exit code ${result}.")
        }
    } finally {
        int cleanup = statusOf("docker rm -f ${key}")
        if (cleanup != 0) {
            error("Could not remove test container ${key}. Inspect the preceding Docker output.")
        }
    }
}

pipeline {
    agent { label 'csc418-docker' }
    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
    }
    environment {
        PORTAL_PULL_POLICY = 'never'
        COMPOSE_PROJECT_NAME = 'csc418-027'
        // Jenkins supplies the Docker Hub credentials at publish time.
        HUB_REPO = 'ayanaleem07/csc418-portal'
    }
    stages {
        stage('Checkout') {
            steps {
                script {
                    def revision = checkout(scm)
                    env.LAB_SHA = revision.GIT_COMMIT
                    if (!(env.LAB_SHA ==~ '[a-f0-9]{40}')) {
                        error('Checkout did not return a Git commit SHA.')
                    }
                    env.PORTAL_IMAGE = "csc418-027-portal:${env.LAB_SHA}"
                    echo "Candidate image ${env.PORTAL_IMAGE}"
                }
            }
        }
        stage('Docker tools') {
            steps {
                script {
                    runCommand('docker version')
                    runCommand('docker compose version')
                    runCommand('docker compose config --quiet')
                }
            }
        }
        stage('Build') {
            steps {
                script { runCommand("docker build -t ${env.PORTAL_IMAGE} .") }
            }
        }
        stage('Test with Docker') {
            steps {
                // Record failure but still collect the second suite for the demonstration.
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE', catchInterruptions: false) {
                    script { runSuite('docker') }
                }
            }
        }
        stage('Test with Compose') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE', catchInterruptions: false) {
                    script { runSuite('compose') }
                }
            }
        }
        stage('Deploy') {
            when { expression { currentBuild.currentResult == 'SUCCESS' } }
            steps {
                script {
                    runCommand('docker compose up -d --no-build --pull never portal')
                }
            }
        }
        stage('Verify health and HTTP') {
            when { expression { currentBuild.currentResult == 'SUCCESS' } }
            steps {
                timeout(time: 90, unit: 'SECONDS') {
                    script {
                        String id = outputOf('docker compose ps -q portal')
                        if (!(id ==~ '[a-f0-9]{12,64}')) {
                            error('Expected one running Compose portal.')
                        }
                        String live = outputOf('docker inspect --format "{{.Config.Image}}" ' + id)
                        if (live != env.PORTAL_IMAGE) {
                            error("Expected ${env.PORTAL_IMAGE}, found ${live}")
                        }
                        waitUntil(initialRecurrencePeriod: 2000, quiet: true) {
                            String health = outputOf('docker inspect --format "{{.State.Health.Status}}" ' + id)
                            echo "Portal health = ${health}"
                            if (health == 'unhealthy') {
                                error('The portal health check failed.')
                            }
                            return health == 'healthy'
                        }
                        runCommand('docker compose ps')
                        runCommand('docker compose exec -T portal python healthcheck.py --home')
                    }
                }
            }
        }
    }
    post {
        success {
            script {
                if (env.HUB_REPO != 'disabled') {
                    if (!(env.HUB_REPO ==~ '[a-z0-9][a-z0-9_-]*/[a-z0-9][a-z0-9._-]*')) {
                        error('Use a Docker Hub namespace/repository, without a tag or URL.')
                    }
                    String target = "${env.HUB_REPO}:${env.LAB_SHA}"
                    runCommand("docker tag ${env.PORTAL_IMAGE} ${target}")
                    // Jenkins isolates registry credentials in a temporary Docker config.
                    // Resolve the agent's engine before switching to that config.
                    String engine = outputOf('docker context inspect --format "{{.Endpoints.docker.Host}}"')
                    withEnv(["DOCKER_HOST=${engine}", 'DOCKER_CONTEXT=']) {
                        withDockerRegistry(credentialsId: 'dockerhub-ci', url: 'https://index.docker.io/v1/') {
                            runCommand("docker push ${target}")
                        }
                    }
                    echo "Image ${target} at https://hub.docker.com/r/${env.HUB_REPO}/tags"
                } else {
                    echo 'Docker Hub publishing is disabled.'
                }
            }
        }
    }
}
