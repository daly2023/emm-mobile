# EMM Mobile — Document d'architecture

> Version 1.3 · 28 novembre 2026 · statut : **à valider**
> v1.1 : rôles créés librement par l'admin (§5.8), directs EMM TV (§4.9.1).
> v1.2 : notifications au cœur du produit (§8 bis).
> v1.3 : tout le monde est supporter, on devient joueur via le groupe du coach (§6.3), inscription par saison `PlayerSeason` (§4.4), changement de saison (§4.17), chat V1 simplifié avec groupes rattachés à la catégorie (§4.6), plus de modèle Convocation, développement par lots (§13).
> Application officielle d'El Makarem de Mahdia (football + handball), Android et iOS, avec son back-office.

---

## 0. Décisions prises

| Sujet | Décision |
|---|---|
| Back-end | Django 5 + Django REST Framework + Django Channels |
| Mobile | Flutter, une seule base de code pour Android et iOS |
| Langues | Français + darija tunisienne **en lettres arabes** (de droite à gauche) |
| Base de données | PostgreSQL |
| Temps réel / tâches de fond | Redis + Celery (worker et beat) |
| Photos et fichiers | Cloudflare R2 (compatible S3) + CDN Cloudflare |
| Hébergement | Hetzner, un VPS sous Docker Compose · budget d'environ 30 $/mois |
| Notifications push | Firebase Cloud Messaging (Android + iOS via APNs) |
| QR code | Uniquement pour les billets et abonnements (scan à l'entrée) |
| Présences | Remplies à la main par le coach : **P** présent, **R** retard, **M** malade, **A** absent |
| Paiement en ligne | Inclus, avec un **prestataire interchangeable** (système d'adaptateurs) |
| Finances | Espace réservé au **directeur du club** |
| Builds iOS | Dans le cloud (Codemagic), tests sur iPhone via TestFlight, pas de Mac |
| Inscription | Google, Apple, ou formulaire avec **vrai prénom et vrai nom** + mot de passe. L'identifiant de connexion est **généré automatiquement**, l'ID membre `M-…` se trouve dans le profil. **E-mail et téléphone facultatifs** (conseillés pour récupérer le compte). **Pas de SMS en V1** |
| Comptes | **Tout le monde est supporter** (sauf l'équipe admin). Staff = supporter à qui l'admin donne un rôle. Joueur = supporter ajouté par son coach dans le groupe de sa catégorie |
| Saison | Chaque joueur a **une seule catégorie par saison**. Rien n'est supprimé : les saisons passées restent consultables en lecture seule |
| Chat V1 | Groupes créés par le coach + messages privés. Texte, photos, fichiers. **Vocaux en V1.1**, pas de vidéo. Convocation = message « important » avec accusés de lecture |

---

## 1. Vue d'ensemble

```
                         ┌──────────────────────────────┐
                         │  App Flutter (Android / iOS) │
                         └──────┬───────────────┬───────┘
                       HTTPS/REST│               │WebSocket (chat)
                                 ▼               ▼
                         ┌──────────────────────────────┐
                         │   Cloudflare (DNS, CDN, WAF) │
                         └──────────────┬───────────────┘
                                        ▼
 ┌──────────────────────── VPS Hetzner (Docker Compose) ───────────────────────┐
 │  Caddy (HTTPS) ──► Django ASGI (uvicorn)                                    │
 │                     ├─ DRF   : API REST /api/v1/                            │
 │                     ├─ Channels : /ws/  (chat, compteurs en direct)         │
 │                     └─ Admin Django (Unfold) : back-office                  │
 │  Celery worker  : e-mails, push, miniatures, webhooks, exports              │
 │  Celery beat    : rapprochement des paiements, expiration des stories,      │
 │                   sauvegardes, rappels                                      │
 │  PostgreSQL     Redis (cache, file Celery, couche Channels)                 │
 └───────────────────────────────┬─────────────────────────────────────────────┘
                                 │
        ┌──────────────┬─────────┴───────┬──────────────────┬─────────────────┐
        ▼              ▼                 ▼                  ▼                 ▼
  Cloudflare R2    Firebase FCM     Brevo / SES      Prestataires de     Sentry
  (photos, docs,   (push)           (e-mails :       paiement (Konnect,  (erreurs)
   sauvegardes)                      codes OTP)       Flouci, ClicToPay…)
```

**Règle d'or pour pouvoir grandir :** le serveur d'application ne stocke **rien** sur son disque. Les fichiers vont dans R2, les données dans PostgreSQL, l'état temporaire dans Redis, et l'authentification se fait par JWT, sans session serveur. On peut donc ajouter des serveurs d'application sans rien réécrire.

---

## 2. Stack technique

### 2.1 Back-end

| Rôle | Bibliothèque |
|---|---|
| API | `djangorestframework`, `django-filter` |
| Schéma OpenAPI (génère le client Flutter) | `drf-spectacular` |
| Authentification JWT (rotation + liste noire) | `djangorestframework-simplejwt` |
| Connexion Google / Apple (vérification des jetons) | `google-auth`, `PyJWT` (clés publiques Apple) |
| Temps réel | `channels`, `channels-redis` |
| Tâches de fond | `celery`, `django-celery-beat` |
| Stockage S3 / R2 | `django-storages[s3]`, `boto3` |
| Traitement des images | `Pillow` (génération WebP en plusieurs tailles) |
| Push | `firebase-admin` |
| Back-office | admin Django + `django-unfold` |
| Champs chiffrés (données sensibles) | `cryptography` (Fernet) dans un champ personnalisé |
| Variables d'environnement | `django-environ` |
| Qualité | `pytest-django`, `factory-boy`, `ruff`, `mypy` (optionnel) |
| Erreurs | `sentry-sdk` |

### 2.2 Mobile (Flutter)

| Rôle | Package |
|---|---|
| État | `flutter_riverpod` |
| Navigation avec garde par rôle | `go_router` |
| HTTP + client généré | `dio` + `openapi-generator` (dart-dio) |
| Push | `firebase_messaging`, `flutter_local_notifications` |
| Scanner un QR | `mobile_scanner` |
| Afficher le QR d'un billet | `qr_flutter` |
| Biométrie | `local_auth` |
| Connexion Google / Apple | `google_sign_in`, `sign_in_with_apple` |
| Stockage sécurisé des jetons | `flutter_secure_storage` |
| Hors connexion (billets) | `drift` (SQLite) |
| Langues + RTL | `flutter_localizations`, `intl`, fichiers ARB |
| Photos | `image_picker`, `cached_network_image` |
| Chat | `web_socket_channel` |
| Erreurs | `sentry_flutter` |

### 2.3 Outillage

- **Git** en monorepo, CI **GitHub Actions** pour le back-end (tests, build de l'image Docker, déploiement SSH).
- **Codemagic** pour les builds Android et iOS, avec envoi vers TestFlight et Google Play (test interne).

---

## 3. Organisation du dépôt

```
emm-mobile/
├── backend/
│   ├── config/
│   │   ├── settings/ (base.py, dev.py, prod.py, test.py)
│   │   ├── urls.py   asgi.py   celery.py
│   ├── apps/
│   │   ├── common/        modèles de base, pagination, erreurs, utilitaires
│   │   ├── accounts/      utilisateurs (code membre), appareils, codes e-mail
│   │   ├── access/        rôles, permissions, affectations, fonctionnalités
│   │   ├── club/          saisons, sections, catégories, changement de saison
│   │   ├── members/       joueurs (ID), demandes, inscriptions par saison, liens parents, staff
│   │   ├── training/      planning, présences, évaluations
│   │   ├── messaging/     groupes, messages privés, lectures, signalements (Channels)
│   │   ├── matches/       matchs, scores, compétitions
│   │   ├── content/       actualités, stories, partenaires
│   │   ├── emmtv/         vidéos, directs, votes « homme du match »
│   │   ├── ticketing/     billets, abonnements, scans
│   │   ├── store/         produits, variantes, stock, commandes
│   │   ├── payments/      paiements, adaptateurs de prestataires, webhooks
│   │   ├── finance/       journal financier, versements, tableau du directeur
│   │   ├── loyalty/       points Makarem Fans, récompenses
│   │   ├── donations/     dons, campagnes de soutien
│   │   ├── memoire/       Mémoire Makarem (archives)
│   │   ├── media/         fichiers envoyés (URL présignées, miniatures)
│   │   ├── notifications/ notifications, préférences, envoi FCM
│   │   ├── audit/         journal d'audit
│   │   └── legal/         CGU, consentements, droit à l'image
│   ├── tests/
│   ├── requirements/ (base.txt, dev.txt, prod.txt)
│   └── Dockerfile
├── mobile/                       (application Flutter, voir §9)
├── infra/
│   ├── docker-compose.yml        (prod)
│   ├── docker-compose.dev.yml
│   ├── Caddyfile
│   └── scripts/ (backup.sh, restore.sh, deploy.sh)
└── docs/
    └── ARCHITECTURE.md
```

---

## 4. Modèle de données

> Conventions : clé primaire **UUID** pour tout objet exposé par l'API. Chaque modèle hérite de `TimeStampedModel` (`created_at`, `updated_at`). Montants en **millimes, nombres entiers** (`10 DT = 10000`).

### 4.1 `accounts`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| **User** | **username** (unique, identifiant de connexion **généré automatiquement** à partir du prénom et du nom, §6.1), password (vide si connexion Google / Apple uniquement), email (facultatif, unique), phone (facultatif, unique), is_email_verified, is_phone_verified, first_name, last_name, birth_date, language (`fr` / `ar-TN`), gender (pour l'affichage Makarimiste / Makarimista), **member_code** (`M-482137`, unique), status (`active`, `suspended`, `deleted`) | `AbstractBaseUser` personnalisé, présent **dès la première migration**. **Uniquement l'identité**, aucun rôle ici |
| **SocialAccount** | user, provider (`google`, `apple`), provider_uid, email_from_provider | Connexion « Continuer avec Google / Apple » |
| **VerificationCode** | user, channel (`email`, `sms`), purpose (`verify`, `login_2fa`, `password_reset`), code_hash, expires_at, attempts, used_at | Code à 6 chiffres, valable 10 min, 5 essais au maximum |
| **RecoveryCode** | user, code_hash, created_by (admin), expires_at, used_at | Code à usage unique donné **au club, en personne** (§6.1.2) |
| **Device** | user, name, platform, app_version, push_token, last_seen_at, last_ip, refresh_jti, revoked_at | Liste des appareils et déconnexion à distance |
| **LoginAttempt** | identifier, ip, success, at | Blocage après 3 échecs |

**Code membre `M-482137` :** un code court, facile à dicter, affiché dans le profil de chaque compte (avec un QR à montrer au coach). C'est lui que le joueur donne à son coach. C'est « M- » suivi de **6 chiffres** tirés au hasard : facile à dicter au téléphone, et pas de numéro qui se suit, pour qu'on ne puisse pas deviner les codes des autres.

**Plus d'invitation par e-mail :** le staff a déjà un compte supporter. L'admin lui attribue simplement un rôle (§6.4).

### 4.2 `access` — rôles, permissions, fonctionnalités

| Modèle | Champs principaux |
|---|---|
| **Role** | code (`coach`, `photographe`…), name_fr, name_ar, description, color, icon, is_system (rôle livré avec l'app, non supprimable), scope_type (`club`, `section`, `category`), is_active, created_by |
| **Permission** | code (`attendance.mark`…), feature (FK vers Feature), name_fr, name_ar, description_fr, description_ar, level (`normal`, `sensitive`, `protected`) |
| **RolePermission** | role, permission (droits par défaut du rôle) |
| **Assignment** | user, role, section (vide = toutes), category (vide = toutes), season (vide = permanent), valid_from, valid_to, created_by |
| **AssignmentOverride** | assignment, permission, granted (vrai = ajouté, faux = retiré) : ce sont les interrupteurs de l'écran 26 |
| **Feature** | code (`store`…), name_fr, name_ar, icon, enabled, min_app_version |
| **RoleChangeLog** | role, changed_by, before (JSON), after (JSON), at : historique de chaque modification de rôle |

Le détail du fonctionnement est au §5 (§5.8 : création de rôles par l'admin).

### 4.3 `club`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| **Season** | name (`2026-27`), start_date, end_date, status (`preparing`, `current`, `closed`) | Modèle central. **Une seule saison `current`** (contrainte en base). Une saison `closed` est en lecture seule (§4.17) |
| **Section** | code (`FB`, `HB`), name_fr, name_ar | Football, Handball |
| **Category** | section, code (`U13`), name_fr (`Minimes`), name_ar, order, age_min, age_max, is_active | École, Minimes, Cadets, Juniors, Seniors. `order` sert à savoir quelle catégorie est **plus âgée**. `age_min` / `age_max` permettent de **proposer** la catégorie d'un joueur à chaque saison selon son année de naissance |

Les équipes (`Team`, par exemple « U13 A » et « U13 B ») ne sont **pas dans la V1** : le groupe de la catégorie suffit. On les ajoutera si le club a plusieurs équipes dans une même catégorie.

### 4.4 `members`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| **PlayerRequest** | requested_by (User), for_self (vrai = « c'est moi », faux = « c'est mon enfant »), first_name, last_name, birth_date, section, relation (si enfant), **code** (`M-…`, celui du compte ou celui du profil enfant), status (`pending`, `accepted`, `rejected`, `cancelled`), decided_by, decided_via (`coach_group`, `admin`), decided_at, reject_reason | La « demande d'être joueur » (§6.3). Une seule demande en attente par personne |
| **Player** | player_id (`EMM-FB-0217`), first_name, last_name, birth_date, section, photo, user (OneToOne, **peut être vide**), member_code (si pas de compte), position, status (`active`, `inactive`) | Un enfant sans téléphone **n'a pas de compte** : il est géré par son parent, et reçoit quand même son propre code `M-…` |
| **PlayerSeason** | player, season, category, status (`registered`, `exit_pending`, `left`), licence_number, medical_certificate_until, joined_at, left_at, left_reason, decided_by | **L'inscription du joueur pour une saison.** Une seule ligne par joueur et par saison (contrainte unique), donc **une seule catégorie** par saison. Les lignes des saisons précédentes ne sont jamais modifiées |
| **ParentLink** | parent (User), player, relation (`père`, `mère`, `tuteur`), status (`pending`, `approved`, `rejected`), reviewed_by, reviewed_at | Créé automatiquement quand la demande faite par le parent est acceptée. Un parent peut avoir **plusieurs enfants** |
| **StaffProfile** | user, title (`Entraîneur des gardiens`…), bio, photo | Les droits viennent des affectations (`Assignment`) |

**Format de l'ID joueur :** `EMM-{SECTION}-{NUMÉRO}`, par exemple `EMM-FB-0217`. Il est **définitif** : la catégorie n'y figure pas, puisqu'elle change chaque saison. On l'affiche à côté. Le numéro est généré par une séquence PostgreSQL propre à chaque section, au moment où la demande est acceptée.

**Joueur, ancien joueur, supporter :** un joueur qui quitte le club garde son compte, son ID et tout son historique. Il n'a simplement pas de `PlayerSeason` pour la nouvelle saison, et l'app l'affiche comme supporter.

### 4.5 `training`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| **Session** | group (le groupe de chat de la catégorie, §4.6), season, type (`training`, `match`, `meeting`), starts_at, ends_at, location, notes, created_by | Planning de la semaine |
| **Attendance** | session, player, status (`P`, `R`, `M`, `A`), justified, note, marked_by, marked_at | **Une seule ligne par joueur et par séance** (contrainte unique). Remplissage manuel |
| **AbsenceNotice** | player, parent, session (ou date), reason (`malade`, `autre`), message | Le parent prévient à l'avance, la case de présence est pré-remplie |
| **Evaluation** | player, coach, date, scores (JSON par critère), comment, visible_to_parent | Suivi des performances |

**Le groupe de chat sert aussi de groupe d'entraînement.** La feuille de présence d'une séance contient les joueurs du groupe, y compris les joueurs plus jeunes ajoutés à la main par le coach (surclassement). Il n'y a pas de modèle de groupe séparé.

**Pas de modèle Convocation en V1 :** une convocation est un **message important** dans le groupe (§4.6.4).

**Règles :** une absence (`A`) ou un statut malade (`M`) notifie les parents liés. À partir de 3 absences non justifiées, le coach reçoit une alerte.

### 4.6 `messaging`

> **V1 volontairement simple** : des groupes créés par le coach, et des messages privés. Pas de conversations « trio », « comité » ou « annonces ».

| Modèle | Champs principaux | Remarques |
|---|---|---|
| **Conversation** | kind (`group`, `direct`), title, photo, **section, category, season** (obligatoires pour un groupe), status (`active`, `frozen`, `archived`), created_by | Un groupe appartient à **la catégorie et à la saison**, jamais à un coach (§4.6.2) |
| **Participant** | conversation, user, player (si la personne est là en tant que joueur ou parent d'un joueur), member_role (`staff`, `player`, `parent`), added_by, joined_at, left_at, removed_by, last_read_at, muted_until | `last_read_at` donne les accusés de lecture sans table supplémentaire |
| **Message** | conversation, sender, kind (`text`, `photo`, `file`, `system`, plus `voice` en V1.1), body, attachment (MediaAsset), **is_important**, pinned_until, created_at, edited_at, deleted_at | `system` = « Le coach a ajouté Ahmed », « Youssef a fait une capture d'écran »… |
| **MessageReport** | message, reporter, reason, status | Seul moyen pour l'admin de voir un message privé |
| **ScreenshotEvent** | conversation, user, platform, at | Captures détectées sur iPhone (§4.6.4) |

#### 4.6.1 Les groupes du coach

```
Coach U13 Football (rôle coach, périmètre FB / U13, saison 2026-27)
 └─ crée « Minimes U13 · 2026-27 »   (section=FB, category=U13, season=2026-27)
     ├─ ajoute des membres par leur code M-…  → l'app affiche nom + photo → il confirme
     │    • compte avec une demande de joueur en attente → devient JOUEUR (§6.3)
     │    • compte sans demande → il reçoit une proposition à accepter (§6.3)
     │    • joueur déjà inscrit en U13 → simplement ajouté
     │    • joueur d'une catégorie PLUS JEUNE de la même section → ajouté (surclassement)
     │    • joueur d'une catégorie plus âgée ou d'une autre section → refusé
     ├─ bouton « ajouter toute la catégorie » (tous les PlayerSeason U13 de la saison)
     └─ les parents liés des joueurs mineurs sont ajoutés automatiquement avec le joueur
```

- Seules les personnes qui ont `chat.manage_group` sur la catégorie (le coach, l'adjoint, le responsable de section) gèrent le groupe : ajouter, retirer, renommer.
- Un coach peut créer plusieurs groupes dans sa catégorie (par exemple « U13 · Gardiens »).
- **Retirer un joueur :**
  - Du groupe de **sa propre catégorie** : le joueur sort du groupe tout de suite, son `PlayerSeason` passe à `exit_pending`, et l'admin reçoit une alerte. L'admin **confirme le départ** (`left`, le joueur redevient supporter pour la saison) ou **contacte le coach** et le réintègre.
  - D'un groupe où il était **surclassé** : il sort du groupe, sans alerte. Il reste joueur de sa catégorie.

#### 4.6.2 Quand le coach part

Les droits sur un groupe viennent du **rôle**, pas de la personne :

1. L'admin retire le rôle du coach (fin de l'`Assignment`). Il redevient supporter et **perd l'accès immédiatement** aux groupes et aux messages privés de la catégorie.
2. Les groupes de la catégorie passent en `frozen` : les membres lisent toujours, mais personne ne peut ajouter ou retirer. L'admin peut y écrire en dépannage.
3. L'admin donne le rôle « coach U13 » à quelqu'un d'autre. Les groupes repassent en `active`, et le nouveau coach voit **tout l'historique**, sans rien transférer à la main.

**Les messages privés du staff suivent la même règle** : une conversation privée coach ↔ joueur porte la catégorie. Le nouveau coach y a donc accès, l'ancien non.

#### 4.6.3 Messages privés

- Autorisés entre un **membre du staff** et un **joueur ou parent de son périmètre**, et entre membres du staff.
- **Un supporter ne peut pas écrire en privé à un joueur**, ni un joueur à un autre joueur en V1.
- **L'admin du club ne lit pas les conversations privées.** Il voit uniquement les messages **signalés**.

#### 4.6.4 Être sûr que le message est vu (convocations)

| Outil | Fonctionnement |
|---|---|
| **Accusés de lecture** | Sous chaque message du coach : « Vu par 14 / 18 », avec la liste de ceux qui ne l'ont pas encore ouvert |
| **Message important** (case cochée par le coach avant l'envoi) | Push **prioritaire**, même si le groupe est en sourdine · message **épinglé** en haut du groupe · bandeau sur l'accueil tant qu'il n'est pas ouvert · **relances automatiques** de ceux qui ne l'ont pas lu (3 h après, puis la veille de la séance) · envoyé aussi aux **parents** des mineurs |
| **Bouton « Relancer »** | Le coach relance d'un coup ceux qui n'ont pas vu |

#### 4.6.5 Captures d'écran (écrans du chat seulement)

| | Android | iPhone |
|---|---|---|
| Capture d'écran | **Bloquée** (`FLAG_SECURE`) | Impossible à bloquer (limite d'Apple) : **détectée** → message système dans la conversation + `ScreenshotEvent` |
| Enregistrement de l'écran | **Bloqué** | Contenu **masqué** pendant l'enregistrement |

Une personne peut toujours photographier l'écran avec un autre téléphone : c'est une protection dissuasive.

#### 4.6.6 Garde-fous sur le stockage

| Règle | Valeur V1 |
|---|---|
| Vidéos dans le chat | **Interdites** (les vidéos passent par EMM TV / YouTube) |
| Photos | Compressées sur le téléphone avant l'envoi (1600 px, ~200 Ko) |
| Fichiers (PDF de planning…) | 5 Mo au maximum |
| Vocaux (**V1.1**) | Format Opus ~24 kbit/s, 2 min au maximum (~360 Ko) |
| Chargement | 30 messages à la fois, la suite en remontant |
| Cache sur le téléphone | 200 derniers messages par conversation, 100 Mo de médias |
| Anti-spam | Nombre maximum de messages par minute |
| Anciennes saisons | Groupes en lecture seule. Suppression éventuelle des médias après quelques années, si le club le décide |

Estimation pour une saison : ~300 Mo de texte dans PostgreSQL, ~12 Go de photos et ~5 Go de vocaux sur R2, soit **moins de 0,50 $ par mois**.

### 4.7 `matches`

| Modèle | Champs principaux |
|---|---|
| **Competition** | section, season, name (`Ligue 2`, `Handball Élite`) |
| **Fixture** | competition, round (`J9`), opponent, opponent_logo, is_home, kickoff_at, venue, status (`scheduled`, `live`, `finished`, `postponed`), score_emm, score_opponent, cover |

Ce modèle est partagé par les actualités (scores), la billetterie et EMM TV.

### 4.8 `content`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| **Post** | type (`news`, `communique`, `result`), title, body, cover, section (optionnel), fixture (optionnel), status (`draft`, `published`), published_at, author, pinned | Une seule langue par post, au choix de l'auteur |
| **Story** | media, caption, author, status (`pending`, `approved`, `rejected`), moderated_by, published_at, expires_at | Validée avant publication (écran 28), expire après 24 h |
| **Partner** | name, logo, tier (`maillot`, `officiel`…), website, offer_text, active, order | Vitalait, Bogo, Zouila, L'Espadon |
| **PartnerStat** | partner, date, impressions, clicks | Statistiques agrégées par jour pour les sponsors |

### 4.9 `emmtv`

| Modèle | Champs principaux |
|---|---|
| **Video** | kind (`live`, `replay`, `highlight`, `show`), title, provider (`youtube`, puis éventuellement `cloudflare_stream`), external_id (ID de la vidéo YouTube), thumbnail, fixture (optionnel), live_status (`upcoming`, `live`, `ended`), scheduled_start, actual_start, actual_end, published_at, status |
| **MotmPoll** | fixture, candidates (M2M Player), opens_at, closes_at |
| **MotmVote** | poll, user, player (unique par utilisateur et par sondage) |

Les vidéos ne sont **pas hébergées chez nous** : l'app intègre le lecteur YouTube, ce qui ne coûte rien en bande passante. Le fonctionnement des directs est détaillé au §4.9.1.

#### 4.9.1 Les directs EMM TV dans l'app

**Choix : YouTube Live, intégré dans l'app.**

```
Caméra / smartphone au stade
   │  (HDMI ou application de diffusion)
   ▼
Encodeur : OBS sur PC portable (score et logos en incrustation)
           ou application mobile (Larix Broadcaster, Prism Live)
   │  RTMP + clé de diffusion
   ▼
Chaîne YouTube EMM TV  ──►  le direct est diffusé par YouTube (gratuit, sans limite de spectateurs)
   │  ID de la vidéo
   ▼
Studio EMM TV (écran 30) : on colle le lien, ou c'est automatique (V2)
   │
   ▼
Django : Video(kind=live, live_status=live) → push « 🔴 EMM en direct » → l'app l'affiche en haut de l'accueil
   │
   ▼
App Flutter : lecteur intégré (youtube_player_iframe) + score du match en temps réel en dessous
```

**Ce qu'il faut :**

| Besoin | Détail |
|---|---|
| Chaîne YouTube du club | Vérifiée par téléphone, diffusion en direct activée (délai d'activation d'environ 24 h la première fois). **L'intégration dans d'autres sites ou apps doit être autorisée** |
| Matériel | Caméra ou smartphone récent, trépied, micro. Le club a déjà le matériel EMM TV |
| Encodeur | OBS Studio (gratuit) sur un PC portable, ou une application mobile de diffusion RTMP |
| Connexion au stade | **5 à 10 Mbit/s en envoi**, stables, pour de la 1080p. Routeur 4G/5G dédié ou fibre. C'est le point le plus souvent sous-estimé |
| Côté app | Package `youtube_player_iframe` |
| Côté back | Champs `live_status` et dates sur `Video`, notification push, score en temps réel via Channels |

**Déroulement d'un direct :**
1. **Avant le match** : EMM TV programme le direct sur YouTube, puis dans le studio de l'app (lien + match lié). La carte « Bientôt en direct » apparaît, avec un compte à rebours.
2. **Coup d'envoi** : bouton « Démarrer le direct » dans le studio → `live_status=live` → push à tous les supporters (selon leurs préférences de notifications).
3. **Pendant le match** : le score est mis à jour par EMM TV ou le staff (`results.publish`) et arrive en temps réel sous le lecteur.
4. **Fin** : bouton « Terminer » → la vidéo devient automatiquement un **replay** (YouTube la garde), sans aucune action supplémentaire.

**V2 (automatisation) :** relier la chaîne YouTube du club par OAuth (YouTube Data API). Django crée alors lui-même le direct, récupère la clé de diffusion, et une tâche Celery détecte toute seule le début et la fin du direct.

**Alternatives écartées pour la V1 :**

| Option | Pourquoi pas tout de suite |
|---|---|
| Facebook Live | L'intégration dans une app est mauvaise (connexion souvent demandée, lecteur limité). On peut quand même **diffuser en parallèle** sur Facebook avec OBS ou Restream |
| Notre propre diffusion (Cloudflare Stream, Mux) | Payée à la minute regardée : environ 1 $ pour 1 000 minutes. 500 spectateurs × 90 min ≈ **45 $ par match**, hors budget. À envisager seulement pour des **directs payants ou exclusifs** : le système de fournisseurs (`provider`) le permet sans refonte |

**⚠️ Droits de diffusion :** les matchs officiels de championnat (Ligue 2 de football, Handball Élite) peuvent être soumis aux droits TV détenus par la fédération (FTF, FTHB) ou par un diffuseur. **À vérifier avant de diffuser** ces matchs en direct. Les matchs des jeunes, les entraînements, les émissions et les conférences de presse ne posent en général pas de problème.

### 4.10 `ticketing`

| Modèle | Champs principaux | Remarques |
|---|---|---|
| **TicketProduct** | fixture, name (`Tribune A`), price, capacity, sales_open_at, sales_close_at, loyalty_points | |
| **Ticket** | product, owner, payment, status (`valid`, `used`, `cancelled`, `refunded`), issued_at, used_at | |
| **PassPlan** | season, section (vide = toutes), name (`Pass Saison Football`), price, loyalty_points, perks | |
| **SeasonPass** | plan, owner, payment, status, valid_from, valid_to | |
| **Scan** | ticket ou pass, fixture, scanned_by, device, scanned_at, result (`ok`, `already_used`, `invalid`, `wrong_match`) | Historique des contrôles |

**Le QR code fonctionne hors connexion :**
- Le QR contient un **jeton signé** (Ed25519) avec l'ID du billet, l'ID du match et une date d'expiration.
- La clé privée reste sur le serveur. L'app de contrôle a la clé publique, elle vérifie donc la signature **sans réseau**.
- Avant le match, l'app de contrôle télécharge la liste des billets annulés et déjà utilisés.
- Les scans sont synchronisés dès que le réseau revient, ce qui détecte les doubles passages.
- Le billet est enregistré sur le téléphone du supporter (`drift`) et s'affiche sans connexion.

### 4.11 `store`

| Modèle | Champs principaux |
|---|---|
| **Product** | name, description, category, images, active |
| **Variant** | product, size, color, sku, price, stock |
| **StockMovement** | variant, delta, reason (`sale`, `restock`, `return`, `adjust`), order (optionnel), by |
| **Order** | number, user, status (`pending_payment`, `paid`, `preparing`, `ready`, `shipped`, `delivered`, `cancelled`), delivery_mode (`pickup`, `delivery`), address, total |
| **OrderItem** | order, variant, quantity, unit_price |

Le stock affiché est la somme des mouvements, ce qui garde une trace de chaque changement.

### 4.12 `payments` — détail au §7

| Modèle | Champs principaux |
|---|---|
| **ProviderConfig** | code (`konnect`…), is_active, is_default, credentials (chiffrées), fee_percent, fee_fixed |
| **Payment** | payable (GenericFK vers Order, Ticket, SeasonPass, Donation), amount, currency (`TND`), provider, provider_ref, status, idempotency_key, checkout_url, expires_at |
| **PaymentEvent** | payment, type, payload, signature_ok, received_at (journal des webhooks) |
| **Refund** | payment, amount, reason, status, provider_ref |

### 4.13 `finance`

| Modèle | Champs principaux |
|---|---|
| **LedgerEntry** | date, source (`ticket`, `pass`, `store`, `donation`), kind (`sale`, `fee`, `refund`, `payout`), amount (signé), payment, season, section, fixture (optionnel) |
| **Payout** | provider, amount, date, bank_reference, entries couvertes |

Les lignes du journal ne sont **jamais modifiées**. Une correction se fait par une nouvelle ligne inverse. Tous les totaux du tableau du directeur sont calculés à partir de ce journal.

### 4.14 `loyalty`

| Modèle | Champs principaux |
|---|---|
| **PointsEntry** | user, delta (+ ou −), reason (`ticket`, `pass`, `store`, `motm_vote`, `redemption`…), source (GenericFK) |
| **Reward** | name, cost_points, stock, image, active |
| **Redemption** | user, reward, status (`requested`, `ready`, `collected`), code |

Le solde et le niveau Makarem Fans se calculent à partir de ce journal.

### 4.15 `donations`, `memoire`, `media`, `notifications`, `audit`, `legal`

| App | Modèles |
|---|---|
| donations | **Campaign** (titre, objectif, dates), **Donation** (user optionnel, campagne, montant, message, anonymous, payment) |
| memoire | **ArchiveEntry** (titre, époque, catégorie (`légendes`, `titres`, `photos`), texte, images, ordre) |
| media | **MediaAsset** (owner, bucket (`public`, `private`), key, mime, width, height, variants JSON, status) |
| notifications | **NotificationType**, **Topic**, **Subscription**, **Campaign**, **Notification**, **NotificationPreference**, **DeliveryStat** : détail au §8 bis |
| audit | **AuditLog** (actor, action, target GenericFK, metadata JSON, ip, at) |
| legal | **TermsVersion** (version, texte, date), **Consent** (user, kind (`cgu`, `parental`, `image_rights`), version, player optionnel, accepted_at) |

### 4.16 Relations principales

```
User 1──n Assignment n──1 Role n──n Permission
  │            └─ périmètre : Section / Category / Season
  ├─ n PlayerRequest ──(acceptée)──► Player
  ├─ 0..1 Player 1──n PlayerSeason n──1 Season
  │                        └─ n──1 Category n──1 Section
  ├─ n ParentLink n──1 Player
  ├─ n Device
  ├─ n Participant n──1 Conversation (Section + Category + Season) 1──n Message
  ├─ n Ticket / SeasonPass / Order / Donation ──1 Payment ──n LedgerEntry
  └─ n PointsEntry

Conversation(group) 1──n Session 1──n Attendance n──1 Player
Fixture 1──n TicketProduct 1──n Ticket ; Fixture 1──n Video ; Fixture 0..1 MotmPoll
```

### 4.17 Saisons et changement de saison

**Principe : on ne supprime rien, on clôture.**

```
EN PRÉPARATION  ──►  EN COURS  ──►  CLÔTURÉE (lecture seule, consultable à vie)
 (l'été, pendant      (une seule
  que l'ancienne       à la fois)
  tourne encore)
```

Par défaut, l'app affiche la saison en cours. Un sélecteur « Saison 2026-27 ▾ » permet de consulter les précédentes.

**Trois familles de données :**

| Famille | Contenu | À la bascule |
|---|---|---|
| **Permanentes** | Comptes, codes membres, appareils, préférences · identité du joueur et ID `EMM-FB-0217` · liens parents · sections, catégories, rôles, permissions · partenaires, Mémoire, photos | Rien ne change |
| **Recopiées sous forme de proposition** | Inscriptions des joueurs (`PlayerSeason`, catégorie proposée selon l'âge) · affectations des coachs · formules d'abonnement · compétitions | L'admin vérifie, corrige, puis valide |
| **Restent dans l'ancienne saison** | Groupes et messages · séances, présences, évaluations · matchs, scores, votes · billets, abonnements, journal financier | Archivées en lecture seule |

**Assistant « Nouvelle saison » (admin) :**

| Étape | Ce qui se passe | Rôle de l'admin |
|---|---|---|
| 1. Créer | Saison 2027-28, dates, état `preparing` | Saisir les dates |
| 2. Joueurs | Pour chaque joueur inscrit : **reste**, **monte de catégorie** ou **quitte la tranche d'âge**, calculé avec `age_min` / `age_max` | Confirmer en masse, puis traiter les cas particuliers |
| 3. Staff | Les coachs sont proposés sur les mêmes catégories | Reconduire, changer ou retirer |
| 4. Abonnements et compétitions | Copie des formules et des compétitions | Ajuster les prix et les divisions |
| 5. Bascule | La nouvelle saison passe `current`, l'ancienne `closed`. Ses groupes passent en `archived` | Un bouton avec confirmation · notification possible à tous |
| 6. Nouveaux groupes | Chaque coach crée ses groupes de la nouvelle saison (« ajouter toute la catégorie ») | — |

Chaque étape affiche un résumé (« 142 joueurs reconduits, 38 montent de catégorie, 12 quittent »). Rien ne se fait en silence, et tout est inscrit dans le journal d'audit.

---

## 5. Utilisateurs, rôles, permissions, fonctionnalités

### 5.1 Les 4 couches

1. **User** : *qui est la personne* (identité, e-mail vérifié, mot de passe).
2. **Role** : *quel est son rôle* au club. Une personne peut en avoir plusieurs : un coach peut aussi être parent.
3. **Permission + périmètre** : *ce qu'elle a le droit de faire, et sur quoi* (section, catégorie, saison).
4. **Feature** : *quels modules de l'app sont allumés*, pour tous ou pour certains rôles.

### 5.2 Rôles prévus

| Rôle | Comment on l'obtient | Périmètre habituel |
|---|---|---|
| `supporter` | Inscription libre (tout compte l'a) | Club entier |
| `joueur` | Ajouté par son coach dans le groupe de sa catégorie (§6.3). Calculé à partir de `PlayerSeason`, pas une affectation | Sa catégorie |
| `parent` | Demande faite pour son enfant, acceptée (§6.3) | Ses enfants |
| `coach` | Attribué par l'admin à un compte existant | Section + catégorie |
| `staff` | Attribué par l'admin à un compte existant | Section + catégories |
| `responsable` | Attribué par l'admin à un compte existant | Section entière |
| `comite` | Attribué par l'admin à un compte existant | Club entier |
| `directeur` | Attribué par le super-admin uniquement | Club entier |
| `admin` | Attribué par le super-admin ou le directeur. **Il peut y avoir plusieurs admins, chacun avec ses propres permissions** (rôles d'admin créés au §5.8) | Club entier |
| `emm_tv` | Attribué par l'admin à un compte existant | Club entier |
| `emm_store` | Attribué par l'admin à un compte existant | Club entier |
| `controleur` | Attribué par l'admin à un compte existant | Matchs (scan des billets) |

**Tout le monde est d'abord supporter.** Le staff et l'équipe admin sont des comptes supporters à qui on a donné un rôle. Quand on retire le rôle, la personne redevient simple supporter, sans perdre son compte.

`super-admin` correspond au compte technique Django (`is_superuser`), réservé au prestataire et au directeur. Ces 12 rôles sont les **rôles système**, livrés avec l'app. L'admin peut en **créer d'autres librement** (§5.8), par exemple `photographe`, `médecin`, `intendant` ou `community_manager`.

### 5.3 Catalogue des permissions (première version)

Chaque permission est rattachée à **une fonctionnalité** (`Feature`). L'écran de création d'un rôle les affiche donc groupées par fonctionnalité, et une permission est inactive tant que sa fonctionnalité est éteinte.

| Fonctionnalité | Permissions |
|---|---|
| Comptes | `accounts.view`, `accounts.suspend`, `accounts.recover` (code de récupération au club), `roles.assign` |
| Joueurs | `players.view`, `players.edit`, `players.requests.review` (demandes restantes), `players.exits.review` (départs à confirmer) |
| Saisons | `seasons.manage` (assistant de changement de saison) |
| Planning | `sessions.manage` |
| Présences | `attendance.mark`, `attendance.view` |
| Évaluations | `evaluations.write`, `evaluations.view` |
| Messagerie | `chat.manage_group` (créer et gérer les groupes de sa catégorie, ajouter des joueurs), `chat.direct` (messages privés), `chat.moderate` (messages signalés) |
| Contenus | `news.publish`, `stories.post`, `stories.moderate`, `results.publish`, `partners.manage`, `memoire.manage` |
| EMM TV | `tv.publish`, `tv.polls.manage` |
| Billetterie | `tickets.manage`, `tickets.scan` |
| Store | `store.products.manage`, `store.orders.manage`, `store.stock.manage` |
| Fidélité et dons | `loyalty.manage`, `donations.view` |
| Finances | `finance.view`, `finance.export` |
| Notifications | `notifications.broadcast` (*sensitive*), `notifications.broadcast_all` (*protected*), `notifications.stats` |
| Système | `features.manage`, `audit.view` |

### 5.4 Droits par défaut (extrait)

| Permission | coach | staff | responsable | comite | admin | directeur | emm_tv | emm_store | controleur |
|---|---|---|---|---|---|---|---|---|---|
| `attendance.mark` | ✔ | ✔ | ✔ | | | | | | |
| `chat.manage_group` | ✔ | | ✔ | | | | | | |
| `chat.direct` | ✔ | ✔ | ✔ | | ✔ | ✔ | | | |
| `evaluations.write` | ✔ | | ✔ | | | | | | |
| `players.requests.review` | | | ✔ | | ✔ | | | | |
| `players.exits.review` | | | | | ✔ | ✔ | | | |
| `seasons.manage` | | | | | ✔ | ✔ | | | |
| `roles.assign` | | | | | ✔ | ✔ | | | |
| `news.publish` | | | | ✔ | ✔ | ✔ | ✔ | | |
| `stories.moderate` | | | | | ✔ | | ✔ | | |
| `tv.publish` | | | | | | | ✔ | | |
| `store.orders.manage` | | | | | | | | ✔ | |
| `tickets.scan` | | | | | | | | | ✔ |
| `finance.view` | | | | | | ✔ | | | |
| `audit.view` | | | | | | ✔ | | | |

Les interrupteurs de l'écran 26 créent des `AssignmentOverride` (droit ajouté ou retiré) pour **une personne donnée**, sans modifier le rôle.

### 5.5 Vérifier une permission

```python
# apps/access/services.py
def has_perm(user, code: str, *, section=None, category=None) -> bool:
    """
    1. Affectations actives de l'utilisateur (dates valides, saison courante ou permanentes).
    2. Pour chacune : droits du rôle + ajouts − retraits.
    3. Le périmètre doit couvrir l'objet :
       section vide = toutes les sections ; catégorie vide = toute la section.
    """
```

- Côté DRF, une classe de permission : `permission_classes = [Scoped("attendance.mark")]`. Elle lit `section` et `category` sur l'objet visé grâce à une méthode `get_scope()`.
- Les listes sont **filtrées par périmètre** : `scoped(qs, user, "players.view")`. Un coach des Minimes ne reçoit jamais la liste des Cadets.
- Le résultat est mis en cache par utilisateur dans Redis, et le cache est vidé quand une affectation change.

### 5.6 Les « capacités » envoyées à l'app

À la connexion et au démarrage, l'app appelle `GET /api/v1/me/capabilities/` :

```json
{
  "user": { "id": "…", "first_name": "Karim", "language": "ar-TN", "gender": "M" },
  "roles": [
    { "role": "coach",  "section": "FB", "category": "U13" },
    { "role": "parent", "children": ["EMM-FB-0412"] }
  ],
  "permissions": {
    "attendance.mark": [{ "section": "FB", "category": "U13" }],
    "chat.manage_group": [{ "section": "FB", "category": "U13" }]
  },
  "features": ["news", "emmtv", "tickets", "chat", "loyalty"],
  "min_app_version": "1.0.0"
}
```

L'app s'en sert **uniquement pour l'affichage** : onglets, boutons, écrans. **Le serveur revérifie chaque action.** Masquer un bouton n'est jamais une sécurité.

### 5.7 Fonctionnalités (feature flags)

Codes prévus : `news`, `stories`, `emmtv`, `tickets`, `passes`, `store`, `loyalty`, `donations`, `memoire`, `partners`, `chat`.

- On peut couper un module depuis l'admin, par exemple le Store tant que le stock n'est pas prêt : l'onglet disparaît sans mise à jour de l'app.
- Côté API, le décorateur `@feature_required("store")` renvoie une erreur 404 si le module est éteint.
- `min_app_version` permet d'obliger les utilisateurs à mettre à jour.

### 5.8 L'admin crée ses propres rôles

L'admin a un écran **Rôles** (dans l'app et dans l'admin Django) :

```
Nouveau rôle
 ├─ Nom (fr) : Photographe      Nom (darija) : مصوّر
 ├─ Portée : ○ Club entier  ● Par section  ○ Par catégorie
 └─ Permissions, groupées par fonctionnalité :
      Actualités ......... [✔] Publier une actualité   [ ] Publier un résultat
      Stories ............ [✔] Poster une story        [ ] Valider les stories
      EMM TV ............. [ ] Publier une vidéo       [ ] Gérer les votes
      Présences .......... [ ] Faire l'appel
      Finances ........... 🔒 réservé au directeur
```

Une fois créé, le rôle apparaît dans l'écran 26 (Nouveau compte) comme les rôles système.

**Ce que l'admin peut faire :**
- Créer, renommer et désactiver ses rôles.
- Choisir les permissions de ses rôles parmi le catalogue (§5.3).
- Modifier les permissions par défaut des rôles système, sauf les permissions protégées.

**Garde-fous :**

| Règle | Pourquoi |
|---|---|
| L'admin **ne peut pas inventer une permission**, seulement combiner celles du catalogue | Une permission n'a d'effet que si le code la vérifie. Une nouvelle permission = un développement |
| Niveau `protected` (`finance.view`, `finance.export`, `audit.view`, `roles.assign`, `features.manage`) : **impossible à donner** pour l'admin | Seuls le directeur ou le super-admin les attribuent |
| Niveau `sensitive` (`players.requests.review`, `players.exits.review`, `accounts.suspend`, `evaluations.view`, `chat.moderate`…) : possible, avec **une confirmation** et une ligne dans le journal d'audit | Accès aux données des mineurs ou action sur les comptes |
| **Pas d'escalade** : on ne peut pas donner une permission qu'on n'a pas soi-même | Empêche un admin de se fabriquer un rôle plus puissant que le sien |
| Un rôle système ne se supprime pas. Un rôle utilisé par des comptes ne se supprime pas non plus : on le **désactive** | Pas de compte qui perd ses droits par accident |
| Chaque modification de rôle est historisée (`RoleChangeLog`), avec un retour arrière possible | Traçabilité |
| Modifier un rôle **s'applique immédiatement** à tous ses titulaires (cache vidé, capacités renvoyées à l'app) | Pas besoin de se reconnecter |

Endpoints : `GET/POST admin/roles/` · `PATCH admin/roles/{id}/` · `POST admin/roles/{id}/deactivate/` · `GET admin/roles/{id}/history/` · `GET admin/permissions/?grouped=feature`.

---

## 6. Authentification et sécurité

### 6.1 Inscription d'un supporter

> **Aucun frais de SMS en V1**, et **ni l'e-mail ni le téléphone ne sont obligatoires** pour créer un compte.

**Trois façons de s'inscrire :**

| Moyen | Ce qu'on demande | Coût |
|---|---|---|
| **Continuer avec Google** | Rien à taper (nom et e-mail fournis par Google) | Gratuit |
| **Continuer avec Apple** (obligatoire sur iPhone dès qu'on propose Google) | Rien à taper | Gratuit |
| **Formulaire** | Vrai prénom, vrai nom, genre, date de naissance, mot de passe, CGU. **On ne choisit pas de nom d'utilisateur** | Gratuit |

**Écran d'inscription (formulaire) :**

```
Prénom *  (ton vrai prénom)   Ahmed
Nom *     (ton vrai nom)      Ben Ali
Genre * · Date de naissance *
Mot de passe *                ••••••••

┌───────────────────────────────────────────────────────────┐
│ ⚠ Facultatif, mais indispensable pour récupérer ton       │
│   compte si tu oublies ton mot de passe.                  │
│   Ajoute au moins l'un des deux.                          │
└───────────────────────────────────────────────────────────┘
E-mail                     (facultatif)
Téléphone                  (facultatif)
```

**Vrais noms uniquement :**
- Prénom et nom obligatoires, 2 caractères au minimum, **lettres seulement** (latines ou arabes), espaces, tirets et apostrophes acceptés. Les chiffres, emojis et pseudos du genre « Makarem1928 » sont refusés.
- Mise en forme automatique : « ahmed BEN ALI » devient « Ahmed Ben Ali ».
- Le contrôle final est humain : le coach reconnaît ses joueurs quand il ajoute leur code (nom + photo affichés).

**Identifiant de connexion généré automatiquement :**
- Formé à partir du prénom et du nom, en lettres latines minuscules : `ahmed.benali`. S'il est déjà pris : `ahmed.benali2`, `ahmed.benali3`…
- Un nom écrit en lettres arabes est converti en lettres latines, de façon **approximative** puisque les voyelles courtes ne s'écrivent pas en arabe (`أحمد بن علي` → `ahmd.bnali`). L'identifiant reste affiché dans le profil.
- À la fin de l'inscription, un écran l'affiche en grand : « Ton identifiant de connexion : **ahmed.benali** ». Il est aussi visible à tout moment dans le profil.
- On peut aussi se connecter avec son e-mail ou son téléphone s'ils sont renseignés. Avec l'empreinte ou Face ID, on a rarement besoin de le retaper.

**Deux codes différents, chacun son usage :**

| | Exemple | Sert à | Où le trouver |
|---|---|---|---|
| Identifiant de connexion | `ahmed.benali` | Se connecter | Écran de fin d'inscription, profil |
| ID membre | `M-482137` | **Le donner au coach** | Profil (« Mon ID »), avec un QR à scanner |

- Le compte est **actif tout de suite**, sans attendre de code.
- Si un e-mail est donné, un code de vérification lui est envoyé (gratuit). Le compte fonctionne même si on ne le vérifie pas tout de suite.
- Le téléphone est enregistré **non vérifié** tant que les SMS ne sont pas activés.
- Tant qu'aucun e-mail ni téléphone n'est renseigné, un **rappel discret** s'affiche dans le profil : « Ajoute un e-mail ou un numéro pour ne jamais perdre ton compte ».

#### 6.1.1 Connexion

Avec Google / Apple, ou avec un identifiant + mot de passe. L'identifiant peut être **l'identifiant généré (`ahmed.benali`), l'e-mail vérifié ou le téléphone**. Ensuite, l'empreinte ou Face ID déverrouillent l'app (§6.5).

#### 6.1.2 Mot de passe oublié

| Situation | Récupération |
|---|---|
| Compte Google / Apple | Pas de mot de passe à oublier |
| E-mail renseigné | Code envoyé par e-mail (gratuit) |
| Téléphone renseigné | Code par SMS **quand les SMS seront activés**. En attendant, récupération au club |
| Ni l'un ni l'autre | **Au club, en personne** : un admin vérifie l'identité, génère un `RecoveryCode` à usage unique valable 15 min et le donne à la personne, qui choisit **elle-même** son nouveau mot de passe. L'admin ne le connaît jamais. Action inscrite dans le journal d'audit |

#### 6.1.3 SMS : prêt mais éteint

- L'envoi de SMS passe par un **adaptateur interchangeable** (comme le paiement, §7), réglé sur « aucun » au lancement.
- Le jour où le club accepte les frais : on choisit un fournisseur et on l'active **par configuration**. Les comptes existants sont invités à vérifier leur numéro. **Aucune modification de la base.**

### 6.2 Demande d'être joueur

À l'inscription (ou plus tard depuis le profil) :

```
[ ] Je suis joueur du club            → PlayerRequest(for_self=vrai), avec la section et la date de naissance
[ ] Mon enfant est joueur du club     → PlayerRequest(for_self=faux) pour chaque enfant :
                                        prénom, nom, date de naissance, section, lien de parenté
                                        → un profil enfant est créé dans le compte du parent,
                                          avec SON propre code M-… à donner au coach
```

Un parent peut gérer **plusieurs enfants** depuis son compte. Un enfant sans téléphone n'a pas besoin de compte.

### 6.3 Devenir joueur : le coach ajoute le code dans son groupe

```
1. Le coach demande à ses joueurs leur code M-… (ou le scanne en QR)
2. Il l'ajoute dans le groupe de sa catégorie → l'app affiche nom + photo → il confirme
3. Si le code a une demande en attente :
     → Player créé (ID EMM-FB-0217) + PlayerSeason(saison en cours, catégorie DU COACH)
     → demande acceptée (decided_via = coach_group)
     → si c'est un enfant : ParentLink approuvé, le parent entre dans le groupe avec lui
     → notification « Bienvenue dans l'équipe U13 »
4. Sans demande en attente → le supporter reçoit « Le coach U13 veut t'ajouter comme joueur. Accepter ? »
     → Accepter : même résultat qu'au point 3 · Refuser : rien ne change
     → une faute de frappe ne transforme donc jamais un inconnu en joueur sans son accord
```

- **La catégorie est celle du coach qui ajoute.** L'admin peut la corriger ensuite.
- **Demandes restantes** : l'admin (`players.requests.review`) voit les demandes encore en attente. Il vérifie avec le coach : si c'est un oubli, il ajoute le joueur au groupe, sinon il refuse la demande.
- **Départ** : si le coach retire un joueur du groupe de sa catégorie, l'admin confirme le départ ou contacte le coach (§4.6.1).

### 6.4 Comptes du staff et de l'équipe admin

```
La personne crée d'abord son compte supporter (comme tout le monde)
 → l'admin la cherche par son code M-… ou son e-mail
 → lui attribue un rôle (coach, adjoint, photographe…) + périmètre (section, catégorie, saison)
 → Assignment créée → la personne reçoit une notification, ses nouveaux écrans apparaissent
```

Retirer le rôle (démission, fin de saison) : l'`Assignment` est terminée, la personne redevient supporter et perd immédiatement les accès liés au rôle (§4.6.2).

**L'admin ne peut jamais** choisir un mot de passe, se connecter à la place de quelqu'un, ni lire ses messages privés. Il peut attribuer ou retirer un rôle et suspendre un compte. Chaque action est inscrite dans le journal d'audit.

### 6.5 Connexion

```
identifiant (nom d'utilisateur, e-mail ou téléphone) + mot de passe, ou Google / Apple
 → appareil inconnu : code par e-mail si un e-mail vérifié existe (POST /auth/2fa/), sinon alerte dans l'app sur les autres appareils
 → JWT : access de 15 min + refresh de 30 jours, avec rotation, lié à un Device
 → l'app range le refresh dans flutter_secure_storage
 → ouvertures suivantes : Face ID / empreinte (local_auth) déverrouillent le refresh LOCALEMENT
```

La biométrie **ne passe jamais par le serveur** : elle ouvre seulement le coffre du téléphone.

### 6.6 Protections

| Menace | Protection |
|---|---|
| Deviner un mot de passe | Blocage de 15 min après 3 échecs + alerte (e-mail s'il existe, notification dans l'app) · limitation du nombre de requêtes (throttling DRF) |
| Récupération au club détournée | `RecoveryCode` réservé aux admins qui ont `accounts.recover` (*sensitive*), à usage unique, 15 min, inscrit au journal d'audit |
| Téléphone perdu | Écran « Appareils » → révocation, et le refresh est placé en liste noire |
| Jeton volé | Access court (15 min) · rotation des refresh · réutilisation détectée = tous les jetons de la session révoqués |
| Données sensibles | HTTPS partout · champs chiffrés (Fernet) pour le médical et les téléphones des mineurs · bucket R2 **privé** pour les photos de joueurs et documents (URL signées de 5 min) |
| Abus d'un administrateur | Journal d'audit · aucun accès aux comptes ni aux messages privés |
| Faux paiement | Webhook vérifié par signature + interrogation du statut chez le prestataire (§7) |

### 6.7 Obligations des stores et de la loi

- **Suppression de compte depuis l'app** (exigée par Apple) : le compte est anonymisé. On garde uniquement les écritures financières, qui sont une obligation légale.
- **Consentements** : CGU versionnées, autorisation parentale, droit à l'image des mineurs.
- **INPDP** (loi tunisienne 2004-63) : déclaration du traitement. Les serveurs étant dans l'UE, le transfert est à mentionner.

### 6.8 Ce qui est en place dès la V1, et ce qui est à régler plus tard

> Choix du 28/11/2026 : **ne pas complexifier la V1**. On démarre avec une base de sécurité solide et des réglages par défaut simples. Les points ci-dessous seront décidés plus tard. Aucun ne demande de refaire la base de données : ils s'ajoutent.

**En place dès la V1 (le minimum indispensable) :**
- Mots de passe enregistrés sous forme d'empreinte **Argon2**, jamais en clair. Règles : 8 caractères au minimum, refus des mots de passe trop courants.
- Blocage temporaire après plusieurs échecs, et limite du nombre de tentatives par minute.
- Tokens JWT : **access de 15 min, refresh de 30 jours**, avec rotation et liste noire (`djangorestframework-simplejwt`, pas de système maison).
- Refresh rangé dans le coffre-fort du téléphone (Keychain / Keystore).
- « Mes appareils » et déconnexion à distance.
- Droits revérifiés par le serveur à chaque demande. Retirer un rôle a un effet immédiat.
- Jetons Google / Apple vérifiés par notre serveur.
- HTTPS partout, secrets hors de Git, journal d'audit des actions d'administration.
- Face ID / empreinte **proposés, facultatifs**.

**À régler plus tard :**

| # | Sujet | Proposition à discuter |
|---|---|---|
| S1 | **Double authentification des comptes sensibles** (admin, directeur, finances) | Code d'une application d'authentification (Google / Microsoft Authenticator), gratuit et sans SMS. Obligatoire pour ces rôles ? **Fortement recommandé avant de confier l'app au club** |
| S2 | **Durée des tokens** | 15 min / 30 jours au départ. Passer le refresh à 60 jours pour les supporters ? |
| S3 | **Face ID / empreinte obligatoires** pour le staff et les admins | Pour qu'un téléphone prêté n'ouvre pas les données des joueurs |
| S4 | **Vérification par SMS** | Voir §6.1.3 et le point 15 du §14 (frais à discuter avec le club) |
| S5 | **Alerte de connexion sur un nouvel appareil** | Notification dans l'app sur les autres appareils, ou e-mail si un e-mail est renseigné |

---

## 7. Paiement interchangeable

### 7.1 Principe

Le code métier (billets, store, dons) ne connaît **jamais** le nom du prestataire. Il passe par une interface commune.

```python
# apps/payments/gateways/base.py
class PaymentGateway(ABC):
    code: str

    @abstractmethod
    def create_checkout(self, payment: Payment, return_url: str) -> CheckoutResult: ...
    @abstractmethod
    def parse_webhook(self, request) -> WebhookEvent: ...      # vérifie la signature
    @abstractmethod
    def fetch_status(self, payment: Payment) -> PaymentStatus: ...
    @abstractmethod
    def refund(self, payment: Payment, amount: int) -> RefundResult: ...

# apps/payments/gateways/__init__.py
REGISTRY = {"konnect": KonnectGateway, "flouci": FlouciGateway,
            "clictopay": ClicToPayGateway, "cash": CashGateway}

def get_gateway(code=None) -> PaymentGateway:
    cfg = ProviderConfig.objects.get(code=code) if code else ProviderConfig.default()
    return REGISTRY[cfg.code](cfg)
```

Tout ce qui se paie implémente le protocole **Payable** :

```python
class Payable(Protocol):
    def get_amount(self) -> int: ...       # en millimes
    def get_description(self) -> str: ...
    def on_paid(self, payment): ...         # émettre le billet, ajouter les points, écrire dans le journal
    def on_failed(self, payment): ...       # libérer le stock ou la place
```

### 7.2 Déroulement d'un paiement

```
1. App          POST /payments/checkout/ {payable_type, payable_id, idempotency_key}
2. Django       Payment(status=created) → gateway.create_checkout() → checkout_url
3. App          ouvre la page de paiement du prestataire (navigateur intégré)
4. Prestataire  → webhook POST /payments/webhooks/{provider}/
5. Django       vérifie la signature + fetch_status() → Payment(status=succeeded)
                → payable.on_paid() dans une transaction :
                  billet émis · points ajoutés · lignes du journal financier (vente + commission)
6. Django       push « Votre billet est prêt »
7. App          revient par lien profond (emm://payment/result), relit le statut sur le serveur
```

- On ne fait **jamais confiance** au retour de l'app : seul le webhook vérifié, ou `fetch_status`, valide un paiement.
- La **clé d'idempotence** empêche qu'un double clic donne un double paiement.
- Les paiements restés en attente expirent au bout de 30 min, et la place ou le stock est libéré.
- Une **tâche Celery chaque nuit** rapproche nos paiements de ceux du prestataire.

### 7.3 Changer de prestataire

1. Écrire `apps/payments/gateways/nouveau.py` (4 méthodes).
2. L'ajouter au `REGISTRY`.
3. Dans l'admin : `ProviderConfig` → saisir les identifiants → *par défaut*.

Aucune modification dans les billets, le store, les dons ni l'app mobile.

---

## 8. Espace finances du directeur

Accessible uniquement avec la permission `finance.view` (rôle `directeur`). Chaque consultation est inscrite dans le journal d'audit.

| Indicateur | Détail |
|---|---|
| Recettes brutes | Par source (billets, abonnements, store, dons), par période, saison, section, match |
| Commissions retenues | Prises par le prestataire de paiement, ligne par ligne |
| Net | Brut − commissions − remboursements |
| Versements | Ce que le prestataire a réellement versé sur le compte du club, et ce qui reste à recevoir |
| Détail par match | Billets vendus, recette, taux de remplissage, scans à l'entrée |
| Export | Excel / PDF (`finance.export`), généré par Celery |

Endpoints : `GET /finance/summary/?from=&to=&section=`, `GET /finance/by-source/`, `GET /finance/fixtures/{id}/`, `GET /finance/payouts/`, `POST /finance/exports/`.

---

## 8 bis. Notifications : le cœur d'EMM Mobile

> **Mission d'EMM Mobile : relier tous les Mahdois et Mahdoises au club, et les prévenir de tout ce qui compte pour eux.** Les notifications sont donc un module central, pas un détail technique.

### 8 bis.1 Deux façons d'envoyer

| Type | Exemples | Comment ça part |
|---|---|---|
| **Personnelle**, pour une personne précise | Absence de ton enfant, ton billet est prêt, nouveau message, compte parent validé, convocation | Jetons FCM des appareils de la personne, plus une copie dans sa boîte de notifications de l'app |
| **Diffusion**, pour une audience | But d'EMM, direct qui commence, billetterie ouverte, nouvelle actualité, nouveau maillot au Store | **Topics FCM** : un seul appel au serveur Firebase, qui distribue à des dizaines de milliers de téléphones. Gratuit, et ça ne charge pas notre serveur |

### 8 bis.2 Audiences (topics)

Chaque utilisateur est abonné automatiquement selon son profil, et peut ajuster lui-même ses abonnements :

| Topic | Qui |
|---|---|
| `all` | Tout le monde |
| `section_fb`, `section_hb` | Supporters du football, du handball (choix à l'inscription, modifiable) |
| `matches_fb`, `matches_hb` | Alertes de match : rappels, coup d'envoi, buts, résultat |
| `emmtv_live` | Début des directs EMM TV |
| `store`, `tickets` | Nouveautés de la boutique, ouverture de la billetterie |
| `category_{code}` | Joueurs et staff d'une catégorie |
| `parents_{category}` | Parents vérifiés d'une catégorie |
| `pass_holders` | Abonnés saison |
| `{lang}` | Chaque topic existe en `_fr` et en `_ar` : chacun reçoit dans **sa** langue |

### 8 bis.3 Catalogue des notifications (V1)

| Famille (canal Android) | Notifications | Déclenchement |
|---|---|---|
| **Matchs** | Rappel la veille et 1 h avant · coup d'envoi · **but EMM** · mi-temps · résultat final · vote homme du match ouvert | Automatique, quand le score est mis à jour |
| **EMM TV** | 🔴 Direct qui commence · nouveau replay · nouveau podcast | Automatique (studio EMM TV) |
| **Club** | Actualité importante · communiqué officiel · nouvelle story | Au choix de l'auteur (case « notifier ») |
| **Billetterie et Store** | Ouverture des ventes · billet prêt · commande expédiée ou prête · rappel avant le match avec le QR | Automatique |
| **Famille** (parents) | Absence ou retard de l'enfant · message important du coach (convocation) · changement de planning · nouvelle évaluation · message du coach | Automatique |
| **Équipe** (joueurs, staff) | Message important (convocation), prioritaire et relancé s'il n'est pas lu · planning modifié · nouveau message dans un groupe | Automatique |
| **Messages** | Nouveau message privé ou de groupe (si l'utilisateur n'est pas dans la conversation) | Automatique |
| **Compte** | Code de connexion, nouvel appareil, compte validé, points Makarem Fans gagnés | Automatique |

Chaque famille est un **canal de notification Android** et une catégorie iOS : l'utilisateur peut couper « Club » sans perdre « Famille ».

### 8 bis.4 Campagnes envoyées par le club

Écran **Notifier** (permission `notifications.broadcast`, niveau *sensitive*) :

```
Titre (fr) ……………  Titre (darija) ……………
Texte (fr) ……………  Texte (darija) ……………
Image (optionnelle) · Lien vers : une actualité / un match / le Store / un billet…
Audience : [Tous] [Football] [Handball] [Parents U13] [Abonnés saison] …   → environ 4 820 personnes
Envoi : ● maintenant  ○ programmé le …
[Aperçu sur téléphone]   [Envoyer]
```

**Garde-fous contre le spam.** Trop de notifications, et les gens désinstallent l'app :
- Au maximum **3 diffusions générales par jour** (réglable). Les notifications personnelles et les alertes de match ne comptent pas.
- **Heures calmes** de 23 h à 7 h : les diffusions programmées attendent le matin. Les buts et les directs sont toujours envoyés.
- Une diffusion à `all` demande la permission `notifications.broadcast_all` (*protected*).
- Chaque campagne est inscrite dans le journal d'audit.

### 8 bis.5 Statistiques

Pour chaque campagne : nombre de destinataires, envois réussis et **taux d'ouverture** (l'app signale l'ouverture via le lien profond). Pour le club, c'est aussi un argument auprès des **sponsors** (« votre offre a été vue par 3 200 supporters »).

### 8 bis.6 Modèles

| Modèle | Champs principaux |
|---|---|
| **NotificationType** | code (`match.goal`…), family, default_enabled, can_disable, template_fr, template_ar |
| **Topic** | code, name_fr, name_ar, is_auto (abonnement automatique selon le profil), user_can_toggle |
| **Subscription** | user, topic |
| **NotificationPreference** | user, family, push_enabled, quiet_hours (optionnel) |
| **Campaign** | title_fr/ar, body_fr/ar, image, deep_link, topics, scheduled_at, sent_at, created_by, status |
| **Notification** | user, type, campaign (optionnel), title, body, deep_link, data JSON, read_at, opened_at : la boîte de notifications de l'app |
| **DeliveryStat** | campaign, targeted, sent, failed, opened |

### 8 bis.7 Fiabilité

- **File Celery dédiée** `push`, prioritaire, avec une nouvelle tentative en cas d'échec. Un but ne doit pas attendre derrière un export Excel.
- Envoi par lots (FCM accepte 500 appareils par appel), et les jetons invalides sont supprimés automatiquement.
- Une alerte de match part en **moins de 10 secondes** après la mise à jour du score.
- Une **boîte de notifications** dans l'app garde l'historique, même si le push a été manqué ou balayé.

### 8 bis.8 Côté app : obtenir l'autorisation

Sur iPhone (et sur Android 13 et plus), l'utilisateur doit **accepter** les notifications. **S'il refuse au premier lancement, c'est presque définitif.** Donc :
- Pas de demande système dès l'ouverture.
- D'abord un **écran d'explication** EMM (« Sois prévenu à chaque but, à chaque direct, à chaque absence de ton enfant »), avec le choix des familles.
- Ensuite seulement, la demande système.
- Si l'utilisateur a refusé, un bandeau discret dans le profil le renvoie vers les réglages du téléphone.

---

## 9. Application Flutter

### 9.1 Structure

```
mobile/lib/
├── main.dart
├── app/
│   ├── router.dart           go_router, gardes selon les capacités
│   ├── theme.dart            charte EMM (navy #081631, or #D4A045…)
│   └── l10n/                 app_fr.arb, app_ar.arb (darija en lettres arabes)
├── core/
│   ├── api/                  client généré depuis OpenAPI + intercepteurs (JWT, langue)
│   ├── auth/                 session, refresh, biométrie, coffre sécurisé
│   ├── push/                 FCM, liens profonds depuis les notifications
│   ├── storage/              drift (billets hors connexion)
│   └── widgets/              composants de la maquette (cartes, tab bar flottante…)
└── features/
    ├── onboarding/  auth/  home/  news/  stories/  emmtv/
    ├── tickets/  scanner/  store/  loyalty/  donations/  memoire/  partners/
    ├── player/  parent/  coach/  attendance/  planning/  chat/
    ├── admin/  finance/  notifications/  settings/
    └── (chaque feature : data/ · domain/ · presentation/)
```

### 9.2 Points clés

- **Navigation par rôle** : la barre d'onglets se construit à partir de `/me/capabilities` (supporter : Accueil, EMM TV, Store, Profil · coach : Accueil, Groupes, Planning, Présences · admin : Tableau, Comptes, Validations, Publier).
- **Langues** : `fr` et `ar` (darija). En darija, l'écran passe instantanément de droite à gauche, et l'API reçoit `Accept-Language: ar-TN`.
- **Hors connexion** : billets et abonnements enregistrés localement. Le reste se met en cache avec une vérification de fraîcheur.
- **Notifications** : chaque push contient un lien profond (`emm://tickets/{id}`, `emm://chat/{id}`, `emm://attendance/{session}`).
- **Mode contrôleur** : l'écran de scan est visible uniquement avec `tickets.scan`. Il télécharge la liste des billets du match avant l'ouverture des portes.

---

## 10. API

### 10.1 Conventions

- Préfixe `/api/v1/`, JSON, dates ISO 8601 avec fuseau, montants en millimes.
- Pagination par curseur pour les fils (actualités, messages), par numéro de page pour les listes d'administration.
- Format d'erreur unique : `{"code": "ticket_sold_out", "message": "…", "fields": {…}}`. Le message est traduit selon `Accept-Language`.
- Schéma OpenAPI sur `/api/schema/`, à partir duquel on génère le client Flutter.

### 10.2 Endpoints (première version)

| Domaine | Endpoints |
|---|---|
| Auth | `POST auth/register/` · `auth/social/{google|apple}/` · `auth/verify/` (e-mail, plus tard SMS) · `auth/recovery/` (code donné au club) · `auth/login/` · `auth/2fa/` · `auth/refresh/` · `auth/logout/` · `auth/password/reset/` · `auth/password/reset/confirm/` |
| Moi | `GET me/` · `PATCH me/` · `GET me/capabilities/` · `GET me/devices/` · `DELETE me/devices/{id}/` · `DELETE me/` (suppression du compte) · `GET/PATCH me/notification-preferences/` |
| Admin comptes | `GET admin/users/?code=` · `POST admin/users/{id}/suspend/` · `GET/POST/PATCH admin/assignments/` (attribuer ou retirer un rôle) · `GET admin/player-requests/?status=pending` · `POST admin/player-requests/{id}/accept/` · `…/reject/` · `GET admin/player-exits/` · `POST admin/player-exits/{id}/confirm/` · `…/restore/` |
| Club | `GET seasons/` · `sections/` · `categories/` · assistant : `POST admin/seasons/` · `GET admin/seasons/{id}/rollover/preview/` · `POST admin/seasons/{id}/rollover/` · `POST admin/seasons/{id}/activate/` |
| Joueurs | `GET players/` (filtré par périmètre) · `GET players/{player_id}/` · `POST player-requests/` (pour soi ou pour un enfant) · `GET me/player-requests/` · `GET me/children/` · `GET members/lookup/?code=M-482137` (nom + photo avant l'ajout) |
| Entraînement | `GET/POST sessions/?week=` · `GET/PUT sessions/{id}/attendance/` (envoi de toute la feuille) · `POST absence-notices/` · `GET/POST evaluations/` |
| Messagerie | `GET conversations/` · `POST conversations/` (groupe ou privé) · `POST conversations/{id}/members/` (ajout par code, ou `{"whole_category": true}`) · `DELETE conversations/{id}/members/{user}/` · `GET conversations/{id}/messages/` · `POST …/messages/` (avec `is_important`) · `POST …/read/` · `GET messages/{id}/reads/` (qui a vu) · `POST messages/{id}/remind/` (relancer) · `POST messages/{id}/report/` · `POST conversations/{id}/screenshot/` · WS `ws/chat/` |
| Contenus | `GET posts/` · `POST posts/` · `GET stories/` · `POST stories/` · `POST stories/{id}/moderate/` · `GET partners/` · `GET memoire/` |
| Matchs | `GET fixtures/?section=&status=` · `PATCH fixtures/{id}/score/` |
| EMM TV | `GET videos/` · `POST videos/` · `GET polls/{id}/` · `POST polls/{id}/vote/` |
| Billetterie | `GET ticket-products/?fixture=` · `GET pass-plans/` · `GET me/tickets/` · `GET me/passes/` · `GET scanner/fixtures/{id}/bundle/` · `POST scanner/scans/` (envoi groupé) |
| Store | `GET products/` · `GET products/{id}/` · `POST orders/` · `GET me/orders/` · `PATCH admin/orders/{id}/status/` · `POST admin/stock-movements/` |
| Paiements | `POST payments/checkout/` · `GET payments/{id}/` · `POST payments/webhooks/{provider}/` |
| Fidélité | `GET me/points/` · `GET rewards/` · `POST rewards/{id}/redeem/` |
| Dons | `GET campaigns/` · `POST donations/` |
| Médias | `POST media/upload-url/` (URL présignée vers R2) · `POST media/{id}/complete/` |
| Notifications | `GET notifications/` · `POST notifications/read-all/` |
| Finances | voir §8 |
| Système | `GET app/config/` (version minimale, modules actifs, liens) |

### 10.3 WebSocket (chat)

- Connexion : `wss://api…/ws/chat/?token=<access>`.
- Événements reçus : `message.new`, `message.edited`, `message.deleted`, `conversation.read` (met à jour « Vu par »), `member.added`, `member.removed`, `conversation.frozen`, `typing`.
- L'envoi d'un message passe par **REST** (fiable, avec un vrai statut de réponse), et le WebSocket sert seulement à diffuser. Un participant hors ligne reçoit un push FCM.

---

## 11. Photos et fichiers

```
1. App     POST media/upload-url/ {kind: "story", mime: "image/jpeg"}
2. Django  vérifie les droits → MediaAsset(status=pending) → URL présignée R2 (5 min)
3. App     envoie le fichier DIRECTEMENT à R2 (le serveur Django n'est pas chargé)
4. App     POST media/{id}/complete/
5. Celery  contrôle (type, poids max) → WebP en 3 tailles (320, 800, 1600 px) → status=ready
```

| Bucket | Contenu | Accès |
|---|---|---|
| `emm-public` | Actualités, store, partenaires, mémoire, EMM TV | Public via le CDN Cloudflare (cache long) |
| `emm-private` | Photos de joueurs mineurs, documents, pièces jointes du chat | URL signées de courte durée |
| `emm-backups` | Sauvegardes de la base | Privé, durée de conservation limitée |

---

## 12. Infrastructure et déploiement

### 12.1 Au démarrage (environ 15 à 25 $/mois)

| Élément | Choix |
|---|---|
| Serveur | Hetzner VPS 4 vCPU / 8 Go (Allemagne ou Finlande) |
| Conteneurs | `caddy`, `web` (uvicorn), `worker`, `beat`, `postgres`, `redis` |
| Préproduction | Second projet Docker Compose **sur le même serveur** (`staging.…`), avec une base séparée |
| Sauvegardes | `pg_dump` chaque nuit, chiffré, vers R2 (30 jours conservés) + snapshot Hetzner hebdomadaire · **test de restauration chaque mois** |
| Surveillance | Sentry (back + mobile) · Uptime Kuma ou Better Stack (gratuit) · alertes par e-mail |
| Déploiement | GitHub Actions : tests → image Docker → GHCR → SSH `docker compose pull && up -d` → migrations |

À prévoir en plus : compte Apple (99 $/an), Google Play (25 $ une seule fois), nom de domaine (environ 10 à 15 $/an).

### 12.2 Paliers pour grandir

| Palier | Signal | Action | Code à modifier |
|---|---|---|---|
| 1 | Lancement | Un seul VPS | — |
| 2 | Serveur chargé les jours de match | VPS plus gros (quelques minutes de coupure) | Aucun |
| 3 | Plusieurs milliers d'utilisateurs actifs | PostgreSQL sur un serveur dédié ou en base gérée · 2 serveurs d'application ou plus derrière le Load Balancer Hetzner | Aucun (configuration seulement) |
| 4 | Très forte croissance | Réplica en lecture · Redis séparé · éventuellement Kubernetes | Minime |

R2 et le CDN grandissent tout seuls à chaque palier.

---

## 13. Ordre de développement

Calé sur l'offre (phases 2 et 3, 33 jours de développement). Chaque étape livre quelque chose de testable sur Android, et sur iPhone via TestFlight.

**Méthode : on code d'abord le noyau de modèles**, ceux dont tout le reste dépend et qui coûtent cher à changer une fois qu'il y a des données (modèle User personnalisé, UUID, montants en millimes, périmètre des droits, saison). On le vérifie avec des tests et l'admin Django **avant** d'écrire l'API et l'app. Ce document reste la carte complète : on ne code pas tout, mais on vérifie que chaque brique pourra porter la suite.

| # | Étape | Back-end | Mobile |
|---|---|---|---|
| 0 | **Lot 1 : noyau** | Projet Django, settings, PostgreSQL, Docker · `common` (UUID + dates) · `accounts` (User avec nom d'utilisateur + e-mail et téléphone facultatifs, code membre, SocialAccount, VerificationCode, RecoveryCode, Device) · `access` (Role, Permission, Feature, RolePermission, Assignment, AssignmentOverride) · `club` (Season, Section, Category) · `members` (PlayerRequest, Player, PlayerSeason, ParentLink, StaffProfile) · `media` (MediaAsset) · admin Django · tests des règles · données de démo | — |
| 1 | Comptes et accès | API d'inscription, codes e-mail, JWT, appareils, capacités, attribution des rôles · `audit`, `legal` · OpenAPI, CI | Projet Flutter, thème, router, fr/darija, client API · écrans 01-03 et 32-36, biométrie |
| 2 | Groupes et joueurs | `messaging` (groupes, ajout par code → joueur, départs, coach qui part) + Channels · demandes restantes côté admin | Chat, profil joueur, espace parent (plusieurs enfants) |
| 3 | Notifications et entraînement | `notifications` (FCM, message important, relances) · `training` (planning, présences) | Planning, présences, boîte de notifications |
| 4 | Changement de saison | Assistant `seasons.manage` | Écrans admin de l'assistant |
| 5 | Contenus | `content`, `matches`, `emmtv`, `media`, `memoire` | Écrans 04-05, 11-12, 28-30 |
| 6 | Billetterie et paiement | `payments` (1er prestataire + `cash`), `ticketing`, `finance` | Écrans 07-08, scanner, paiement |
| 7 | Store, fidélité, dons | `store`, `loyalty`, `donations` | Écrans 06, 09-10, 31, finances directeur |
| 8 | Stabilisation | Tests de charge (ouverture de la billetterie), sécurité, sauvegardes | Test pilote, publication |

**Si le temps manque**, la V1 minimale couvre les étapes 0 à 6 (l'assistant de saison, étape 4, doit être prêt avant la fin de la première saison). Les vocaux du chat arrivent en V1.1. Store, fidélité et dons passent en V2 : ils sont déjà prévus dans le modèle et se désactivent par feature flag.

---

## 14. À valider avec le club

1. **Format de l'ID joueur** `EMM-FB-0217` (sans la catégorie).
2. **Âge minimum** pour qu'un joueur ait son propre compte (en dessous, c'est le parent qui gère le profil de l'enfant).
3. **Prestataire de paiement** pour démarrer (Konnect, Flouci, ClicToPay…), et ouverture du compte marchand par le club.
4. **Qui scanne les billets** à l'entrée (rôle `controleur`), et sur quels téléphones.
5. **Ce que voient les parents** : évaluations ? notes du coach ? données médicales ?
6. **Données médicales** : on les garde dans la V1 ou on les reporte ?
7. **Traductions en darija** : qui écrit et relit les textes de l'interface ?
8. **INPDP** : déclaration du traitement et hébergement dans l'UE.
9. **Livraison du store** : retrait au club seulement, ou livraison (avec quel transporteur) ?
10. **Droits TV** : le club a-t-il le droit de diffuser en direct les matchs officiels de championnat (FTF / FTHB) ?
11. **Chaîne YouTube** : le club en a-t-il déjà une ? Qui en détient les accès ? Quel débit internet au stade et à la salle ?
12. **Catégories** : sont-elles définies par l'année de naissance (règles FTF / FTHB) ? Quelles tranches d'âge exactes pour le football et pour le handball ?
13. **Changement de saison** : qui valide le passage des joueurs, l'admin seul ou chaque coach d'abord ? À quelle date la saison bascule-t-elle ?
14. **Points de fidélité Makarem Fans** : on les garde d'une saison à l'autre, ou on les remet à zéro ?
15. **Frais de SMS** : le club accepte-t-il de payer la vérification du téléphone et la récupération de compte par SMS ? À partir de quand ? (En attendant : e-mail, Google / Apple ou récupération au club, §6.1.2.)

**Mis de côté pour plus tard :** interactions entre supporters (réactions, commentaires, sondages, chat pendant les directs) et format des podcasts EMM TV (audio ou vidéo).
