# EMM Mobile — Suivi du projet

> Point au **28 novembre 2026** · 35 commits sur GitHub (dernier : `2bc5aaf`)
> Tests : **252 côté back-end**, **31 côté app**, tous au vert.

## 1. Où on en est

| Partie | État | Ce qui marche |
|---|---|---|
| **Fondations** (lot 1) | ✅ Validé | Comptes, rôles et permissions, saisons, catégories, joueurs, inscription par saison, back-office Django |
| **Authentification** | ✅ Validé | Inscription (vrais noms, identifiant généré, ID membre `M-…`), connexion, mot de passe oublié par e-mail, blocage après 5 essais, tokens liés à l'appareil |
| **Mon compte** | ✅ Validé | E-mail et téléphone, vérification de l'e-mail, changement de mot de passe, appareils, suppression du compte (exigée par Apple) |
| **Structure de l'app** | ✅ Validé | Onglets selon le rôle (supporter, staff, admin), blason central, Accueil supporter avec carte de fan |
| **Groupes du coach** | ✅ Validé | Ajout par ID membre (devient joueur, surclassement, refus, proposition), toute la catégorie, retrait |
| **Messagerie** | ✅ Validé | Chat des groupes + canal « Administration ↔ coach » créé automatiquement, **temps réel** (~140 ms) |
| **Validations admin** | 🧪 À tester | Départs à confirmer (confirmer / garder), demandes de joueur restantes (accepter / refuser) |
| **Présences** | 🧪 À tester | Séances, feuille d'appel P / R / M / A, « Tous présents », alerte après 3 absences non justifiées |

## 2. Points critiques à retenir

**Pour faire tourner le projet**
1. **Docker Desktop doit être démarré** : PostgreSQL (la base) et **Redis** (le temps réel du chat) tournent dedans.
2. Le back-end se lance avec `python manage.py runserver`. Il doit afficher **« Starting ASGI/Daphne… »**.
3. L'app se lance avec **`flutter run -d chrome --release`**. Le mode debug Web plante à cause d'un bug Flutter 3.41 + Puro.
4. Comptes de démo (mot de passe `Demo-Makarem-2026`) : `karim.trabelsi` (coach U13), `leila.haddad` (admin). Pour tester deux comptes en même temps, utiliser une **fenêtre de navigation privée** pour le second.

**Décisions importantes déjà prises**
- Tout le monde est supporter. Le staff = un supporter à qui l'admin donne un rôle. Un joueur = un supporter ajouté par son coach.
- Les groupes appartiennent à la **catégorie et à la saison**, jamais au coach : le suivant récupère tout.
- L'admin **ne lit pas** les groupes des catégories. Il a un canal avec chaque membre du staff.
- E-mail et téléphone **facultatifs**. **Pas de SMS** tant que le club n'a pas accepté les frais.

**Risques et choses à ne pas oublier**
- ⚠ **Double authentification des admins (point S1)** : à faire **avant de livrer l'app au club** (données des enfants, finances).
- ⚠ **Dépôt GitHub** : il a été rendu public un moment. À **remettre en privé** s'il ne l'est pas déjà.
- Le **document d'architecture** (`docs/ARCHITECTURE.md`) n'a pas été mis à jour depuis la v1.3 : il ne décrit pas encore la messagerie, le temps réel, les présences ni le canal admin.
- Le compte **Apple Developer** (99 $/an) sera nécessaire pour tester sur iPhone (TestFlight) et publier. À décider : au nom du club ou au tien.
- **Questions encore ouvertes avec le club** (§14 du document) : tranches d'âge des catégories, droits TV, prestataire de paiement, frais de SMS, chaîne YouTube…

## 3. Planning de demain

**À tester par toi (en premier)**
1. **Validations** : Karim retire un joueur de son groupe → Leila → onglet Validations → « Le garder » puis « Confirmer le départ ».
2. **Présences** : Karim → onglet Présences → nouvelle séance → « Tous présents » → un absent justifié → enregistrer.

**Développement prévu, dans l'ordre**
1. **Les familles voient les séances** : joueurs et parents voient les prochaines séances de leur groupe dans « Mes groupes », et leur propre historique de présences.
2. **Prévenir les parents** quand leur enfant est noté absent ou malade (message automatique dans l'app, en attendant les notifications push).
3. **Le parent prévient à l'avance** (« malade demain ») : la case est pré-remplie pour le coach.
4. **Mettre à jour le document d'architecture** avec tout ce qui a été construit.

**Ensuite (à choisir)**
- Message important pour les convocations, avec « Vu par 14/18 ».
- Ajouter mon enfant (écran 17) pour les parents d'enfants sans téléphone.
- Attribuer un rôle et récupération au club, depuis l'app admin.
- Fil d'actualité et publication.
- Notifications push + TestFlight sur iPhone.
