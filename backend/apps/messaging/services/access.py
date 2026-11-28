"""Qui gère quel groupe, et qui le voit (§4.6.1 et §4.6.2).

- Gérer un groupe (créer, ajouter, retirer) = permission `chat.manage_group` sur sa
  catégorie. Elle vient du RÔLE : un coach qui part perd l'accès immédiatement, le
  suivant le récupère automatiquement.
- Voir un groupe = le gérer, ou y être participant (joueur, parent).
"""

from django.db.models import Q

from apps.access.services import has_perm
from apps.club.models import Category, Season

from ..models import Conversation

MANAGE = "chat.manage_group"


def can_manage(user, group: Conversation) -> bool:
    if group.kind != Conversation.Kind.GROUP or group.is_read_only:
        return False
    return has_perm(user, MANAGE, category=group.category)


def manageable_categories(user):
    """Catégories où la personne peut créer et gérer des groupes."""
    return [
        c
        for c in Category.objects.filter(is_active=True).select_related("section")
        if has_perm(user, MANAGE, category=c)
    ]


def visible_groups(user):
    """Groupes de la saison en cours que la personne gère ou dont elle fait partie."""
    season = Season.get_current()
    if season is None:
        return Conversation.objects.none()
    managed = [c.pk for c in manageable_categories(user)]
    return (
        Conversation.objects.filter(kind=Conversation.Kind.GROUP, season=season)
        .filter(
            Q(category_id__in=managed)
            | Q(participants__user=user, participants__left_at__isnull=True)
        )
        .select_related("category__section", "season")
        .distinct()
        .order_by("category__order", "title")
    )


def can_view(user, group: Conversation) -> bool:
    return visible_groups(user).filter(pk=group.pk).exists() or can_manage(user, group)
