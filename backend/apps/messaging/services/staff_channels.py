"""Canal « Administration ↔ membre du staff » : l'équipe admin peut contacter chaque coach.

- Créé automatiquement quand une personne reçoit un rôle staff (coach, staff, responsable,
  EMM TV…). Un seul canal par personne, réutilisé si elle reçoit un autre rôle.
- L'équipe admin = les personnes qui ont le rôle admin ou directeur. Elles voient tous les canaux.
- Le membre du staff y a accès tant qu'il a un rôle staff. Si on lui retire, il n'y a plus
  accès ; l'historique reste pour l'administration.
"""

from apps.access.models import Assignment

from ..models import Conversation

ADMIN_ROLES = {"admin", "directeur"}


def is_admin_team(user) -> bool:
    if user.is_superuser:
        return True
    return Assignment.objects.active().filter(user=user, role__code__in=ADMIN_ROLES).exists()


def is_staff_member(user) -> bool:
    return (
        Assignment.objects.active().filter(user=user).exclude(role__code__in=ADMIN_ROLES).exists()
    )


def ensure_channel(user) -> Conversation:
    channel, _ = Conversation.objects.get_or_create(
        kind=Conversation.Kind.STAFF,
        staff_member=user,
        defaults={"title": f"Administration · {user.get_full_name()}"},
    )
    return channel


def ensure_channels_for_current_staff() -> None:
    """Rattrapage : un canal pour chaque membre du staff actuel
    (rôles attribués avant l'arrivée de cette fonction)."""
    staff_ids = (
        Assignment.objects.active()
        .exclude(role__code__in=ADMIN_ROLES)
        .values_list("user_id", flat=True)
        .distinct()
    )
    existing = set(
        Conversation.objects.filter(kind=Conversation.Kind.STAFF).values_list(
            "staff_member_id", flat=True
        )
    )
    from apps.accounts.models import User

    for user in User.objects.filter(pk__in=staff_ids).exclude(pk__in=existing):
        ensure_channel(user)


def on_assignment_saved(sender, instance, created, **kwargs):
    """Signal : un rôle staff vient d'être attribué → canal avec l'administration."""
    if created and instance.role.code not in ADMIN_ROLES:
        ensure_channel(instance.user)
