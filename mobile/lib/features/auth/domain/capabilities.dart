/// Ce que la personne connectée peut voir dans l'app (GET /api/v1/me/capabilities/, §5.6).
///
/// Sert UNIQUEMENT à l'affichage (onglets, boutons). Le serveur revérifie chaque action.
class Capabilities {
  const Capabilities({
    this.roles = const [],
    this.isPlayer = false,
    this.playerCategory,
    this.playerId,
    this.children = const [],
    this.permissions = const {},
    this.features = const {},
  });

  /// Aucun droit particulier : simple supporter.
  static const empty = Capabilities();

  /// Codes des rôles actifs (coach, admin…).
  final List<String> roles;
  final bool isPlayer;
  final String? playerCategory;
  final String? playerId;

  /// ID joueur des enfants liés.
  final List<String> children;

  /// Codes des permissions (attendance.mark…).
  final Set<String> permissions;

  /// Modules allumés (news, store, chat…).
  final Set<String> features;

  bool can(String permission) => permissions.contains(permission);
  bool hasFeature(String feature) => features.contains(feature);
  bool get isParent => children.isNotEmpty;

  /// Encadre des joueurs : coach, staff, responsable de section.
  bool get isStaff => can('chat.manage_group') || can('attendance.mark') || can('sessions.manage');

  /// Équipe admin du club (pas le compte technique Django).
  bool get isAdmin =>
      roles.contains('admin') || roles.contains('directeur') || can('accounts.view') || can('roles.assign');

  factory Capabilities.fromJson(Map<String, dynamic> json) {
    final player = json['player'] as Map<String, dynamic>?;
    return Capabilities(
      roles: [for (final r in (json['roles'] as List? ?? const [])) (r as Map<String, dynamic>)['role'] as String],
      isPlayer: json['is_player'] as bool? ?? false,
      playerCategory: player?['category'] as String?,
      playerId: player?['player_id'] as String?,
      children: [for (final c in (json['children'] as List? ?? const [])) c as String],
      permissions: (json['permissions'] as Map<String, dynamic>? ?? const {}).keys.toSet(),
      features: {for (final f in (json['features'] as List? ?? const [])) f as String},
    );
  }
}
