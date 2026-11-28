from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin, TabularInline
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from ..models import Device, SocialAccount, User


class DeviceInline(TabularInline):
    model = Device
    extra = 0
    fields = ("name", "platform", "app_version", "last_seen_at", "revoked_at")
    readonly_fields = fields
    can_delete = False


class SocialAccountInline(TabularInline):
    model = SocialAccount
    extra = 0
    fields = ("provider", "email_from_provider", "created_at")
    readonly_fields = fields
    can_delete = False


class EmmUserCreationForm(UserCreationForm):
    """Création d'un compte depuis l'admin, comme l'inscription dans l'app : vrai prénom,
    vrai nom, e-mail et téléphone facultatifs, mot de passe.
    L'identifiant de connexion et l'ID membre sont générés automatiquement."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "last_name", "birth_date", "gender", "email", "phone")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("username", None)


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = EmmUserCreationForm
    change_password_form = AdminPasswordChangeForm

    list_display = (
        "last_name",
        "first_name",
        "member_code",
        "username",
        "phone",
        "email",
        "status",
    )
    list_filter = ("status", "gender", "language", "is_staff")
    search_fields = ("first_name", "last_name", "username", "member_code", "email", "phone")
    ordering = ("last_name", "first_name")
    readonly_fields = ("username", "member_code", "last_login", "created_at", "updated_at")
    inlines = [SocialAccountInline, DeviceInline]
    filter_horizontal = ()

    fieldsets = (
        ("Identité", {"fields": ("first_name", "last_name", "birth_date", "gender", "language")}),
        ("Identifiants", {"fields": ("username", "member_code", "password")}),
        (
            "Récupération du compte (facultatif)",
            {"fields": ("email", "is_email_verified", "phone", "is_phone_verified")},
        ),
        ("Statut", {"fields": ("status",)}),
        (
            "Administration Django (équipe technique)",
            {"classes": ("collapse",), "fields": ("is_staff", "is_superuser")},
        ),
        ("Historique", {"fields": ("last_login", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        ("Identité", {"fields": ("first_name", "last_name", "birth_date", "gender")}),
        (
            "Récupération du compte",
            {
                "description": "Facultatif, mais indispensable pour récupérer le compte "
                "en cas de mot de passe oublié. Ajoute au moins l'un des deux.",
                "fields": ("email", "phone"),
            },
        ),
        ("Mot de passe", {"fields": ("password1", "password2")}),
    )

    def get_inlines(self, request, obj=None):
        # Appareils et connexions Google / Apple : seulement pour un compte existant.
        return self.inlines if obj else []
