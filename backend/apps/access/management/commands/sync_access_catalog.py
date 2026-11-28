from django.core.management.base import BaseCommand

from apps.access.services import sync_access_catalog


class Command(BaseCommand):
    help = "Copie les fonctionnalités, permissions et rôles système dans la base."

    def handle(self, *args, **options):
        created = sync_access_catalog()
        self.stdout.write(
            self.style.SUCCESS(
                f"Catalogue à jour : {created['features']} fonctionnalité(s), "
                f"{created['permissions']} permission(s), {created['roles']} rôle(s) créés."
            )
        )
