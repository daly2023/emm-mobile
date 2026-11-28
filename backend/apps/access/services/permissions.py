"""Vérifier une permission (§5.5).

1. Affectations actives de la personne (dates valides, saison en cours ou permanentes).
2. Pour chacune : droits du rôle + ajouts − retraits.
3. Le périmètre doit couvrir l'objet visé :
   section vide = toutes les sections ; catégorie vide = toute la section.
4. Une permission dont la fonctionnalité est éteinte ne donne aucun droit.
"""

from ..models import Assignment, AssignmentOverride, Permission


def _covers(assignment: Assignment, section_id, category_id) -> bool:
    if assignment.section_id is not None and assignment.section_id != section_id:
        return False
    if assignment.category_id is not None and assignment.category_id != category_id:
        return False
    return True


def _resolve_scope(section, category):
    section_id = getattr(section, "pk", section)
    category_id = getattr(category, "pk", category)
    if category_id is not None and section_id is None:
        from apps.club.models import Category

        section_id = Category.objects.values_list("section_id", flat=True).get(pk=category_id)
    return section_id, category_id


def has_perm(user, code: str, *, section=None, category=None, on=None) -> bool:
    if user is None or not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True

    permission = Permission.objects.select_related("feature").filter(code=code).first()
    if permission is None:
        return False
    if permission.feature_id and not permission.feature.enabled:
        return False

    section_id, category_id = _resolve_scope(section, category)
    for assignment in Assignment.objects.active(on).filter(user=user).select_related("role"):
        if not _covers(assignment, section_id, category_id):
            continue
        override = (
            AssignmentOverride.objects.filter(assignment=assignment, permission=permission)
            .values_list("granted", flat=True)
            .first()
        )
        if override is not None:
            if override:
                return True
            continue  # retiré pour cette affectation
        if assignment.role.permissions.filter(pk=permission.pk).exists():
            return True
    return False
