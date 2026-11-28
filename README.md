# EMM Mobile

Application officielle d'El Makarem de Mahdia (football + handball), Android et iOS, avec son back-office.

Toute l'architecture est décrite dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Organisation

| Dossier | Contenu | État |
|---|---|---|
| `docs/` | Document d'architecture | v1.3, à valider |
| `backend/` | Back-end Django (API, admin, chat, notifications) | Dossiers et bibliothèques prêts, **aucun code** |
| `mobile/` | Application Flutter (Android + iOS) | Vide, en attente de l'identifiant de l'app |
| `infra/` | Docker Compose, Caddy, scripts de sauvegarde et de déploiement | Vide |
| `avant-projet/` | Phase précédente : maquette, vidéos, offre, communiqués | **Pas sur Git** (privé, ~1 Go) |

## Installer le back-end en local (Windows)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements/dev.txt
```
