# Infra Inventory API

![CI](https://github.com/janishmt/janishmt.github.io/actions/workflows/inventory-api-ci.yml/badge.svg)

API REST en **Python / FastAPI** qui sert de **référentiel technique des équipements du SI** : serveurs, switchs, routeurs, pare-feux et VM.
Elle centralise l'inventaire, valide les données (adresses IPv4/IPv6, hostnames, doublons) et fournit des statistiques et un export CSV, pour être utilisée par d'autres outils d'automatisation.

## Stack

| Domaine | Outils |
|---|---|
| Backend | Python 3.13, FastAPI, Pydantic v2 |
| Base de données | PostgreSQL 16, SQLAlchemy 2 (ORM) |
| Tests | pytest (12 tests, exécutés sur un vrai PostgreSQL en CI) |
| Qualité | Ruff (lint + format) |
| Conteneurs | Docker (image non-root avec healthcheck), Docker Compose |
| CI/CD | GitHub Actions : lint → tests → build Docker → scan de vulnérabilités Trivy |

## Architecture

```
            ┌──────────────────────────── GitHub Actions ────────────────────────────┐
  push ───▶ │  ruff (lint/format)  ─▶  pytest + PostgreSQL  ─▶  docker build  ─▶  Trivy │
            └─────────────────────────────────────────────────────────────────────────┘

  Client / script d'automatisation
            │  HTTP / JSON
            ▼
  ┌──────────────────────┐        SQLAlchemy        ┌──────────────────┐
  │  FastAPI (uvicorn)   │ ───────────────────────▶ │  PostgreSQL 16   │
  │  - validation Pydantic│                          │  table "assets"  │
  │  - /assets, /stats   │                          └──────────────────┘
  └──────────────────────┘
        conteneur Docker            docker compose            conteneur Docker
```

## Endpoints

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/health` | Sonde de supervision |
| `GET` | `/assets` | Liste filtrable : `type`, `environment`, `status`, recherche `q`, pagination `skip`/`limit` |
| `POST` | `/assets` | Ajout d'un équipement (409 si hostname ou IP déjà utilisé) |
| `GET` | `/assets/{id}` | Détail d'un équipement |
| `PATCH` | `/assets/{id}` | Mise à jour partielle (statut, OS, environnement, propriétaire) |
| `DELETE` | `/assets/{id}` | Suppression |
| `GET` | `/assets/export.csv` | Export CSV de l'inventaire |
| `GET` | `/stats` | Répartition par type, environnement et statut |

La documentation interactive (Swagger) est générée automatiquement sur `/docs`.

## Lancer le projet

```bash
cd infra-inventory-api
docker compose up --build
# API : http://localhost:8000  —  Swagger : http://localhost:8000/docs
```

Exemple :

```bash
curl -X POST localhost:8000/assets -H "Content-Type: application/json" \
  -d '{"hostname":"srv-web-01","ip_address":"10.0.1.10","type":"server","os":"Rocky Linux 9","environment":"prod"}'

curl "localhost:8000/assets?type=server&environment=prod"
curl localhost:8000/stats
```

## Tests en local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v          # SQLite en mémoire par défaut
ruff check . && ruff format --check .
```

Pour lancer les tests sur PostgreSQL : `TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/db pytest`.

## Pistes d'évolution

- Authentification par jeton (OAuth2 / JWT) et rôles lecture / écriture
- Migrations de schéma avec Alembic
- Import automatique depuis un scan réseau ou un inventaire Ansible
- Déploiement sur Kubernetes (manifests + Ingress) et métriques Prometheus

---
Projet réalisé par **Janis Hamitouche**, M2 Informatique Réseaux et Systèmes Autonomes, Université Paris Cité — [portfolio](https://janishmt.github.io)
