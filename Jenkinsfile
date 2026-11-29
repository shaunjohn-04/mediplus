pipeline {
    agent any

    environment {
        AWS_REGION = 'ap-south-1'
        AWS_ACCOUNT_ID = '104360117424'
        ECR_REPO = 'mediplus'
        IMAGE = "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO}"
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
                    .ci-venv/bin/bandit -r admin_app user_app mediplus \
                    -f json -o bandit-report.json || true
                '''
            }
        }

        stage('Dependency Scan') {
            steps {
                sh '''
                    .ci-venv/bin/pip install pip-audit
                    .ci-venv/bin/pip-audit -r requirements.txt \
                    -f json -o dependency-report.json || true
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
                sh 'docker build -t mediplus:latest .'
            }
        }

        stage('DAST - OWASP ZAP') {
            steps {
                sh '''
                    docker rm -f mediplus-test || true
                    docker run -d --name mediplus-test \
                    -p 8002:8000 mediplus:latest

                    sleep 20

                    docker run --rm --network host \
                    -v "$WORKSPACE:/zap/wrk/:rw" \
                    ghcr.io/zaproxy/zaproxy:stable \
                    zap-baseline.py \
                    -t http://127.0.0.1:8002/home \
                    -r mediplus-zap-report.html

                    docker rm -f mediplus-test || true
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
                        aws ecr describe-repositories \
                        --repository-names $ECR_REPO \
                        --region $AWS_REGION || \
                        aws ecr create-repository \
                        --repository-name $ECR_REPO \
                        --region $AWS_REGION

                        aws ecr get-login-password --region $AWS_REGION |
                        docker login --username AWS --password-stdin \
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
                    sed -i "s|image: .*|image: $IMAGE:$BUILD_NUMBER|" k8s/deployment.yaml
                    cat k8s/deployment.yaml
                '''
            }
        }

        stage('Push Manifest to GitHub') {
            steps {
                withCredentials([string(credentialsId: 'github-token', variable: 'GITHUB_TOKEN')]) {
                    sh '''
                        git config user.email "jenkins@example.com"
                        git config user.name "Jenkins"

                        git add k8s/deployment.yaml
                        git commit -m "Deploy Mediplus build $BUILD_NUMBER" || true

                        git push https://$GITHUB_TOKEN@github.com/shaunjohn-04/mediplus.git HEAD:main
                    '''
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: '*-report.*', allowEmptyArchive: true
            sh 'docker rm -f mediplus-test || true'
        }
    }
}
