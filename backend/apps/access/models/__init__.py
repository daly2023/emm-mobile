"""Rôles, permissions, fonctionnalités et affectations (§4.2 et §5). Un fichier par modèle.

Les droits d'une personne viennent toujours d'une affectation (rôle + périmètre),
jamais de la personne elle-même. Retirer l'affectation retire les droits immédiatement.
"""

from .assignment import Assignment, AssignmentOverride
from .feature import Feature
from .permission import Permission
from .role import Role, RoleChangeLog, RolePermission

__all__ = [
    "Assignment",
    "AssignmentOverride",
    "Feature",
    "Permission",
    "Role",
    "RoleChangeLog",
    "RolePermission",
]
