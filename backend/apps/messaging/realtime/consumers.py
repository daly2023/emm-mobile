"""La connexion WebSocket d'une personne : elle reçoit ici les nouveaux messages."""

from channels.generic.websocket import AsyncJsonWebsocketConsumer

# Code de fermeture quand le token est absent, invalide ou expiré :
# l'app renouvelle alors son token et se reconnecte.
CLOSE_UNAUTHORIZED = 4401


def user_group(user_id) -> str:
    return f"user_{user_id}"


class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user = self.scope.get("user")
        if user is None or not user.is_authenticated:
            await self.close(code=CLOSE_UNAUTHORIZED)
            return
        self.group = user_group(user.pk)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive_json(self, content, **kwargs):
        # L'envoi passe par l'API REST (fiable, avec une vraie réponse) : on répond juste au ping.
        if content.get("type") == "ping":
            await self.send_json({"type": "pong"})

    async def chat_event(self, event):
        """Événement poussé par le serveur (nouveau message…) → envoyé à l'app."""
        await self.send_json(event["payload"])
