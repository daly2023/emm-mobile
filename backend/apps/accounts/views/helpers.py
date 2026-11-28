def client_ip(request) -> str | None:
    """Adresse IP de l'appareil (derrière Caddy en production, voir §12)."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def current_device_id(request) -> str | None:
    token = getattr(request, "auth", None)
    return token.get("device_id") if token is not None else None
