"""Comptes de test reliés pour essayer les présences et les notifications (développement).

Ajoute dans le groupe U13 de Karim :
- Yassine Ben Amor, enfant sans téléphone, suivi par ses DEUX parents (Sonia et Hatem) ;
- Omar Jaziri, joueur avec son propre compte, suivi aussi par son père (Lotfi) ;
et un deuxième coach U13, Nabil Ferchichi, qui voit les mêmes groupes que Karim.

À relancer sans risque : ce qui existe déjà n'est pas recréé.
"""

from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.access.models import Assignment, Role
from apps.accounts.models import User
from apps.club.models import Category, Season
from apps.members.models import ParentLink, PlayerRequest
from apps.members.services import accept_request
from apps.messaging.models import Conversation, GroupPlayer
from apps.messaging.services import membership

from .seed_demo import DEMO_PASSWORD


class Command(BaseCommand):
    help = "Ajoute des comptes de test reliés (coach, parents, joueurs) au groupe U13."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Comptes de test interdits hors développement (DEBUG=False).")
        season = Season.get_current()
        if season is None:
            raise CommandError("Aucune saison en cours : lance d'abord seed_demo.")
        u13 = Category.objects.get(section__code="FB", code="U13")
        karim = User.objects.filter(first_name="Karim", last_name="Trabelsi").first()
        group = (
            Conversation.objects.filter(kind="group", category=u13, season=season)
            .order_by("created_at")
            .first()
        )
        if karim is None or group is None:
            raise CommandError("Il faut le coach Karim Trabelsi et un groupe U13 dans la saison.")

        with transaction.atomic():
            created = self._seed(season, u13, karim, group)

        self.stdout.write(self.style.SUCCESS(f"Groupe : {group.title}"))
        self.stdout.write(f"Mot de passe de tous les comptes : {DEMO_PASSWORD}")
        for label, user in created:
            self.stdout.write(f"  {user.username:<20} {user.member_code}  {label}")

    def _user(self, first, last, **extra) -> User:
        user = User.objects.filter(first_name=first, last_name=last).first()
        if user is None:
            user = User.objects.create_user(
                first_name=first, last_name=last, password=DEMO_PASSWORD, **extra
            )
        return user

    def _player(self, *, requested_by, first, last, birth, for_self, u13, karim, relation=""):
        request = PlayerRequest.objects.filter(
            first_name=first, last_name=last, status=PlayerRequest.Status.ACCEPTED
        ).first()
        if request:
            return request.player
        request = PlayerRequest.objects.create(
            requested_by=requested_by,
            for_self=for_self,
            first_name=first,
            last_name=last,
            birth_date=birth,
            section=u13.section,
            relation=relation,
        )
        return accept_request(request, category=u13, decided_by=karim, via="coach_group")

    def _link(self, parent, player, relation, karim):
        ParentLink.objects.update_or_create(
            parent=parent,
            player=player,
            defaults={
                "relation": relation,
                "status": ParentLink.Status.APPROVED,
                "reviewed_by": karim,
                "reviewed_at": timezone.now(),
            },
        )

    def _seed(self, season, u13, karim, group):
        # Deuxième coach U13 : voit les mêmes groupes (les droits viennent du rôle)
        nabil = self._user("Nabil", "Ferchichi")
        Assignment.objects.get_or_create(
            user=nabil, role=Role.objects.get(code="coach"), category=u13, season=season
        )

        # Enfant sans téléphone, avec ses deux parents
        sonia = self._user("Sonia", "Ben Amor")
        hatem = self._user("Hatem", "Ben Amor")
        yassine = self._player(
            requested_by=sonia,
            first="Yassine",
            last="Ben Amor",
            birth=date(2014, 4, 12),
            for_self=False,
            u13=u13,
            karim=karim,
            relation="mere",
        )
        self._link(hatem, yassine, "pere", karim)

        # Joueur avec son propre compte, suivi aussi par son père
        omar_user = self._user("Omar", "Jaziri", birth_date=date(2013, 9, 3))
        lotfi = self._user("Lotfi", "Jaziri")
        omar = self._player(
            requested_by=omar_user,
            first="Omar",
            last="Jaziri",
            birth=date(2013, 9, 3),
            for_self=True,
            u13=u13,
            karim=karim,
        )
        self._link(lotfi, omar, "pere", karim)

        # Dans le groupe : le joueur et ses parents y entrent avec lui
        for player in (yassine, omar):
            if not GroupPlayer.objects.filter(
                conversation=group, player=player, left_at__isnull=True
            ).exists():
                membership.enroll(group, player, upgraded=False, by=karim)

        return [
            ("coach U13 (2e coach)", nabil),
            ("mère de Yassine (enfant sans compte)", sonia),
            ("père de Yassine", hatem),
            ("joueur avec son compte", omar_user),
            ("père d'Omar", lotfi),
        ]
