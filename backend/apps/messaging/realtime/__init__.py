"""Temps réel du chat (WebSocket, Django Channels) — §10.3.

- L'app ouvre UNE connexion : wss://…/ws/chat/?token=<access>
- Chaque personne connectée écoute son propre canal « user_<id> ».
- Quand un message est envoyé (par l'API REST, fiable), le serveur le pousse sur le canal
  de chaque personne qui a accès à la conversation.
"""
