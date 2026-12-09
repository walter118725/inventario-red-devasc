#!/usr/bin/env bash
# Configura Jenkins sin la interfaz web, con su API REST (/scriptText):
#   1. Crea la credencial "inventario-env" (Secret file) con el .env del proyecto
#   2. Crea el job "inventario-red-pipeline" (Pipeline script from SCM -> GitHub/main)
# El .env se copia al contenedor solo un momento: el script Groovy lo borra al cargarlo.
set -euo pipefail
cd "$(dirname "$0")/.."
docker cp .env jenkins_server:/tmp/env-proyecto
docker cp jenkins/job_inventario.xml jenkins_server:/tmp/job.xml
docker cp jenkins/configurar.groovy jenkins_server:/tmp/configurar.groovy
docker exec jenkins_server sh -c '
  CLAVE=$(cat /var/jenkins_home/secrets/initialAdminPassword)
  URL=http://localhost:8080
  CRUMB=$(curl -s -c /tmp/cj -u "admin:$CLAVE" "$URL/crumbIssuer/api/xml?xpath=concat(//crumbRequestField,\":\",//crumb)")
  curl -s -b /tmp/cj -u "admin:$CLAVE" -H "$CRUMB" --data-urlencode "script@/tmp/configurar.groovy" "$URL/scriptText"
  rm -f /tmp/cj /tmp/configurar.groovy /tmp/job.xml /tmp/env-proyecto'
