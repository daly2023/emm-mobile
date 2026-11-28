"""Inscription d'un supporter (§6.1 et §6.2).

Crée le compte, et si la personne a coché « Je suis joueur du club », sa demande de joueur.
Tout se fait d'un bloc.
"""

from django.db import transaction

from ..models import User


@transaction.atomic
def register_supporter(*, password: str, player_section=None, **fields) -> User:
    user = User.objects.create_user(password=password, **fields)
    if player_section is not None:
        from apps.members.models import PlayerRequest

        PlayerRequest.objects.create(
            requested_by=user,
            for_self=True,
            first_name=user.first_name,
            last_name=user.last_name,
            birth_date=user.birth_date,
            section=player_section,
        )
    return user
