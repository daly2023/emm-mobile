/// Écran Validations de l'admin : départs à confirmer et demandes de joueur restantes.
library;

class PlayerExit {
  const PlayerExit({required this.id, required this.playerId, required this.name, required this.category, this.removedBy, this.removedAt});

  final String id;
  final String playerId;
  final String name;
  final String category;
  final String? removedBy;
  final DateTime? removedAt;

  factory PlayerExit.fromJson(Map<String, dynamic> json) => PlayerExit(
        id: json['id'] as String,
        playerId: json['player_id'] as String,
        name: json['name'] as String,
        category: json['category'] as String,
        removedBy: json['removed_by'] as String?,
        removedAt: json['removed_at'] == null ? null : DateTime.parse(json['removed_at'] as String).toLocal(),
      );
}

class PendingPlayerRequest {
  const PendingPlayerRequest({
    required this.id,
    required this.name,
    required this.code,
    required this.forSelf,
    required this.section,
    required this.requestedBy,
    this.age,
    this.suggestedCategoryId,
  });

  final String id;
  final String name;
  final String code;
  final bool forSelf;
  final String section;
  final String requestedBy;
  final int? age;
  final String? suggestedCategoryId;

  factory PendingPlayerRequest.fromJson(Map<String, dynamic> json) => PendingPlayerRequest(
        id: json['id'] as String,
        name: json['name'] as String,
        code: json['code'] as String,
        forSelf: json['for_self'] as bool? ?? true,
        section: json['section'] as String,
        requestedBy: json['requested_by'] as String,
        age: json['age'] as int?,
        suggestedCategoryId: json['suggested_category'] as String?,
      );
}

class ClubCategory {
  const ClubCategory({required this.id, required this.code, required this.name});

  final String id;
  final String code;
  final String name;

  factory ClubCategory.fromJson(Map<String, dynamic> json) =>
      ClubCategory(id: json['id'] as String, code: json['code'] as String, name: json['name'] as String);
}
