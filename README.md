# deploy-pipeline

Pipeline de despliegue con **Docker**, infraestructura como código con **Terraform** y CI/CD con **GitHub Actions** hacia **Vercel**.

**Objetivo:** despliegue reproducible en **menos de 10 minutos** desde un commit a `main`, medido automáticamente en cada ejecución.

## Arquitectura

```mermaid
flowchart LR
    dev[git push a main] --> CI
    subgraph CI[GitHub Actions]
        t[Lint + tests] --> c[Build y smoke test<br/>del contenedor Docker]
        c --> b[vercel build<br/>SHA grabado en el build]
        b --> d[vercel deploy --prod]
        d --> v[Verifica /version == SHA]
        v --> m[Métrica commit → prod]
    end
    tf[Terraform] -.crea el proyecto.-> V
    CI --> V[Vercel<br/>FastAPI como Vercel Function]
    user[Usuario] --> V
```

| Pieza | Decisión | Por qué |
|---|---|---|
| App | FastAPI con `/health` y `/version` | `/version` devuelve el SHA desplegado: así el pipeline comprueba qué está sirviendo producción |
| Contenedor | Dockerfile multi-stage, `python:3.12-slim`, sin root, `HEALTHCHECK` | Cada PR construye la imagen y la prueba; el mismo servicio corre en cualquier plataforma de contenedores |
| Plataforma | Vercel (Python runtime) | Plan gratuito, HTTPS y dominio incluidos, despliegues atómicos |
| IaC | Terraform con el provider `vercel/vercel` | El proyecto y sus variables viven en código, no en clics del dashboard |
| CI/CD | GitHub Actions + Vercel CLI (`build` + `deploy --prebuilt`) | Nada llega a producción sin pasar lint, tests y el build del contenedor |
| Despliegues duplicados | `git.deploymentEnabled: false` en `vercel.json` | Solo despliega el pipeline, no la integración automática de Git |
| Verificación | El pipeline consulta `/version` hasta que producción sirve el SHA exacto | "Desplegado" significa que de verdad está sirviendo |
| Rollback | `vercel rollback` o "Instant Rollback" en el dashboard | Los despliegues son inmutables; volver atrás no requiere reconstruir |

## Estructura

```
app/main.py           Servicio FastAPI (lo detecta Vercel por tool.vercel.entrypoint)
tests/                Pruebas con pytest
Dockerfile            Build multi-stage del contenedor
infra/main.tf         Proyecto de Vercel + variable APP_ENV
vercel.json           Framework y desactivación de auto-deploys de Git
.github/workflows/
  ci.yml              Lint + tests + build y smoke test del contenedor
  deploy.yml          Push a main → CI → vercel build/deploy → verificación → métrica
  infra.yml           terraform fmt + validate en cambios de infra/
scripts/deploy_stats.py  Mediana / p90 / % dentro de la meta de los últimos N despliegues
```

## Puesta en marcha

Requisitos: cuenta de Vercel (gratis), Terraform ≥ 1.6, Node.js, `gh` CLI.

```powershell
# 1. Token de Vercel: vercel.com/account/tokens → crea uno y guárdalo
$env:VERCEL_API_TOKEN = "<token>"

# 2. Proyecto en Vercel con Terraform
terraform -chdir=infra init
terraform -chdir=infra apply

# 3. Vincular la carpeta al proyecto (crea .vercel/project.json con orgId y projectId)
npx vercel link --yes --project deploy-pipeline --token $env:VERCEL_API_TOKEN

# 4. Secretos y variable del repo en GitHub
$p = Get-Content .vercel/project.json | ConvertFrom-Json
gh secret set VERCEL_TOKEN --body $env:VERCEL_API_TOKEN
gh secret set VERCEL_ORG_ID --body $p.orgId
gh secret set VERCEL_PROJECT_ID --body $p.projectId
# Dominio de producción: míralo en el dashboard (Settings → Domains); suele ser
# deploy-pipeline-<algo>.vercel.app porque deploy-pipeline.vercel.app ya puede estar tomado
gh variable set APP_URL --body "https://<tu-dominio>.vercel.app"

# 5. Primer despliegue
git commit --allow-empty -m "primer despliegue"; git push
```

## Medir el resultado

Cada ejecución de `deploy.yml` escribe en el resumen del job una tabla con **commit → producción** y **pipeline → producción**, y sube `deploy-metrics.json` como artefacto. Para el agregado:

```bash
python scripts/deploy_stats.py --repo <tu-usuario>/deploy-pipeline --last 20
```

## Probar en local

```bash
pip install -r requirements-dev.txt
pytest -q && ruff check .
docker build --build-arg GIT_SHA=$(git rev-parse HEAD) -t deploy-pipeline .
docker run -p 8000:8000 deploy-pipeline
curl localhost:8000/version
```

## Siguientes pasos posibles

- Despliegues de preview por PR con su propia verificación
- Dominio propio administrado también desde Terraform (`vercel_project_domain`)
- Mismo contenedor desplegado en AWS ECS o Cloud Run para comparar tiempos
