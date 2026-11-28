/// Un appareil connecté au compte (écran 33, « Appareils connectés »).
class DeviceSession {
  const DeviceSession({
    required this.id,
    required this.name,
    required this.platform,
    required this.isCurrent,
    this.lastSeenAt,
  });

  final String id;
  final String name;
  final String platform;
  final bool isCurrent;
  final DateTime? lastSeenAt;

  String get label {
    if (name.isNotEmpty) return name;
    return switch (platform) { 'ios' => 'iPhone', 'android' => 'Android', _ => 'Navigateur' };
  }

  factory DeviceSession.fromJson(Map<String, dynamic> json) => DeviceSession(
        id: json['id'] as String,
        name: (json['name'] as String?) ?? '',
        platform: json['platform'] as String,
        isCurrent: json['is_current'] as bool? ?? false,
        lastSeenAt: json['last_seen_at'] == null ? null : DateTime.parse(json['last_seen_at'] as String),
      );
}
