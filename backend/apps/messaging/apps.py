from django.apps import AppConfig
from django.db.models.signals import post_save


class MessagingConfig(AppConfig):
    name = "apps.messaging"
    label = "messaging"
    verbose_name = "Groupes et messagerie"

    def ready(self):
        from apps.access.models import Assignment

        from .services.staff_channels import on_assignment_saved

        # Rôle staff attribué → canal « Administration ↔ staff » créé automatiquement
        post_save.connect(on_assignment_saved, sender=Assignment, dispatch_uid="emm_admin_channel")
