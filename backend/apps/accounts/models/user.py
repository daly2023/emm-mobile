"""Le compte : uniquement l'identité.

Les rôles sont dans `access`, le statut de joueur dans `members`.
Tout le monde est d'abord supporter.
"""

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import IntegrityError, models, transaction

from apps.common.models import TimeStampedModel

from ..services.identifiers import generate_member_code, generate_username
from ..validators.contact import normalize_email, normalize_phone
from ..validators.names import normalize_name


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, username=None, password=None, **extra_fields):
        user = self.model(username=username or "", **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()  # compte Google / Apple uniquement
        user.save(using=self._db)
        return user

    def create_superuser(self, username=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(username, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    class Language(models.TextChoices):
        FR = "fr", "Français"
        DARIJA = "ar-TN", "Darija"

    class Gender(models.TextChoices):
        MALE = "M", "Makarimiste"
        FEMALE = "F", "Makarimista"

    class Status(models.TextChoices):
        ACTIVE = "active", "Actif"
        SUSPENDED = "suspended", "Suspendu"
        DELETED = "deleted", "Supprimé"

    username = models.CharField(
        "identifiant de connexion",
        max_length=150,
        unique=True,
        help_text="Généré automatiquement à partir du prénom et du nom.",
    )
    email = models.EmailField("e-mail", null=True, blank=True, unique=True)
    phone = models.CharField("téléphone", max_length=20, null=True, blank=True, unique=True)
    is_email_verified = models.BooleanField("e-mail vérifié", default=False)
    is_phone_verified = models.BooleanField("téléphone vérifié", default=False)

    first_name = models.CharField("prénom", max_length=60)
    last_name = models.CharField("nom", max_length=60)
    birth_date = models.DateField("date de naissance", null=True, blank=True)
    gender = models.CharField("genre", max_length=1, choices=Gender.choices, blank=True)
    language = models.CharField(
        "langue", max_length=5, choices=Language.choices, default=Language.FR
    )

    member_code = models.CharField(
        "ID membre",
        max_length=10,
        unique=True,
        editable=False,
        help_text="À donner au coach (ex. M-482137).",
    )
    status = models.CharField(
        "statut", max_length=10, choices=Status.choices, default=Status.ACTIVE
    )
    is_staff = models.BooleanField(
        "accès à l'administration Django",
        default=False,
        help_text="Réservé à l'équipe technique. Sans rapport avec le staff du club (rôles).",
    )

    objects = UserManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"
        ordering = ["last_name", "first_name"]

    def __str__(self) -> str:
        return f"{self.get_full_name()} ({self.member_code})"

    @property
    def is_active(self) -> bool:
        return self.status == self.Status.ACTIVE

    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self) -> str:
        return self.first_name

    def clean(self) -> None:
        super().clean()
        self._normalize_fields()

    def _normalize_fields(self) -> None:
        self.first_name = normalize_name(self.first_name)
        self.last_name = normalize_name(self.last_name)
        self.email = normalize_email(self.email)
        self.phone = normalize_phone(self.phone)

    def save(self, *args, **kwargs):
        self._normalize_fields()
        generate_username_now = not self.username
        generate_code_now = not self.member_code

        # Deux inscriptions simultanées peuvent viser le même identifiant ou le même code :
        # on réessaie quelques fois avec une nouvelle valeur.
        for attempt in range(5):
            if generate_username_now:
                self.username = generate_username(self.first_name, self.last_name)
            if generate_code_now:
                self.member_code = generate_member_code()
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                if attempt == 4 or not (generate_username_now or generate_code_now):
                    raise
