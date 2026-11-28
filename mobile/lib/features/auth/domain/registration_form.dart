/// Données de l'écran d'inscription (écran 03).
class RegistrationForm {
  const RegistrationForm({
    required this.firstName,
    required this.lastName,
    required this.birthDate,
    required this.gender,
    required this.password,
    required this.acceptTerms,
    this.email,
    this.phone,
    this.isPlayer = false,
    this.playerSection,
  });

  final String firstName;
  final String lastName;
  final DateTime birthDate;

  /// 'M' (Makarimiste) ou 'F' (Makarimista).
  final String gender;
  final String password;
  final bool acceptTerms;
  final String? email;
  final String? phone;
  final bool isPlayer;

  /// 'FB' ou 'HB' si [isPlayer].
  final String? playerSection;

  Map<String, dynamic> toJson() => {
        'first_name': firstName,
        'last_name': lastName,
        'birth_date': _date(birthDate),
        'gender': gender,
        'password': password,
        'accept_terms': acceptTerms,
        'email': (email?.trim().isEmpty ?? true) ? null : email!.trim(),
        'phone': (phone?.trim().isEmpty ?? true) ? null : phone!.trim(),
        'is_player': isPlayer,
        'player_section': isPlayer ? playerSection : null,
      };

  static String _date(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
}
