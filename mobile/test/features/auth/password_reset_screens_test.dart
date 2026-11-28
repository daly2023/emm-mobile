import 'package:emm/app/theme.dart';
import 'package:emm/features/auth/application/session_controller.dart';
import 'package:emm/features/auth/presentation/forgot_password_page.dart';
import 'package:emm/features/auth/presentation/login_page.dart';
import 'package:emm/features/auth/presentation/reset_password_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'screens_test.dart' show MemoryTokenStorage;

Widget _app(Widget home) => ProviderScope(
      overrides: [tokenStorageProvider.overrideWithValue(MemoryTokenStorage())],
      child: MaterialApp(theme: buildEmmTheme(googleFonts: false), home: home),
    );

void main() {
  testWidgets('« Mot de passe oublié ? » ouvre l\'écran de récupération avec l\'identifiant', (tester) async {
    await tester.pumpWidget(_app(const LoginPage()));
    await tester.enterText(find.byType(TextFormField).first, 'sami.trabelsi');
    await tester.tap(find.text('Mot de passe oublié ?'));
    await tester.pumpAndSettle();

    expect(find.text('Récupérer mon compte'), findsOneWidget);
    // L'identifiant tapé à la connexion est repris dans l'écran de récupération
    expect(
      find.descendant(of: find.byType(ForgotPasswordPage), matching: find.text('sami.trabelsi')),
      findsOneWidget,
    );
    expect(find.text('Par e-mail'), findsOneWidget);
  });

  testWidgets('le nouveau mot de passe doit être saisi deux fois à l\'identique', (tester) async {
    // Écran haut, pour que tous les champs soient construits
    tester.view.physicalSize = const Size(800, 2400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(_app(const ResetPasswordPage(identifier: 'ahmed.bensalem', serverMessage: 'Code envoyé.')));
    final fields = find.byType(TextFormField);
    await tester.enterText(fields.at(0), '12345'); // code trop court
    await tester.enterText(fields.at(1), 'Makarem-Or-1937');
    await tester.enterText(fields.at(2), 'Autre-Chose-2026');
    await tester.ensureVisible(find.text('Enregistrer'));
    await tester.tap(find.text('Enregistrer'));
    await tester.pump();

    expect(find.text('Le code a 6 chiffres.'), findsOneWidget);
    expect(find.text('Les deux mots de passe sont différents.'), findsOneWidget);
  });
}
