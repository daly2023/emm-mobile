"""Copie du catalogue dans la base (idempotent : on peut la relancer sans risque)."""

from django.db import transaction

from ..catalog import FEATURES, PERMISSIONS, SYSTEM_ROLES
from ..models import Feature, Permission, Role, RolePermission


@transaction.atomic
def sync_access_catalog() -> dict:
    created = {"features": 0, "permissions": 0, "roles": 0}

    features = {}
    for code, name in FEATURES:
        feature, was_created = Feature.objects.update_or_create(
            code=code, defaults={"name_fr": name}
        )
        features[code] = feature
        created["features"] += was_created

    permissions = {}
    for code, feature_code, name, level in PERMISSIONS:
        permission, was_created = Permission.objects.update_or_create(
            code=code,
            defaults={
                "name_fr": name,
                "level": level,
                "feature": features.get(feature_code) if feature_code else None,
            },
        )
        permissions[code] = permission
        created["permissions"] += was_created

    for code, (name, scope, default_codes) in SYSTEM_ROLES.items():
        role, was_created = Role.objects.get_or_create(
            code=code,
            defaults={"name_fr": name, "scope_type": scope, "is_system": True},
        )
        if was_created:
            # Droits par défaut seulement à la création : l'admin peut ensuite les modifier.
            RolePermission.objects.bulk_create(
                [RolePermission(role=role, permission=permissions[c]) for c in default_codes]
            )
            created["roles"] += 1
    return created
