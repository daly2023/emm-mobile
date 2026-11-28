# EMM Mobile

Application officielle d'El Makarem de Mahdia (football + handball), Android et iOS, avec son back-office.

Toute l'architecture est décrite dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Organisation

| Dossier | Contenu | État |
|---|---|---|
| `docs/` | Document d'architecture | v1.3, à valider |
| `backend/` | Back-end Django | Lot 1 (modèles, admin) + **API d'authentification** · documentation sur `/api/docs/` |
| `mobile/` | Application Flutter (`tn.makaremmahdia1937.emm`) | **Écrans d'authentification** branchés sur l'API · voir [mobile/README.md](mobile/README.md) |
| `infra/` | Docker Compose de développement (PostgreSQL, Redis) | Développement seulement |
| `avant-projet/` | Phase précédente : maquette, vidéos, offre, communiqués | **Pas sur Git** (privé, ~1 Go) |

## Organisation d'une app du back-end

Chaque app (`backend/apps/<app>/`) est découpée de la même façon :

```
models/        un fichier par modèle
validators/    règles de validation des champs
services/      règles métier (appelées par l'API et l'admin)
serializers/   format JSON de l'API (étape 1)
views/         points d'entrée de l'API (étape 1)
admin/         back-office, un fichier par écran
tests/         tests de l'app
management/    commandes
migrations/
```

## Lancer le back-end en local (Windows)

Prérequis : Docker Desktop démarré.

```powershell
# 1. Base de données et Redis
docker compose -f infra/docker-compose.dev.yml up -d

# 2. Environnement Python (la première fois)
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements/dev.txt

# 3. Base de données et données de démo
python manage.py migrate
python manage.py seed_demo          # uniquement sur une base vide

# 4. Compte technique pour l'administration
python manage.py createsuperuser

# 5. Lancer le serveur → http://127.0.0.1:8000/admin/
python manage.py runserver
```

## Tests et qualité

```powershell
cd backend
.venv\Scripts\activate
pytest                 # tous les tests
ruff check .           # vérification du code
ruff format .          # mise en forme
```
