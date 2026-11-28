import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

# Le routage WebSocket (Channels, pour le chat) sera ajouté à l'étape 2.
application = get_asgi_application()
