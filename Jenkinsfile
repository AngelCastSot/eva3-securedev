pipeline {
  agent any

  parameters {
    choice(name: 'APP_DIR', choices: ['app', 'vulnerable'],
           description: 'app = código corregido | vulnerable = código original con SQL Injection')
    choice(name: 'ZAP_MODE', choices: ['baseline', 'full'],
           description: 'baseline = escaneo pasivo (rápido) | full = activo (detecta SQLi, ~5-10 min)')
  }

  environment {
    // En la 1ª ejecución Jenkins aún no registra los parámetros: se usa un valor por defecto
    APP_DIR   = "${params.APP_DIR ?: 'app'}"
    ZAP_MODE  = "${params.ZAP_MODE ?: 'baseline'}"
    IMAGE     = "securedev-app:${env.BUILD_NUMBER}"
    CONTAINER = 'securedev-app'
    NETWORK   = 'evanet'
  }

  options {
    timestamps()
    timeout(time: 40, unit: 'MINUTES')
    buildDiscarder(logRotator(numToKeepStr: '15'))
  }

  stages {

    stage('Checkout') {
      steps {
        checkout scm
        sh 'mkdir -p reports && git log -1 --pretty="Commit: %h | Autor: %an | Mensaje: %s"'
      }
    }

    // ===================== CONSTRUCCIÓN =====================
    stage('Build') {
      steps {
        sh '''
          set -e
          echo "== Diagnóstico =="
          echo "APP_DIR=$APP_DIR | workspace=$(pwd)"
          ls -la
          for cmd in python3 docker git; do
            command -v $cmd >/dev/null || { echo "ERROR: falta '$cmd' en el contenedor de Jenkins (reconstruir: docker compose up -d --build jenkins)"; exit 1; }
          done
          python3 -m venv --help >/dev/null 2>&1 || { echo "ERROR: falta python3-venv"; exit 1; }
          docker version --format '{{.Server.Version}}' || { echo "ERROR: Jenkins no accede al socket de Docker"; exit 1; }
          [ -f "$APP_DIR/requirements-dev.txt" ] || { echo "ERROR: no existe $APP_DIR/requirements-dev.txt"; exit 1; }
        '''
        dir("${env.APP_DIR}") {
          sh '''
            set -e
            python3 --version
            rm -rf .venv
            python3 -m venv .venv
            .venv/bin/pip install --upgrade pip
            .venv/bin/pip install -r requirements-dev.txt
          '''
        }
        sh 'docker build -t $IMAGE ./$APP_DIR'
      }
    }

    // ===================== PRUEBAS =====================
    stage('Test') {
      steps {
        catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
          dir("${env.APP_DIR}") {
            sh '.venv/bin/python -m pytest -v --junitxml=../reports/junit.xml'
          }
        }
      }
      post { always { junit allowEmptyResults: true, testResults: 'reports/junit.xml' } }
    }

    // ===================== SEGURIDAD: SCA (dependencias) =====================
    stage('Security - SCA (pip-audit)') {
      steps {
        dir("${env.APP_DIR}") {
          sh '.venv/bin/pip-audit -r requirements.txt -f json -o ../reports/pip-audit.json || true'
          catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
            sh '.venv/bin/pip-audit -r requirements.txt'
          }
        }
      }
    }

    // ===================== SEGURIDAD: SAST (código) =====================
    stage('Security - SAST (Bandit)') {
      steps {
        dir("${env.APP_DIR}") {
          sh '.venv/bin/bandit -r . -x ./.venv,./tests -ll -f json -o ../reports/bandit.json || true'
          catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
            sh '.venv/bin/bandit -r . -x ./.venv,./tests -ll'
          }
        }
      }
    }

    // ===================== DESPLIEGUE =====================
    stage('Deploy') {
      steps {
        sh '''
          docker rm -f $CONTAINER >/dev/null 2>&1 || true
          docker run -d --name $CONTAINER --network $NETWORK -p 5000:5000 \
            -e SECRET_KEY=valor-inyectado-desde-entorno $IMAGE
          for i in $(seq 1 20); do
            curl -sf http://$CONTAINER:5000/health >/dev/null && echo "Aplicación disponible" && exit 0
            sleep 2
          done
          echo "La aplicación no levantó" && docker logs $CONTAINER && exit 1
        '''
      }
    }

    // ===================== SEGURIDAD: DAST (OWASP ZAP) =====================
    stage('Security - DAST (OWASP ZAP)') {
      steps {
        catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
          sh '''
            docker rm -f zap >/dev/null 2>&1 || true
            if [ "$ZAP_MODE" = "full" ]; then
              SCRIPT="zap-full-scan.py -m 5"
            else
              SCRIPT="zap-baseline.py"
            fi
            docker run --name zap --network $NETWORK ghcr.io/zaproxy/zaproxy:stable \
              bash -c "mkdir -p /zap/wrk && $SCRIPT -t http://$CONTAINER:5000 -r zap-report.html -J zap-report.json -I"
            docker cp zap:/zap/wrk/zap-report.html reports/zap-report.html
            docker cp zap:/zap/wrk/zap-report.json reports/zap-report.json
            docker rm -f zap >/dev/null 2>&1
            python3 scripts/zap_resumen.py reports/zap-report.json
          '''
        }
      }
    }

    // ===================== TRAZABILIDAD =====================
    stage('Trazabilidad') {
      steps {
        sh '''
          {
            echo "Build N°: $BUILD_NUMBER"
            echo "Fecha: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
            echo "Código evaluado: $APP_DIR"
            echo "Commit: $(git rev-parse --short HEAD)"
            echo "Imagen: $IMAGE"
            echo "ZAP: $ZAP_MODE"
            echo "Build: ${BUILD_URL}"
          } > reports/trazabilidad.txt
          cat reports/trazabilidad.txt
        '''
      }
    }
  }

  post {
    always { archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true }
    success { echo 'Pipeline OK: sin hallazgos que bloqueen.' }
    unstable { echo 'Pipeline INESTABLE: hay hallazgos de seguridad o pruebas fallidas (ver reportes).' }
  }
}
