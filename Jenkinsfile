pipeline {
    agent any

    environment {
        AWS_REGION = 'ap-south-1'
        AWS_ACCOUNT_ID = '104360117424'
        ECR_REPO = 'mediplus'
        IMAGE = '104360117424.dkr.ecr.ap-south-1.amazonaws.com/mediplus'
        GITHUB_REPO = 'https://github.com/shaunjohn-04/mediplus.git'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('SAST - Bandit') {
            steps {
                sh '''
                    python3 -m venv .ci-venv
                    .ci-venv/bin/pip install bandit

                    .ci-venv/bin/bandit \
                    -r admin_app user_app mediplus \
                    -f json \
                    -o bandit-report.json || true
                '''
            }
        }

        stage('Dependency Scan - pip-audit') {
            steps {
                sh '''
                    .ci-venv/bin/pip install pip-audit

                    .ci-venv/bin/pip-audit \
                    -r requirements.txt \
                    -f json \
                    -o dependency-report.json || true
                '''
            }
        }

        stage('SonarQube') {
            steps {
                script {
                    def scannerHome = tool 'SonarScanner'

                    withSonarQubeEnv('SonarQube') {
                        sh """
                            ${scannerHome}/bin/sonar-scanner \
                            -Dsonar.projectKey=shaunjohn-04_mediplus \
                            -Dsonar.projectName=Mediplus \
                            -Dsonar.sources=admin_app,user_app,mediplus \
                            -Dsonar.exclusions=**/__pycache__/**,**/migrations/**
                        """
                    }
                }
            }
        }

        stage('Docker Build') {
            steps {
                sh '''
                    docker build -t mediplus:latest .
                '''
            }
        }

        stage('DAST - OWASP ZAP') {
            steps {
                sh '''
                    docker rm -f mediplus-test || true

                    docker run -d \
                    --name mediplus-test \
                    -p 8002:8000 \
                    mediplus:latest

                    echo "Waiting for Mediplus application..."

                    for i in $(seq 1 30); do
                        if curl -s http://127.0.0.1:8002/home > /dev/null; then
                            echo "Application is running!"
                            break
                        fi
                        sleep 5
                    done

                    docker run --rm \
                    --user root \
                    --network host \
                    -v "$WORKSPACE:/zap/wrk/:rw" \
                    ghcr.io/zaproxy/zaproxy:stable \
                    zap-baseline.py \
                    -t http://127.0.0.1:8002/home \
                    -r mediplus-zap-report.html || true

                    chmod 644 mediplus-zap-report.html 2>/dev/null || true
                '''
            }
        }

        stage('Push Image to ECR') {
            steps {
                withCredentials([[
                    $class: 'AmazonWebServicesCredentialsBinding',
                    credentialsId: 'aws-credentials'
                ]]) {
                    sh '''
                        aws ecr get-login-password --region $AWS_REGION | \
                        docker login \
                        --username AWS \
                        --password-stdin \
                        $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

                        docker tag mediplus:latest $IMAGE:$BUILD_NUMBER

                        docker push $IMAGE:$BUILD_NUMBER
                    '''
                }
            }
        }

        stage('Update Kubernetes Manifest') {
            steps {
                sh '''
                    sed -i "s|image: .*|image: $IMAGE:$BUILD_NUMBER|" \
                    k8s/deployment.yaml

                    echo "Updated Kubernetes image:"
                    grep "image:" k8s/deployment.yaml
                '''
            }
        }

        stage('Push Manifest to GitHub') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'github-token',
                        variable: 'GITHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        git config user.name "Jenkins"
                        git config user.email "jenkins@example.com"

                        git add k8s/deployment.yaml

                        if ! git diff --cached --quiet; then
                            git commit -m "Update Mediplus image to build $BUILD_NUMBER"
                            git push https://$GITHUB_TOKEN@github.com/shaunjohn-04/mediplus.git HEAD:main
                        else
                            echo "No manifest changes to push."
                        fi
                    '''
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: '*-report.*', allowEmptyArchive: true

            sh '''
                docker rm -f mediplus-test || true
            '''
        }

        success {
            echo 'Mediplus DevSecOps Pipeline Completed Successfully!'
        }

        failure {
            echo 'Mediplus DevSecOps Pipeline Failed. Check the console output.'
        }
    }
}
