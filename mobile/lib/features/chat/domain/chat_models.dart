/// Modèles de la messagerie (API /api/v1/conversations/).
library;

class ConversationSummary {
  const ConversationSummary({
    required this.id,
    required this.kind,
    required this.title,
    required this.subtitle,
    required this.unread,
    required this.canPost,
    this.lastMessage,
    this.lastSender,
    this.lastAt,
  });

  final String id;

  /// group (groupe de catégorie) ou staff (Administration ↔ staff).
  final String kind;
  final String title;
  final String subtitle;
  final int unread;
  final bool canPost;
  final String? lastMessage;
  final String? lastSender;
  final DateTime? lastAt;

  bool get isAdminChannel => kind == 'staff';

  factory ConversationSummary.fromJson(Map<String, dynamic> json) {
    final last = json['last_message'] as Map<String, dynamic>?;
    return ConversationSummary(
      id: json['id'] as String,
      kind: json['kind'] as String,
      title: json['title'] as String,
      subtitle: (json['subtitle'] as String?) ?? '',
      unread: json['unread'] as int? ?? 0,
      canPost: json['can_post'] as bool? ?? false,
      lastMessage: last?['body'] as String?,
      lastSender: last?['sender_name'] as String?,
      lastAt: last == null ? null : DateTime.parse(last['created_at'] as String),
    );
  }
}

class ChatMessage {
  const ChatMessage({
    required this.id,
    required this.body,
    required this.isMine,
    required this.createdAtRaw,
    this.senderName,
    this.isSystem = false,
  });

  final String id;
  final String body;
  final bool isMine;
  final String? senderName;
  final bool isSystem;

  /// Date exacte renvoyée par le serveur : sert à demander « les messages après celui-ci ».
  final String createdAtRaw;

  DateTime get createdAt => DateTime.parse(createdAtRaw).toLocal();

  factory ChatMessage.fromJson(Map<String, dynamic> json) {
    final sender = json['sender'] as Map<String, dynamic>?;
    return ChatMessage(
      id: json['id'] as String,
      body: json['body'] as String,
      isMine: json['is_mine'] as bool? ?? false,
      senderName: sender?['name'] as String?,
      isSystem: json['kind'] == 'system',
      createdAtRaw: json['created_at'] as String,
    );
  }
}
