pipeline {
  agent any
  options { skipDefaultCheckout(true) }
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Test and package') {
      steps {
        script {
          if (isUnix()) {
            sh '''
              set -eu
              python3 -m venv .venv
              . .venv/bin/activate
              python -m pip install pytest -r requirements-all.txt -r requirements-smart.txt
              python -m playwright install chromium
              export USERTEST_CHROMIUM="$(python scripts/browser_path.py)"
              python -m pytest -q tests --junitxml=test-results.xml
              python main.py --engine playwright --config examples/draft/flow.json --output-dir smoke
              python scripts/package_studio.py
            '''
          } else {
            bat '''
              python -m venv .venv || exit /b 1
              call .venv\\Scripts\\activate.bat || exit /b 1
              python -m pip install pytest -r requirements-all.txt -r requirements-smart.txt || exit /b 1
              python -m playwright install chromium || exit /b 1
              for /f "delims=" %%i in ('python scripts/browser_path.py') do set "USERTEST_CHROMIUM=%%i"
              python -m pytest -q tests --junitxml=test-results.xml || exit /b 1
              python main.py --engine playwright --config examples/draft/flow.json --output-dir smoke || exit /b 1
              python scripts/package_studio.py || exit /b 1
            '''
          }
        }
      }
    }
  }
  post {
    always {
      junit testResults: 'test-results.xml,smoke/junit.xml', allowEmptyResults: true
      archiveArtifacts artifacts: 'smoke/report.html,smoke/run.json', allowEmptyArchive: true
    }
    success { archiveArtifacts artifacts: 'UserTest-Studio-0.15.1.zip', fingerprint: true }
  }
}
