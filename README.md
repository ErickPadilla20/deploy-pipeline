# deploy-pipeline

Pipeline de despliegue con **Docker**, infraestructura como código con **Terraform** y CI/CD con **GitHub Actions** hacia **Vercel**.

**Objetivo:** despliegue reproducible en **menos de 10 minutos** desde un commit a `main`, medido automáticamente en cada ejecución.

**Demo:** https://deploy-pipeline-zerorypers-projects.vercel.app · [`/version`](https://deploy-pipeline-zerorypers-projects.vercel.app/version) · [`/docs`](https://deploy-pipeline-zerorypers-projects.vercel.app/docs)

## Resultados (11 de diciembre de 2026)

7 despliegues consecutivos a producción, cada uno disparado por un commit real a `main`:

| Métrica | Valor |
|---|---|
| Commit → producción, mediana | **1 min 17 s** |
| Commit → producción, p90 / máximo | 1 min 21 s / 1 min 22 s |
| Dentro de la meta (< 10 min) | **7 / 7** |
| Producción sirve el SHA exacto del commit | 7 / 7 (verificado por el pipeline) |

Los dos primeros intentos fallaron por configuración del pipeline (faltaba `uv` en el runner y un `.vercelignore` chocaba con el bundle); en ambos casos producción no se tocó, porque Vercel solo publica un despliegue cuando termina bien.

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
| IaC | Terraform con el provider `vercel/vercel`, aplicado en cada despliegue | El proyecto vive en código; sin backend remoto: el script importa el proyecto si ya existe y converge con `apply` |
| CI/CD | GitHub Actions + Vercel CLI (`build` + `deploy --prebuilt`) | Nada llega a producción sin pasar lint, tests y el build del contenedor |
| Despliegues duplicados | `git.deploymentEnabled: false` en `vercel.json` | Solo despliega el pipeline, no la integración automática de Git |
| Verificación | El pipeline consulta `/version` hasta que producción sirve el SHA exacto | "Desplegado" significa que de verdad está sirviendo |
| Rollback | `vercel rollback` o "Instant Rollback" en el dashboard | Los despliegues son inmutables; volver atrás no requiere reconstruir |

## Estructura

```
app/main.py           Servicio FastAPI (lo detecta Vercel por tool.vercel.entrypoint)
tests/                Pruebas con pytest
Dockerfile            Build multi-stage del contenedor
infra/main.tf         Proyecto de Vercel
infra/reconcile.sh    Import + apply sin backend de estado remoto
vercel.json           Framework y desactivación de auto-deploys de Git
.github/workflows/
  ci.yml              Lint + tests + build y smoke test del contenedor
  deploy.yml          Push a main → CI → vercel build/deploy → verificación → métrica
  infra.yml           terraform fmt + validate en cambios de infra/
scripts/deploy_stats.py  Mediana / p90 / % dentro de la meta de los últimos N despliegues
```

## Puesta en marcha

Solo hace falta **un secreto**; Terraform y el despliegue corren dentro de GitHub Actions.

1. Crea una cuenta gratuita en Vercel y un token en **vercel.com/account/tokens**.
2. En el repo de GitHub: **Settings → Secrets and variables → Actions → New repository secret** → `VERCEL_TOKEN`.
3. Haz push a `main` (o corre el workflow *Deploy* a mano). El pipeline:
   - corre lint, pruebas y el build del contenedor;
   - en paralelo, `infra/reconcile.sh` crea o importa el proyecto de Vercel y aplica Terraform;
   - construye, despliega a producción y verifica que la URL sirva el SHA del commit.
4. Opcional: crea la variable `APP_URL` con el dominio de producción (`https://<proyecto>.vercel.app`) para que también se verifique.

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
