#!/usr/bin/env bash
# Aplica infra/ sin backend remoto: importa el proyecto si ya existe y luego `apply`.
# Requiere VERCEL_API_TOKEN. Uso: bash infra/reconcile.sh [nombre-proyecto]
set -euo pipefail
NAME="${1:-deploy-pipeline}"
cd "$(dirname "$0")"

terraform init -input=false -no-color
code=$(curl -sS -o /tmp/vercel-project.json -w '%{http_code}' \
  -H "Authorization: Bearer ${VERCEL_API_TOKEN}" \
  "https://api.vercel.com/v9/projects/${NAME}")
if [ "$code" = "200" ]; then
  id=$(jq -r .id /tmp/vercel-project.json)
  echo "El proyecto ${NAME} ya existe (${id}): se importa al estado"
  terraform import -input=false -no-color -var="project_name=${NAME}" vercel_project.app "$id" >/dev/null
elif [ "$code" = "404" ]; then
  echo "El proyecto ${NAME} no existe: Terraform lo crea"
else
  echo "::error::La API de Vercel respondió ${code}"; cat /tmp/vercel-project.json; exit 1
fi
terraform apply -input=false -auto-approve -no-color -var="project_name=${NAME}"
