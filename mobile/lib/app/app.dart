import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../features/account/presentation/account_page.dart';
import '../features/auth/application/session_controller.dart';
import '../features/auth/presentation/account_created_page.dart';
import '../features/splash/presentation/splash_page.dart';
import 'theme.dart';

class EmmApp extends StatelessWidget {
  const EmmApp({super.key, this.googleFonts = true});

  /// Désactivé dans les tests (pas d'accès internet pour télécharger les polices).
  final bool googleFonts;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'EMM Mobile',
      debugShowCheckedModeBanner: false,
      theme: buildEmmTheme(googleFonts: googleFonts),
      home: const _SessionGate(),
    );
  }
}

/// Aiguillage selon l'état de connexion :
/// - inconnu (démarrage) → écran d'attente
/// - déconnecté → splash (Se connecter / Créer mon compte)
/// - juste inscrit → « Compte créé » (identifiant + Mon ID)
/// - connecté → Mon compte (en attendant l'accueil complet de l'app)
class _SessionGate extends ConsumerWidget {
  const _SessionGate();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    ref.listen<SessionState>(sessionProvider, (previous, next) {
      // Revenir à la racine quand on se connecte ou se déconnecte (ferme les écrans ouverts)
      if (previous?.status != next.status) {
        Navigator.of(context).popUntil((route) => route.isFirst);
      }
      final notice = next.notice;
      if (notice != null && notice != previous?.notice) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(notice)));
      }
    });

    final session = ref.watch(sessionProvider);
    return switch (session.status) {
      SessionStatus.unknown => const _Loading(),
      SessionStatus.signedOut => const SplashPage(),
      SessionStatus.signedIn when session.justRegistered => const AccountCreatedPage(),
      SessionStatus.signedIn => const AccountPage(),
    };
  }
}

class _Loading extends StatelessWidget {
  const _Loading();

  @override
  Widget build(BuildContext context) =>
      const Scaffold(body: Center(child: CircularProgressIndicator(color: EmmColors.gold500)));
}
