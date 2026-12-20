// Declarative pipeline. Every tool runs in a container, so the Jenkins host only needs Docker + Trivy.
// Any failing stage (tests, quality gate, CRITICAL CVE) stops the pipeline: later stages never run.
pipeline {
  agent any
  options { timestamps(); timeout(time: 45, unit: 'MINUTES'); disableConcurrentBuilds() }
  triggers { githubPush(); pollSCM('H/5 * * * *') }   // webhook + polling fallback
  environment {
    DOCKERHUB_USER = 'jk0005'
    IMAGE_TAG      = "${env.BUILD_NUMBER}-${env.GIT_COMMIT?.take(7) ?: 'local'}"
    APP_HOST       = credentials('app-server-host')       // secret text: app-server private IP
  }
  stages {
    stage('Checkout') { steps { checkout scm } }

    stage('Backend unit tests') {
      steps {
        sh 'docker run --rm -v "$PWD/backend:/app" -w /app node:22-alpine sh -c "npm ci --no-audit --no-fund && npm test"'
      }
      post { always { junit allowEmptyResults: true, testResults: 'backend/junit.xml' } }
    }

    stage('SonarQube analysis + quality gate') {
      steps {
        withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
          // qualitygate.wait=true makes the scanner exit non-zero if the gate fails
          sh '''docker run --rm --network host -e SONAR_TOKEN -e SONAR_HOST_URL=http://localhost:9000 \
                -v "$PWD:/usr/src" sonarsource/sonar-scanner-cli:11.2 -Dsonar.qualitygate.wait=true'''
        }
      }
    }

    stage('Build images') {
      steps {
        sh '''docker build -t $DOCKERHUB_USER/carvault-backend:$IMAGE_TAG backend
              docker build -t $DOCKERHUB_USER/carvault-frontend:$IMAGE_TAG frontend'''
      }
    }

    stage('Trivy scan') {
      steps {
        sh '''for i in backend frontend; do
                trivy image --scanners vuln --severity HIGH,CRITICAL --exit-code 0 $DOCKERHUB_USER/carvault-$i:$IMAGE_TAG
                trivy image --scanners vuln --severity CRITICAL --exit-code 1 --no-progress $DOCKERHUB_USER/carvault-$i:$IMAGE_TAG
              done'''
      }
    }

    stage('UI tests (Playwright)') {
      steps {
        withCredentials([string(credentialsId: 'ci-test-password', variable: 'APP_PASSWORD')]) {
          sh '''export DB_PASSWORD=ci DB_ROOT_PASSWORD=ci JWT_SECRET=ci-secret DEMO_PASSWORD=$APP_PASSWORD APP_PORT=8081
                docker compose -p ci up -d --no-build
                for i in $(seq 40); do curl -sf localhost:8081/health && break; sleep 3; done
                docker run --rm --network host -e BASE_URL=http://localhost:8081 -e APP_PASSWORD \
                  -v "$PWD/tests/playwright:/work" -w /work mcr.microsoft.com/playwright:v1.49.1-noble \
                  sh -c "npm install --no-audit --no-fund && npx playwright test"'''
        }
      }
      post {
        always {
          sh 'docker compose -p ci down -v || true'
          junit allowEmptyResults: true, testResults: 'tests/playwright/results/junit.xml'
          publishHTML(target: [reportDir: 'tests/playwright/playwright-report', reportFiles: 'index.html', reportName: 'Playwright Report', keepAll: true, allowMissing: true, alwaysLinkToLastBuild: true])
        }
      }
    }

    stage('Push to Docker Hub') {
      when { expression { env.GIT_BRANCH in ['origin/main', 'main'] } }
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub', usernameVariable: 'U', passwordVariable: 'P')]) {
          sh '''echo "$P" | docker login -u "$U" --password-stdin
                for i in backend frontend; do
                  docker tag $DOCKERHUB_USER/carvault-$i:$IMAGE_TAG $DOCKERHUB_USER/carvault-$i:latest
                  docker push $DOCKERHUB_USER/carvault-$i:$IMAGE_TAG
                  docker push $DOCKERHUB_USER/carvault-$i:latest
                done
                docker logout'''
        }
      }
    }

    stage('Deploy to app-server') {
      when { expression { env.GIT_BRANCH in ['origin/main', 'main'] } }
      steps {
        sshagent(credentials: ['app-server-ssh']) {
          sh '''ssh -o StrictHostKeyChecking=no ubuntu@$APP_HOST "cd /opt/carvault && sed -i 's/^IMAGE_TAG=.*/IMAGE_TAG=$IMAGE_TAG/' .env && docker compose pull && docker compose up -d --no-build && docker image prune -f"
                curl -sf http://$APP_HOST/health'''
        }
      }
    }
  }
  post {
    success { echo "Pipeline OK - image tag ${IMAGE_TAG}" }
    failure { echo 'Pipeline FAILED - see the stage that turned red' }
  }
}
