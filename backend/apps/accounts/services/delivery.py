"""Envoi des codes à 6 chiffres (§6.1.2 et §6.1.3).

- E-mail : disponible (en développement, l'e-mail s'affiche dans le terminal du serveur).
- SMS : prévu mais éteint tant que le club n'a pas accepté les frais.
"""

from django.conf import settings
from django.core.mail import send_mail

from ..models import VerificationCode

_SUBJECTS = {
    VerificationCode.Purpose.PASSWORD_RESET: "Ton code pour changer de mot de passe",
    VerificationCode.Purpose.VERIFY: "Ton code pour vérifier ton e-mail",
    VerificationCode.Purpose.LOGIN_2FA: "Ton code de connexion",
}


def send_code_by_email(user, purpose: str) -> bool:
    """Crée un code et l'envoie à l'e-mail du compte. Renvoie False s'il n'y a pas d'e-mail."""
    if not user.email:
        return False
    _, code = VerificationCode.issue(user, VerificationCode.Channel.EMAIL, purpose)
    minutes = settings.EMM["VERIFICATION_CODE_MINUTES"]
    send_mail(
        subject=f"EMM Mobile · {_SUBJECTS.get(purpose, 'Ton code')}",
        message=(
            f"Bonjour {user.first_name},\n\n"
            f"Ton code EMM Mobile : {code}\n\n"
            f"Il est valable {minutes} minutes. Ne le donne à personne : "
            "le club ne te le demandera jamais.\n\n"
            "Si tu n'as rien demandé, ignore cet e-mail.\n\n"
            "El Makarem de Mahdia"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )
    return True
