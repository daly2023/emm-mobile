import 'package:emm/app/app.dart';
import 'package:emm/app/theme.dart';
import 'package:emm/core/auth/token_storage.dart';
import 'package:emm/features/auth/application/session_controller.dart';
import 'package:emm/features/auth/presentation/login_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

/// Stockage en mémoire : pas de coffre-fort du téléphone pendant les tests.
class MemoryTokenStorage extends TokenStorage {
  Tokens? _tokens;

  @override
  Future<Tokens?> read() async => _tokens;

  @override
  Future<void> save(Tokens tokens) async => _tokens = tokens;

  @override
  Future<void> clear() async => _tokens = null;
}

void main() {
  testWidgets('sans session, l\'app ouvre le splash avec les deux boutons', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [tokenStorageProvider.overrideWithValue(MemoryTokenStorage())],
        child: const EmmApp(googleFonts: false),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Se connecter'), findsOneWidget);
    expect(find.text('Créer mon compte'), findsOneWidget);
  });

  testWidgets('la connexion vérifie les champs avant d\'appeler le serveur', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [tokenStorageProvider.overrideWithValue(MemoryTokenStorage())],
        child: MaterialApp(theme: buildEmmTheme(googleFonts: false), home: const LoginPage()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Identifiant, téléphone ou e-mail'), findsOneWidget);
    await tester.tap(find.text('Se connecter'));
    await tester.pump();
    expect(find.text('Champ obligatoire.'), findsNWidgets(2));
  });
}
