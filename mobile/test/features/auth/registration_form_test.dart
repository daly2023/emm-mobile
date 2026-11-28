import 'package:emm/features/auth/domain/registration_form.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  RegistrationForm form({String? email, String? phone, bool isPlayer = false}) => RegistrationForm(
        firstName: 'Ahmed',
        lastName: 'Ben Salem',
        birthDate: DateTime(1998, 3, 4),
        gender: 'M',
        password: 'Mahdia-2026!',
        acceptTerms: true,
        email: email,
        phone: phone,
        isPlayer: isPlayer,
        playerSection: 'FB',
      );

  test('e-mail et téléphone vides sont envoyés comme absents', () {
    final json = form(email: '  ', phone: '').toJson();
    expect(json['email'], isNull);
    expect(json['phone'], isNull);
  });

  test('la date est envoyée au format AAAA-MM-JJ', () {
    expect(form().toJson()['birth_date'], '1998-03-04');
  });

  test('la section n\'est envoyée que pour un joueur', () {
    expect(form().toJson()['player_section'], isNull);
    expect(form(isPlayer: true).toJson()['player_section'], 'FB');
  });
}
