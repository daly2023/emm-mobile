/// Profil de la personne connectée (GET /api/v1/me/).
class UserProfile {
  const UserProfile({
    required this.id,
    required this.username,
    required this.memberCode,
    required this.firstName,
    required this.lastName,
    this.birthDate,
    this.gender,
    this.email,
    this.isEmailVerified = false,
    this.phone,
    this.isPhoneVerified = false,
    this.playerRequestStatus,
  });

  final String id;

  /// Identifiant de connexion généré (ex. ahmed.bensalem).
  final String username;

  /// ID membre à donner au coach (ex. M-482137).
  final String memberCode;
  final String firstName;
  final String lastName;
  final String? birthDate;
  final String? gender;
  final String? email;
  final bool isEmailVerified;
  final String? phone;
  final bool isPhoneVerified;

  /// Statut de la demande « Je suis joueur du club » : pending, accepted, rejected… ou null.
  final String? playerRequestStatus;

  String get fullName => '$firstName $lastName';
  bool get isFemale => gender == 'F';
  bool get hasRecoveryContact => email != null || phone != null;
  bool get hasPendingPlayerRequest => playerRequestStatus == 'pending';

  factory UserProfile.fromJson(Map<String, dynamic> json) => UserProfile(
        id: json['id'] as String,
        username: json['username'] as String,
        memberCode: json['member_code'] as String,
        firstName: json['first_name'] as String,
        lastName: json['last_name'] as String,
        birthDate: json['birth_date'] as String?,
        gender: json['gender'] as String?,
        email: json['email'] as String?,
        isEmailVerified: json['is_email_verified'] as bool? ?? false,
        phone: json['phone'] as String?,
        isPhoneVerified: json['is_phone_verified'] as bool? ?? false,
        playerRequestStatus: json['player_request_status'] as String?,
      );
}
