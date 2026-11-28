"""Séances, feuille d'appel."""

from rest_framework import serializers

from ..models import Attendance, Session
from ..services.access import can_manage_sessions, can_mark


class TrainingSessionSerializer(serializers.ModelSerializer):
    group_id = serializers.UUIDField(source="group.pk", read_only=True)
    group_title = serializers.CharField(source="group.title", read_only=True)
    category = serializers.CharField(source="group.category.code", read_only=True)
    marked = serializers.SerializerMethodField(help_text="Nombre de joueurs déjà notés")
    summary = serializers.SerializerMethodField(help_text="Nombre de P, R, M, A")

    class Meta:
        model = Session
        fields = [
            "id",
            "group_id",
            "group_title",
            "category",
            "type",
            "starts_at",
            "ends_at",
            "location",
            "notes",
            "marked",
            "summary",
        ]
        read_only_fields = ["id"]

    def get_marked(self, session) -> int:
        return session.attendances.count()

    def get_summary(self, session) -> dict:
        counts = {"P": 0, "R": 0, "M": 0, "A": 0}
        for status in session.attendances.values_list("status", flat=True):
            counts[status] += 1
        return counts


class CreateSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = ["type", "starts_at", "ends_at", "location", "notes"]

    def validate(self, attrs):
        if attrs.get("ends_at") and attrs["ends_at"] <= attrs["starts_at"]:
            raise serializers.ValidationError({"ends_at": "La fin doit être après le début."})
        return attrs


class RosterLineSerializer(serializers.Serializer):
    player_id = serializers.CharField(source="player.player_id")
    first_name = serializers.CharField(source="player.first_name")
    last_name = serializers.CharField(source="player.last_name")
    is_upgraded = serializers.BooleanField()
    status = serializers.SerializerMethodField(help_text="P, R, M, A ou null si pas encore noté")
    justified = serializers.SerializerMethodField()
    note = serializers.SerializerMethodField()
    unjustified_absences = serializers.IntegerField(help_text="Dans la saison")
    alert = serializers.BooleanField(help_text="3 absences non justifiées ou plus")

    def get_status(self, line) -> str | None:
        return line.attendance.status if line.attendance else None

    def get_justified(self, line) -> bool:
        return bool(line.attendance and line.attendance.justified)

    def get_note(self, line) -> str:
        return line.attendance.note if line.attendance else ""


class TrainingSessionDetailSerializer(TrainingSessionSerializer):
    roster = serializers.SerializerMethodField()
    can_mark = serializers.SerializerMethodField()
    can_manage = serializers.SerializerMethodField()

    class Meta(TrainingSessionSerializer.Meta):
        fields = [*TrainingSessionSerializer.Meta.fields, "roster", "can_mark", "can_manage"]

    def get_roster(self, session) -> list:
        from ..services.attendance import roster

        return RosterLineSerializer(roster(session), many=True).data

    def get_can_mark(self, session) -> bool:
        return can_mark(self.context["request"].user, session.group)

    def get_can_manage(self, session) -> bool:
        return can_manage_sessions(self.context["request"].user, session.group)


class AttendanceEntrySerializer(serializers.Serializer):
    player_id = serializers.CharField()
    status = serializers.ChoiceField(choices=Attendance.Status.choices)
    justified = serializers.BooleanField(required=False, default=False)
    note = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)


class AttendanceSheetSerializer(serializers.Serializer):
    entries = AttendanceEntrySerializer(many=True)
