"""Vue des familles : séances du groupe et présences de mes joueurs (sans les notes du coach)."""

from rest_framework import serializers

from ..models import Attendance, Session


class FamilySessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = ["id", "type", "starts_at", "ends_at", "location", "notes"]


class FamilyMarkSerializer(serializers.ModelSerializer):
    session_id = serializers.UUIDField(source="session.pk")
    type = serializers.CharField(source="session.type")
    starts_at = serializers.DateTimeField(source="session.starts_at")

    class Meta:
        model = Attendance
        fields = ["session_id", "type", "starts_at", "status", "justified"]


class PlayerAttendanceSerializer(serializers.Serializer):
    player_id = serializers.CharField(source="player.player_id")
    first_name = serializers.CharField(source="player.first_name")
    last_name = serializers.CharField(source="player.last_name")
    relation = serializers.ChoiceField(choices=["me", "child"])
    counts = serializers.DictField(child=serializers.IntegerField(), help_text="P, R, M, A")
    unjustified_absences = serializers.IntegerField(help_text="Dans la saison")
    alert = serializers.BooleanField()
    history = FamilyMarkSerializer(many=True, help_text="Les plus récentes d'abord")


class FamilyViewSerializer(serializers.Serializer):
    upcoming = FamilySessionSerializer(many=True)
    players = PlayerAttendanceSerializer(many=True)
