"""Codes de vérification (e-mail, plus tard SMS) et codes de récupération au club.

Seule l'empreinte du code est enregistrée : personne ne peut relire un code en base.
"""

import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from apps.common.models import TimeStampedModel


def _hash_code(user_id, purpose: str, code: str) -> str:
    return salted_hmac("emm.accounts.code", f"{user_id}:{purpose}:{code}").hexdigest()


class VerificationCode(TimeStampedModel):
    """Code à 6 chiffres, valable 10 min, 5 essais au maximum."""

    class Channel(models.TextChoices):
        EMAIL = "email", "E-mail"
        SMS = "sms", "SMS"

    class Purpose(models.TextChoices):
        VERIFY = "verify", "Vérification"
        LOGIN_2FA = "login_2fa", "Connexion (nouvel appareil)"
        PASSWORD_RESET = "password_reset", "Mot de passe oublié"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="verification_codes"
    )
    channel = models.CharField("canal", max_length=10, choices=Channel.choices)
    purpose = models.CharField("usage", max_length=20, choices=Purpose.choices)
    code_hash = models.CharField(max_length=128, editable=False)
    expires_at = models.DateTimeField("expire le")
    attempts = models.PositiveSmallIntegerField("essais", default=0)
    used_at = models.DateTimeField("utilisé le", null=True, blank=True)

    class Meta:
        verbose_name = "code de vérification"
        verbose_name_plural = "codes de vérification"

    @classmethod
    def issue(cls, user, channel: str, purpose: str) -> tuple["VerificationCode", str]:
        """Crée un nouveau code et annule les précédents du même usage. Renvoie (objet, code)."""
        now = timezone.now()
        cls.objects.filter(user=user, purpose=purpose, used_at__isnull=True).update(expires_at=now)
        code = f"{secrets.randbelow(1_000_000):06d}"
        minutes = settings.EMM["VERIFICATION_CODE_MINUTES"]
        obj = cls.objects.create(
            user=user,
            channel=channel,
            purpose=purpose,
            code_hash=_hash_code(user.pk, purpose, code),
            expires_at=now + timedelta(minutes=minutes),
        )
        return obj, code

    def verify(self, code: str) -> bool:
        if self.used_at or timezone.now() >= self.expires_at:
            return False
        if self.attempts >= settings.EMM["VERIFICATION_CODE_MAX_ATTEMPTS"]:
            return False
        self.attempts += 1
        ok = constant_time_compare(self.code_hash, _hash_code(self.user_id, self.purpose, code))
        if ok:
            self.used_at = timezone.now()
        self.save(update_fields=["attempts", "used_at", "updated_at"])
        return ok


class RecoveryCode(TimeStampedModel):
    """Code donné au club, en personne (§6.1.2). L'admin ne connaît jamais le nouveau
    mot de passe : c'est la personne qui le choisit. Usage unique, 15 min."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recovery_codes"
    )
    code_hash = models.CharField(max_length=128, editable=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name="généré par",
    )
    expires_at = models.DateTimeField("expire le")
    used_at = models.DateTimeField("utilisé le", null=True, blank=True)

    class Meta:
        verbose_name = "code de récupération"
        verbose_name_plural = "codes de récupération"

    @classmethod
    def issue(cls, user, created_by) -> tuple["RecoveryCode", str]:
        now = timezone.now()
        cls.objects.filter(user=user, used_at__isnull=True).update(expires_at=now)
        raw = f"{secrets.randbelow(100_000_000):08d}"
        code = f"{raw[:4]}-{raw[4:]}"
        minutes = settings.EMM["RECOVERY_CODE_MINUTES"]
        obj = cls.objects.create(
            user=user,
            created_by=created_by,
            code_hash=_hash_code(user.pk, "recovery", code),
            expires_at=now + timedelta(minutes=minutes),
        )
        return obj, code

    def verify(self, code: str) -> bool:
        if self.used_at or timezone.now() >= self.expires_at:
            return False
        ok = constant_time_compare(self.code_hash, _hash_code(self.user_id, "recovery", code))
        # Usage unique : le code est brûlé dès le premier essai, juste ou faux.
        # En cas d'erreur de frappe, l'admin en génère un nouveau.
        self.used_at = timezone.now()
        self.save(update_fields=["used_at", "updated_at"])
        return ok
