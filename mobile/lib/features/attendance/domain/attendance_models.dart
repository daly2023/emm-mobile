/// Séances et présences (API /api/v1/sessions/).
library;

/// P présent · R retard · M malade · A absent.
enum PresenceStatus {
  present('P', 'Présent'),
  late('R', 'Retard'),
  sick('M', 'Malade'),
  absent('A', 'Absent');

  const PresenceStatus(this.code, this.label);

  final String code;
  final String label;

  /// « Justifiée » n'a de sens que pour une absence ou une maladie.
  bool get canBeJustified => this == sick || this == absent;

  static PresenceStatus? fromCode(String? code) {
    for (final s in values) {
      if (s.code == code) return s;
    }
    return null;
  }
}

class TrainingSession {
  const TrainingSession({
    required this.id,
    required this.groupId,
    required this.groupTitle,
    required this.category,
    required this.type,
    required this.startsAt,
    required this.marked,
    required this.summary,
    this.endsAt,
    this.location = '',
    this.notes = '',
  });

  final String id;
  final String groupId;
  final String groupTitle;
  final String category;

  /// training, match ou meeting.
  final String type;
  final DateTime startsAt;
  final DateTime? endsAt;
  final String location;
  final String notes;
  final int marked;
  final Map<String, int> summary;

  String get typeLabel => switch (type) { 'match' => 'Match', 'meeting' => 'Réunion', _ => 'Entraînement' };

  factory TrainingSession.fromJson(Map<String, dynamic> json) => TrainingSession(
        id: json['id'] as String,
        groupId: json['group_id'] as String,
        groupTitle: json['group_title'] as String,
        category: json['category'] as String,
        type: json['type'] as String,
        startsAt: DateTime.parse(json['starts_at'] as String).toLocal(),
        endsAt: json['ends_at'] == null ? null : DateTime.parse(json['ends_at'] as String).toLocal(),
        location: (json['location'] as String?) ?? '',
        notes: (json['notes'] as String?) ?? '',
        marked: json['marked'] as int? ?? 0,
        summary: {for (final e in (json['summary'] as Map<String, dynamic>? ?? {}).entries) e.key: e.value as int},
      );
}

class RosterLine {
  const RosterLine({
    required this.playerId,
    required this.firstName,
    required this.lastName,
    required this.isUpgraded,
    required this.unjustifiedAbsences,
    required this.alert,
    this.status,
    this.justified = false,
    this.note = '',
  });

  final String playerId;
  final String firstName;
  final String lastName;
  final bool isUpgraded;
  final PresenceStatus? status;
  final bool justified;
  final String note;
  final int unjustifiedAbsences;

  /// 3 absences non justifiées ou plus dans la saison.
  final bool alert;

  String get fullName => '$firstName $lastName';

  factory RosterLine.fromJson(Map<String, dynamic> json) => RosterLine(
        playerId: json['player_id'] as String,
        firstName: json['first_name'] as String,
        lastName: json['last_name'] as String,
        isUpgraded: json['is_upgraded'] as bool? ?? false,
        status: PresenceStatus.fromCode(json['status'] as String?),
        justified: json['justified'] as bool? ?? false,
        note: (json['note'] as String?) ?? '',
        unjustifiedAbsences: json['unjustified_absences'] as int? ?? 0,
        alert: json['alert'] as bool? ?? false,
      );
}

class SessionDetail {
  const SessionDetail({required this.session, required this.roster, required this.canMark, required this.canManage});

  final TrainingSession session;
  final List<RosterLine> roster;
  final bool canMark;
  final bool canManage;

  factory SessionDetail.fromJson(Map<String, dynamic> json) => SessionDetail(
        session: TrainingSession.fromJson(json),
        roster: [for (final r in json['roster'] as List) RosterLine.fromJson(r as Map<String, dynamic>)],
        canMark: json['can_mark'] as bool? ?? false,
        canManage: json['can_manage'] as bool? ?? false,
      );
}

/// Une ligne de la feuille d'appel à envoyer.
class AttendanceEntry {
  const AttendanceEntry({required this.playerId, required this.status, this.justified = false, this.note = ''});

  final String playerId;
  final PresenceStatus status;
  final bool justified;
  final String note;

  Map<String, dynamic> toJson() => {
        'player_id': playerId,
        'status': status.code,
        'justified': justified && status.canBeJustified,
        'note': note,
      };
}
