/// Modèles des groupes du coach (API /api/v1/groups/).
library;

class CategoryOption {
  const CategoryOption({required this.id, required this.code, required this.name, required this.section});

  final String id;
  final String code;
  final String name;
  final String section;

  String get label => '$name $code · ${section == 'FB' ? 'Football' : 'Handball'}';

  factory CategoryOption.fromJson(Map<String, dynamic> json) => CategoryOption(
        id: json['id'] as String,
        code: json['code'] as String,
        name: json['name'] as String,
        section: json['section'] as String,
      );
}

class GroupSummary {
  const GroupSummary({
    required this.id,
    required this.title,
    required this.category,
    required this.season,
    required this.playersCount,
    required this.canManage,
    required this.isReadOnly,
    required this.myRole,
  });

  final String id;
  final String title;
  final CategoryOption category;
  final String season;
  final int playersCount;
  final bool canManage;
  final bool isReadOnly;

  /// staff, player ou parent.
  final String myRole;

  factory GroupSummary.fromJson(Map<String, dynamic> json) => GroupSummary(
        id: json['id'] as String,
        title: json['title'] as String,
        category: CategoryOption.fromJson(json['category'] as Map<String, dynamic>),
        season: json['season'] as String,
        playersCount: json['players_count'] as int,
        canManage: json['can_manage'] as bool,
        isReadOnly: json['is_read_only'] as bool? ?? false,
        myRole: json['my_role'] as String? ?? 'staff',
      );
}

class GroupPlayer {
  const GroupPlayer({
    required this.playerId,
    required this.firstName,
    required this.lastName,
    required this.isUpgraded,
    required this.hasAccount,
    this.category,
  });

  final String playerId;
  final String firstName;
  final String lastName;
  final String? category;
  final bool isUpgraded;

  /// Faux pour un enfant géré par ses parents.
  final bool hasAccount;

  String get fullName => '$firstName $lastName';
  String get initials => '${firstName.isNotEmpty ? firstName[0] : ''}${lastName.isNotEmpty ? lastName[0] : ''}'.toUpperCase();

  factory GroupPlayer.fromJson(Map<String, dynamic> json) => GroupPlayer(
        playerId: json['player_id'] as String,
        firstName: json['first_name'] as String,
        lastName: json['last_name'] as String,
        category: json['category'] as String?,
        isUpgraded: json['is_upgraded'] as bool? ?? false,
        hasAccount: json['has_account'] as bool? ?? true,
      );
}

class PendingInvitation {
  const PendingInvitation({required this.id, required this.name});

  final String id;
  final String name;

  factory PendingInvitation.fromJson(Map<String, dynamic> json) =>
      PendingInvitation(id: json['id'] as String, name: json['name'] as String);
}

class GroupDetail {
  const GroupDetail({required this.summary, required this.players, required this.pendingInvitations});

  final GroupSummary summary;
  final List<GroupPlayer> players;
  final List<PendingInvitation> pendingInvitations;

  factory GroupDetail.fromJson(Map<String, dynamic> json) => GroupDetail(
        summary: GroupSummary.fromJson(json),
        players: [for (final p in json['players'] as List) GroupPlayer.fromJson(p as Map<String, dynamic>)],
        pendingInvitations: [
          for (final i in (json['pending_invitations'] as List? ?? const []))
            PendingInvitation.fromJson(i as Map<String, dynamic>),
        ],
      );
}

/// Résultat de l'aperçu (ou de l'ajout) d'un ID membre.
class AdditionPlan {
  const AdditionPlan({required this.outcome, required this.allowed, required this.message, required this.name, this.category, this.playerId});

  /// register, add, upgrade, invite, already_member, already_invited, refused_older,
  /// refused_section, not_found.
  final String outcome;
  final bool allowed;
  final String message;
  final String name;
  final String? category;
  final String? playerId;

  factory AdditionPlan.fromJson(Map<String, dynamic> json) => AdditionPlan(
        outcome: json['outcome'] as String,
        allowed: json['allowed'] as bool,
        message: json['message'] as String,
        name: (json['name'] as String?) ?? '',
        category: json['category'] as String?,
        playerId: json['player_id'] as String?,
      );
}

/// Proposition reçue par un supporter : « Le coach veut t'ajouter comme joueur ».
class GroupInvitation {
  const GroupInvitation({required this.id, required this.group, required this.category, required this.section, this.invitedBy});

  final String id;
  final String group;
  final String category;
  final String section;
  final String? invitedBy;

  factory GroupInvitation.fromJson(Map<String, dynamic> json) => GroupInvitation(
        id: json['id'] as String,
        group: json['group'] as String,
        category: json['category'] as String,
        section: json['section'] as String,
        invitedBy: json['invited_by'] as String?,
      );
}
