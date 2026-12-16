pipeline {
    agent {
        label 'fa23-bai-027-linux'
    }

    triggers {
        pollSCM('H/2 * * * *')
    }

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    environment {
        TEST_EXIT_CODE = '0'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Environment Check') {
            steps {
                echo "Job Name: ${env.JOB_NAME}"
                echo "Build Number: ${env.BUILD_NUMBER}"
                echo "Agent Name: ${env.NODE_NAME}"
                echo "Workspace: ${env.WORKSPACE}"
                sh 'python3 --version'
                sh 'git --version'
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv .venv-ci
                    .venv-ci/bin/python -m pip install --upgrade pip
                    .venv-ci/bin/python -m pip install -r requirements.txt
                '''
            }
        }

        stage('Test') {
    steps {
        script {
            sh '''
                set +e
                .venv-ci/bin/python -m pytest tests/ -v --junitxml=pytest-results.xml
                echo $? > .pytest-exit-code
                exit 0
            '''

            env.TEST_EXIT_CODE = readFile('.pytest-exit-code').trim()
            echo "Pytest exit code: ${env.TEST_EXIT_CODE}"
        }
    }
}

        stage('Generate Report') {
            steps {
                sh '.venv-ci/bin/python generate_report.py'
            }
        }

        stage('Archive Artifacts') {
            steps {
                archiveArtifacts(
                    artifacts: 'test-report.json,pytest-results.xml',
                    fingerprint: true
                )
            }
        }

        stage('Send Report') {
            steps {
                sh '''
                    curl --fail --show-error --silent \
                      -X POST \
                      -H "Content-Type: application/json" \
                      --data-binary @test-report.json \
                      http://host.docker.internal:5001/report
                '''

                script {
                    if (readFile('.pytest-exit-code').trim() != '0') {
                        error('Automated tests failed. Report was generated, archived and sent.')
                    }
                }
            }
        }
    }
}
