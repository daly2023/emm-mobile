"""Qui gère les séances et qui fait l'appel (droits venant du rôle, sur la catégorie du groupe)."""

from apps.access.services import has_perm

MANAGE_SESSIONS = "sessions.manage"
MARK_ATTENDANCE = "attendance.mark"


def can_manage_sessions(user, group) -> bool:
    return not group.is_read_only and has_perm(user, MANAGE_SESSIONS, category=group.category)


def can_mark(user, group) -> bool:
    return not group.is_read_only and has_perm(user, MARK_ATTENDANCE, category=group.category)


def can_see_sessions(user, group) -> bool:
    return has_perm(user, MARK_ATTENDANCE, category=group.category) or has_perm(
        user, MANAGE_SESSIONS, category=group.category
    )


def categories_with_sessions(user) -> list:
    """Catégories où la personne gère les séances ou fait l'appel."""
    from apps.club.models import Category

    return [
        c
        for c in Category.objects.filter(is_active=True)
        if has_perm(user, MARK_ATTENDANCE, category=c)
        or has_perm(user, MANAGE_SESSIONS, category=c)
    ]
