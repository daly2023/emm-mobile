"""Créer un groupe de catégorie (§4.6.1)."""

from apps.club.models import Season
from apps.common.api.errors import ApiError

from ..models import Conversation
from .access import MANAGE, has_perm


def create_group(user, *, category, title: str = "") -> Conversation:
    if not has_perm(user, MANAGE, category=category):
        raise ApiError("forbidden", "Tu ne gères pas cette catégorie.", status_code=403)
    season = Season.get_current()
    if season is None:
        raise ApiError("no_current_season", "Aucune saison en cours : l'admin doit en activer une.")
    title = title.strip() or f"{category.name_fr} {category.code} · {season.name}"
    return Conversation.objects.create(
        kind=Conversation.Kind.GROUP,
        title=title[:80],
        category=category,
        season=season,
        created_by=user,
    )
