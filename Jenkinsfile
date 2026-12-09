// =====================================================================
// Pipeline CI/CD del proyecto de automatización de red
//   1. Checkout          -> descarga el código desde GitHub
//   2. Pruebas y análisis-> flake8 + bandit + unittest (etapa "pruebas" del Dockerfile)
//   3. Construir imagen  -> imagen final multistage con usuario sin privilegios
//   4. Escanear imagen   -> Trivy busca vulnerabilidades HIGH/CRITICAL
//   5. Desplegar         -> ejecuta el contenedor con las credenciales guardadas en Jenkins
// Las credenciales viven en Jenkins (Credentials -> Secret file "inventario-env"),
// nunca en el repositorio ni dentro de la imagen.
// =====================================================================
pipeline {
    agent any

    environment {
        IMAGEN  = 'inventario-red'
        VERSION = "${env.BUILD_NUMBER}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git log -1 --oneline'
            }
        }

        stage('Pruebas y análisis estático') {
            steps {
                // Si flake8, bandit o una prueba falla, el pipeline se detiene aquí
                sh 'docker build --target pruebas -t $IMAGEN:pruebas .'
            }
        }

        stage('Construir imagen') {
            steps {
                sh 'docker build --target final -t $IMAGEN:$VERSION -t $IMAGEN:latest .'
                sh 'docker images $IMAGEN'
            }
        }

        stage('Escanear imagen') {
            steps {
                // Reporta vulnerabilidades altas y críticas de la imagen construida
                sh '''
                  docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
                    aquasec/trivy:0.50.1 image --no-progress --severity HIGH,CRITICAL \
                    --exit-code 0 $IMAGEN:$VERSION || echo "Aviso: no se pudo ejecutar el escaneo"
                '''
            }
        }

        stage('Desplegar') {
            steps {
                withCredentials([file(credentialsId: 'inventario-env', variable: 'ENV_FILE')]) {
                    sh 'docker run --rm --network host --env-file "$ENV_FILE" $IMAGEN:$VERSION --fuente auto --webex'
                }
            }
        }
    }

    post {
        success {
            echo "Pipeline #${env.BUILD_NUMBER} completado: imagen $IMAGEN:$VERSION desplegada"
        }
        failure {
            echo "Pipeline #${env.BUILD_NUMBER} falló: revisa la etapa marcada en rojo"
        }
        always {
            sh 'docker image prune -f || true'
        }
    }
}
