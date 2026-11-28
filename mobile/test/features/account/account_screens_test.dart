import 'package:emm/app/theme.dart';
import 'package:emm/features/account/presentation/change_password_page.dart';
import 'package:emm/features/account/presentation/edit_contact_page.dart';
import 'package:emm/features/account/presentation/verify_email_page.dart';
import 'package:emm/features/auth/application/session_controller.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import '../auth/screens_test.dart' show MemoryTokenStorage;

Future<void> _pump(WidgetTester tester, Widget page) async {
  tester.view.physicalSize = const Size(800, 2400);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [tokenStorageProvider.overrideWithValue(MemoryTokenStorage())],
      child: MaterialApp(theme: buildEmmTheme(googleFonts: false), home: page),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('modifier l\'e-mail : le champ est prérempli et on peut le retirer', (tester) async {
    await _pump(tester, const EditContactPage(kind: ContactKind.email, initialValue: 'ahmed@mail.tn'));
    expect(find.text('Mon e-mail'), findsOneWidget);
    expect(find.text('ahmed@mail.tn'), findsOneWidget);
    expect(find.text('Retirer cet e-mail'), findsOneWidget);
  });

  testWidgets('ajouter un téléphone : pas de bouton « retirer »', (tester) async {
    await _pump(tester, const EditContactPage(kind: ContactKind.phone));
    expect(find.text('Mon téléphone'), findsOneWidget);
    expect(find.text('Retirer ce numéro'), findsNothing);
  });

  testWidgets('vérification de l\'e-mail : le code doit avoir 6 chiffres', (tester) async {
    await _pump(tester, const VerifyEmailPage(sendOnOpen: false));
    await tester.enterText(find.byType(TextFormField), '123');
    await tester.tap(find.text('Vérifier'));
    await tester.pump();
    expect(find.text('Le code a 6 chiffres.'), findsOneWidget);
  });

  testWidgets('changer de mot de passe : les deux saisies doivent être identiques', (tester) async {
    await _pump(tester, const ChangePasswordPage());
    final fields = find.byType(TextFormField);
    await tester.enterText(fields.at(0), 'Ancien-2026!');
    await tester.enterText(fields.at(1), 'Makarem-Or-1937');
    await tester.enterText(fields.at(2), 'Autre-2026');
    await tester.tap(find.text('Enregistrer'));
    await tester.pump();
    expect(find.text('Les deux mots de passe sont différents.'), findsOneWidget);
  });
}
