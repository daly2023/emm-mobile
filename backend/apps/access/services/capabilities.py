"""Les « capacités » envoyées à l'app (§5.6) : rôles, statut joueur / parent, permissions
avec leur périmètre, modules allumés.

L'app s'en sert UNIQUEMENT pour l'affichage (onglets, boutons). Le serveur revérifie
chaque action avec has_perm : masquer un bouton n'est jamais une sécurité.
"""

from collections import defaultdict

from ..models import Assignment, AssignmentOverride, Feature, Permission


def _scope(assignment) -> dict:
    return {
        "section": assignment.section.code if assignment.section_id else None,
        "category": assignment.category.code if assignment.category_id else None,
    }


def _effective_permission_codes(assignment, disabled_features: set) -> set[str]:
    codes = set(
        assignment.role.permissions.exclude(feature__code__in=disabled_features).values_list(
            "code", flat=True
        )
    )
    for override in AssignmentOverride.objects.filter(assignment=assignment).select_related(
        "permission__feature"
    ):
        feature = override.permission.feature
        if feature and feature.code in disabled_features:
            continue
        if override.granted:
            codes.add(override.permission.code)
        else:
            codes.discard(override.permission.code)
    return codes


def _player_info(user) -> dict | None:
    from apps.club.models import Season

    player = getattr(user, "player", None)
    if player is None:
        return None
    season = Season.get_current()
    registration = (
        player.seasons.select_related("category").filter(season=season).first() if season else None
    )
    return {
        "player_id": player.player_id,
        "section": player.section.code,
        "season": season.name if season else None,
        "category": registration.category.code if registration else None,
        "status": registration.status if registration else None,
    }


def capabilities_for(user) -> dict:
    disabled = set(Feature.objects.filter(enabled=False).values_list("code", flat=True))
    features = sorted(Feature.objects.filter(enabled=True).values_list("code", flat=True))

    roles = []
    permissions: dict[str, list] = defaultdict(list)

    if user.is_superuser:
        # Compte technique : tous les droits, sur tout le club
        for code in Permission.objects.exclude(feature__code__in=disabled).values_list(
            "code", flat=True
        ):
            permissions[code].append({"section": None, "category": None})

    assignments = (
        Assignment.objects.active()
        .filter(user=user)
        .select_related("role", "section", "category", "season")
    )
    for assignment in assignments:
        scope = _scope(assignment)
        roles.append(
            {
                "role": assignment.role.code,
                "name": assignment.role.name_fr,
                **scope,
                "season": assignment.season.name if assignment.season_id else None,
            }
        )
        for code in _effective_permission_codes(assignment, disabled):
            if scope not in permissions[code]:
                permissions[code].append(scope)

    player = _player_info(user)
    children = list(
        user.children_links.filter(status="approved").values_list("player__player_id", flat=True)
    )

    return {
        "roles": roles,
        "is_player": bool(player and player["status"] == "registered"),
        "player": player,
        "children": children,
        "permissions": dict(sorted(permissions.items())),
        "features": features,
    }
