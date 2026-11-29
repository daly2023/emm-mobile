/// Notifications du club (API /api/v1/notifications/).
library;

class AppNotification {
  const AppNotification({
    required this.id,
    required this.kind,
    required this.title,
    required this.body,
    required this.sentAt,
    required this.isRead,
    this.data = const {},
  });

  final String id;

  /// attendance (présence), et plus tard : convocation, cotisation, actualité…
  final String kind;
  final String title;
  final String body;
  final DateTime sentAt;
  final bool isRead;

  /// Pour ouvrir le bon écran (ex. group_id pour une présence).
  final Map<String, dynamic> data;

  String? get groupId => data['group_id'] as String?;

  factory AppNotification.fromJson(Map<String, dynamic> json) => AppNotification(
        id: json['id'] as String,
        kind: json['kind'] as String,
        title: json['title'] as String,
        body: json['body'] as String,
        sentAt: DateTime.parse(json['sent_at'] as String).toLocal(),
        isRead: json['is_read'] as bool? ?? false,
        data: Map<String, dynamic>.from(json['data'] as Map? ?? const {}),
      );
}

class NotificationList {
  const NotificationList({required this.unread, required this.items});

  final int unread;
  final List<AppNotification> items;

  factory NotificationList.fromJson(Map<String, dynamic> json) => NotificationList(
        unread: json['unread'] as int? ?? 0,
        items: [for (final n in json['results'] as List) AppNotification.fromJson(n as Map<String, dynamic>)],
      );
}
