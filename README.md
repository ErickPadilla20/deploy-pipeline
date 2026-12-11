# deploy-pipeline

Despliegue contenedorizado con **Docker**, infraestructura como código con **Terraform** y CI/CD con **GitHub Actions** hacia **AWS (ECS Fargate)**.

**Objetivo:** despliegue reproducible en **menos de 10 minutos** desde un commit a `main`, medido automáticamente en cada ejecución.

## Arquitectura

```mermaid
flowchart LR
    dev[git push a main] --> CI
    subgraph CI[GitHub Actions]
        t[Tests + lint] --> b[Build imagen<br/>tag = SHA]
        b --> p[Push a ECR]
        p --> d[Nueva task definition<br/>+ update service]
        d --> v[Verifica /version == SHA]
        v --> m[Métrica commit→prod]
    end
    CI -- OIDC, sin llaves --> AWS
    subgraph AWS[AWS]
        ecr[(ECR)] --> ecs[ECS Fargate]
        alb[ALB :80] --> ecs
        ecs --> cw[CloudWatch Logs]
    end
    user[Usuario] --> alb
```

| Pieza | Decisión | Por qué |
|---|---|---|
| Imagen | Multi-stage, `python:3.12-slim`, usuario sin root, `HEALTHCHECK` | Imagen chica y segura; build con caché |
| Versionado | Tag de imagen = SHA del commit, ECR inmutable | Cada despliegue es trazable y reproducible |
| Credenciales | GitHub OIDC → rol IAM limitado a `main` de este repo | Cero llaves de AWS guardadas en GitHub |
| Permisos | El rol solo puede subir a este ECR y actualizar este servicio | Mínimo privilegio |
| Despliegue | Rolling 100/200 % + circuit breaker con rollback | Sin caída; si la versión nueva falla, vuelve sola |
| Velocidad | Caché de capas en GHA, health checks de 10 s, `deregistration_delay` de 10 s | Recorta los tiempos muertos del corte |
| Estado TF | S3 versionado y cifrado + lock nativo (`use_lockfile`) | Sin DynamoDB |
| Verificación | El pipeline consulta `/version` hasta que producción sirve el SHA exacto | "Desplegado" significa que de verdad está sirviendo |

## Estructura

```
app/                  Servicio FastAPI (/, /health, /version)
tests/                Pruebas con pytest
Dockerfile            Build multi-stage
infra/bootstrap/      Bucket S3 para el estado de Terraform (se aplica una vez)
infra/                ECR, ECS Fargate, ALB, IAM/OIDC, CloudWatch
.github/workflows/
  ci.yml              Lint + tests + build y smoke test del contenedor (en PR)
  deploy.yml          Push a main → build → ECR → ECS → verificación → métrica
  infra.yml           terraform fmt + validate en cambios de infra/
scripts/deploy_stats.py  Mediana / p90 / % dentro de la meta de los últimos N despliegues
```

## Puesta en marcha

Requisitos: cuenta AWS, AWS CLI autenticado, Terraform ≥ 1.10, `gh` CLI.

```bash
# 1. Bucket para el estado (una sola vez)
terraform -chdir=infra/bootstrap init
terraform -chdir=infra/bootstrap apply -var="state_bucket_name=tfstate-<tu-usuario>-deploy-pipeline"

# 2. Infraestructura
cp infra/example.tfvars infra/terraform.tfvars   # edita github_repo
terraform -chdir=infra init \
  -backend-config="bucket=tfstate-<tu-usuario>-deploy-pipeline" \
  -backend-config="region=us-east-1"
terraform -chdir=infra apply

# 3. Variables del repo en GitHub (salen de los outputs de Terraform)
terraform -chdir=infra output -json github_variables \
  | jq -r 'to_entries[] | "\(.key) \(.value)"' \
  | while read k v; do gh variable set "$k" --body "$v"; done

# 4. Primer despliegue
git commit --allow-empty -m "primer despliegue" && git push
```

El primer `apply` crea el servicio apuntando a un tag que aún no existe; el primer push a `main` publica la imagen real y el servicio queda sano.

## Medir el resultado

Cada ejecución de `deploy.yml` escribe en el resumen del job una tabla con **commit → producción** y **pipeline → producción**, y sube `deploy-metrics.json` como artefacto. Para el agregado:

```bash
python scripts/deploy_stats.py --repo <tu-usuario>/deploy-pipeline --last 20
```

```
Commit → producción   mediana Xm XXs  p90 Xm XXs  máx Xm XXs
Dentro de la meta (< 10 min): N/N (XX%)
Tasa de éxito del pipeline: N/N (XX%)
```

## Probar en local

```bash
pip install -r requirements-dev.txt
pytest -q && ruff check .
docker build --build-arg GIT_SHA=$(git rev-parse HEAD) -t deploy-pipeline .
docker run -p 8000:8000 deploy-pipeline
curl localhost:8000/version
```

## Costo y limpieza

Con 1 tarea Fargate de 0.25 vCPU / 512 MB y un ALB, el costo principal es el ALB (cobro por hora). Para no pagar de más cuando no estés mostrando el proyecto:

```bash
terraform -chdir=infra destroy
```

## Siguientes pasos posibles

- HTTPS con ACM + dominio propio en Route 53
- Despliegue blue/green con CodeDeploy
- Entornos `staging` y `production` con aprobación manual entre ambos
