"""Catalogue des fonctionnalités, permissions et rôles système (§5.2 à §5.4).

Une nouvelle permission = un développement : elle n'a d'effet que si le code la vérifie.
La commande `sync_access_catalog` copie ce catalogue dans la base, sans écraser
les modifications faites par l'admin sur les rôles existants.
Les noms en darija seront ajoutés avec les traductions de l'interface (§14, point 7).
"""

FEATURES = [
    # (code, nom)
    ("news", "Actualités"),
    ("stories", "Stories"),
    ("emmtv", "EMM TV"),
    ("tickets", "Billetterie"),
    ("passes", "Abonnements"),
    ("store", "EMM Store"),
    ("loyalty", "Makarem Fans"),
    ("donations", "Dons"),
    ("memoire", "Mémoire Makarem"),
    ("partners", "Partenaires"),
    ("chat", "Messagerie"),
]

N, S, P = "normal", "sensitive", "protected"

PERMISSIONS = [
    # (code, fonctionnalité ou None, nom, niveau)
    ("accounts.view", None, "Voir les comptes", N),
    ("accounts.suspend", None, "Suspendre un compte", S),
    ("accounts.recover", None, "Générer un code de récupération au club", S),
    ("roles.assign", None, "Attribuer ou retirer un rôle", P),
    ("players.view", None, "Voir les joueurs", N),
    ("players.edit", None, "Modifier un joueur", N),
    ("players.requests.review", None, "Traiter les demandes de joueur restantes", S),
    ("players.exits.review", None, "Confirmer le départ d'un joueur", S),
    ("seasons.manage", None, "Gérer les saisons (assistant)", N),
    ("sessions.manage", None, "Gérer le planning", N),
    ("attendance.mark", None, "Faire l'appel", N),
    ("attendance.view", None, "Voir les présences", N),
    ("evaluations.write", None, "Écrire une évaluation", N),
    ("evaluations.view", None, "Voir les évaluations", S),
    ("chat.manage_group", "chat", "Créer et gérer les groupes de sa catégorie", N),
    ("chat.direct", "chat", "Envoyer des messages privés", N),
    ("chat.moderate", "chat", "Voir et traiter les messages signalés", S),
    ("news.publish", "news", "Publier une actualité", N),
    ("results.publish", "news", "Publier un résultat", N),
    ("stories.post", "stories", "Poster une story", N),
    ("stories.moderate", "stories", "Valider les stories", N),
    ("partners.manage", "partners", "Gérer les partenaires", N),
    ("memoire.manage", "memoire", "Gérer la Mémoire Makarem", N),
    ("tv.publish", "emmtv", "Publier une vidéo EMM TV", N),
    ("tv.polls.manage", "emmtv", "Gérer les votes homme du match", N),
    ("tickets.manage", "tickets", "Gérer la billetterie", N),
    ("tickets.scan", "tickets", "Scanner les billets", N),
    ("store.products.manage", "store", "Gérer les produits", N),
    ("store.orders.manage", "store", "Gérer les commandes", N),
    ("store.stock.manage", "store", "Gérer le stock", N),
    ("loyalty.manage", "loyalty", "Gérer Makarem Fans", N),
    ("donations.view", "donations", "Voir les dons", N),
    ("finance.view", None, "Voir les finances", P),
    ("finance.export", None, "Exporter les finances", P),
    ("notifications.broadcast", None, "Envoyer une notification à une audience", S),
    ("notifications.broadcast_all", None, "Envoyer une notification à tout le monde", P),
    ("notifications.stats", None, "Voir les statistiques des notifications", N),
    ("features.manage", None, "Allumer ou éteindre les fonctionnalités", P),
    ("audit.view", None, "Voir le journal d'audit", P),
]

# Supporter, joueur et parent ne sont pas des rôles attribués : ce sont des statuts
# (tout compte est supporter, joueur = PlayerSeason, parent = ParentLink).
SYSTEM_ROLES = {
    # code: (nom, portée, permissions par défaut)
    "coach": (
        "Coach",
        "category",
        [
            "players.view",
            "sessions.manage",
            "attendance.mark",
            "attendance.view",
            "evaluations.write",
            "chat.manage_group",
            "chat.direct",
        ],
    ),
    "staff": (
        "Staff",
        "category",
        ["players.view", "attendance.mark", "attendance.view", "chat.direct"],
    ),
    "responsable": (
        "Responsable de section",
        "section",
        [
            "players.view",
            "players.edit",
            "players.requests.review",
            "sessions.manage",
            "attendance.mark",
            "attendance.view",
            "evaluations.write",
            "evaluations.view",
            "chat.manage_group",
            "chat.direct",
        ],
    ),
    "comite": ("Comité", "club", ["news.publish", "results.publish"]),
    "admin": (
        "Administrateur",
        "club",
        [
            "accounts.view",
            "accounts.suspend",
            "accounts.recover",
            "roles.assign",
            "players.view",
            "players.edit",
            "players.requests.review",
            "players.exits.review",
            "seasons.manage",
            "chat.direct",
            "chat.moderate",
            "news.publish",
            "results.publish",
            "stories.moderate",
            "partners.manage",
            "memoire.manage",
            "notifications.broadcast",
            "notifications.stats",
        ],
    ),
    "directeur": (
        "Directeur",
        "club",
        [
            "accounts.view",
            "roles.assign",
            "players.view",
            "players.exits.review",
            "seasons.manage",
            "chat.direct",
            "news.publish",
            "finance.view",
            "finance.export",
            "notifications.broadcast",
            "notifications.broadcast_all",
            "notifications.stats",
            "features.manage",
            "audit.view",
        ],
    ),
    "emm_tv": (
        "EMM TV",
        "club",
        [
            "tv.publish",
            "tv.polls.manage",
            "news.publish",
            "results.publish",
            "stories.post",
            "stories.moderate",
        ],
    ),
    "emm_store": (
        "EMM Store",
        "club",
        ["store.products.manage", "store.orders.manage", "store.stock.manage"],
    ),
    "controleur": ("Contrôleur", "club", ["tickets.scan"]),
}
