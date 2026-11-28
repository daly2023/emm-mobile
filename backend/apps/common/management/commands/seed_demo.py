"""Données de démo pour explorer l'admin en développement. Refusé en production.

Les tranches d'âge des catégories sont des valeurs de démo, à confirmer avec le club
(§14, point 12).
"""

from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.access.models import Assignment, Role
from apps.access.services import sync_access_catalog
from apps.accounts.models import User
from apps.club.models import Category, Season, Section
from apps.members.models import PlayerRequest
from apps.members.services import accept_request

DEMO_PASSWORD = "Demo-Makarem-2026"

CATEGORIES = [
    # (ordre, code, nom, âge min, âge max)
    (1, "U11", "École", 6, 11),
    (2, "U13", "Minimes", 12, 13),
    (3, "U15", "Cadets", 14, 15),
    (4, "U18", "Juniors", 16, 18),
    (5, "SEN", "Seniors", 19, 45),
]


class Command(BaseCommand):
    help = "Remplit la base avec des données de démo (développement uniquement)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Données de démo interdites hors développement (DEBUG=False).")
        if Season.objects.exists():
            raise CommandError("La base contient déjà des données : démo non ajoutée.")

        with transaction.atomic():
            self._seed()

        self.stdout.write(self.style.SUCCESS("Données de démo créées."))
        self.stdout.write(f"Mot de passe de tous les comptes de démo : {DEMO_PASSWORD}")
        for user in User.objects.order_by("last_name"):
            self.stdout.write(f"  {user.username:<22} {user.member_code}  {user.get_full_name()}")

    def _seed(self):
        sync_access_catalog()

        season = Season.objects.create(
            name="2026-27",
            start_date=date(2026, 7, 1),
            end_date=date(2027, 6, 30),
            status=Season.Status.CURRENT,
        )
        football = Section.objects.create(code="FB", name_fr="Football", order=1)
        handball = Section.objects.create(code="HB", name_fr="Handball", order=2)
        for section in (football, handball):
            for order, code, name, age_min, age_max in CATEGORIES:
                Category.objects.create(
                    section=section,
                    code=code,
                    name_fr=name,
                    order=order,
                    age_min=age_min,
                    age_max=age_max,
                )
        fb_u13 = Category.objects.get(section=football, code="U13")
        fb_u11 = Category.objects.get(section=football, code="U11")

        def user(first, last, **extra):
            return User.objects.create_user(
                first_name=first, last_name=last, password=DEMO_PASSWORD, **extra
            )

        # Staff et équipe admin : des supporters à qui l'on donne un rôle
        admin = user("Leila", "Haddad")
        Assignment.objects.create(user=admin, role=Role.objects.get(code="admin"))
        coach = user("Karim", "Trabelsi")
        Assignment.objects.create(
            user=coach, role=Role.objects.get(code="coach"), category=fb_u13, season=season
        )

        # Joueurs acceptés par le coach (ajout de leur code dans son groupe)
        for first, last, birth in [
            ("Ahmed", "Ben Ali", date(2014, 3, 10)),
            ("Youssef", "Jlassi", date(2015, 6, 21)),
        ]:
            player_user = user(first, last, birth_date=birth)
            request = PlayerRequest.objects.create(
                requested_by=player_user,
                for_self=True,
                first_name=first,
                last_name=last,
                birth_date=birth,
                section=football,
            )
            accept_request(request, category=fb_u13, decided_by=coach, via="coach_group")

        # Un parent avec un enfant sans téléphone, accepté en École
        parent = user("Mohamed", "Gharbi")
        child = PlayerRequest.objects.create(
            requested_by=parent,
            for_self=False,
            first_name="Amine",
            last_name="Gharbi",
            birth_date=date(2018, 9, 4),
            section=football,
            relation="pere",
        )
        accept_request(child, category=fb_u11, decided_by=admin, via="admin")

        # Demandes encore en attente (à traiter par l'admin avec le coach)
        waiting = user("Rami", "Mansour", phone="22 456 789")
        PlayerRequest.objects.create(
            requested_by=waiting,
            for_self=True,
            first_name="Rami",
            last_name="Mansour",
            birth_date=date(2014, 1, 15),
            section=football,
        )

        # Un simple supporter
        user("Hela", "Ben Salah", email="hela@example.com")
