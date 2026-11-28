import 'package:flutter/material.dart';

import '../../../app/theme.dart';
import '../../../core/widgets/emm_button.dart';
import '../../auth/presentation/login_page.dart';
import '../../auth/presentation/register_page.dart';

/// Écran 01 · Splash : bienvenue, puis « Se connecter » ou « Créer mon compte ».
class SplashPage extends StatelessWidget {
  const SplashPage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(
          gradient: RadialGradient(
            center: Alignment(0, -.35),
            radius: 1.1,
            colors: [EmmColors.navy700, EmmColors.navy900, EmmColors.navy950],
          ),
        ),
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 460),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 24),
                child: Column(
                  children: [
                    const Spacer(),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                      decoration: BoxDecoration(gradient: EmmColors.goldGradient, borderRadius: BorderRadius.circular(20)),
                      child: const Text(
                        'ÉDITION OR · 90 ANS',
                        style: TextStyle(color: EmmColors.navy900, fontWeight: FontWeight.w900, fontSize: 11, letterSpacing: 2),
                      ),
                    ),
                    const SizedBox(height: 18),
                    SizedBox(
                      height: 190,
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Image.asset('assets/images/crest.png', height: 180),
                          Image.asset('assets/images/snoubri.png', height: 150),
                        ],
                      ),
                    ),
                    const SizedBox(height: 18),
                    const Text(
                      'EL MAKAREM DE MAHDIA',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900, letterSpacing: .5),
                    ),
                    const SizedBox(height: 6),
                    const Text(
                      'وصية الأجداد · المكارم جمعية البلاد',
                      textDirection: TextDirection.rtl,
                      style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: EmmColors.gold300),
                    ),
                    const SizedBox(height: 6),
                    const Text(
                      'MAHDOIS · JUSQU\'AU BOUT DES DOIGTS',
                      style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, letterSpacing: 1.5, color: EmmColors.ink200),
                    ),
                    const Spacer(),
                    EmmButton(
                      label: 'Se connecter',
                      onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const LoginPage())),
                    ),
                    const SizedBox(height: 10),
                    EmmButton(
                      label: 'Créer mon compte',
                      style: EmmButtonStyle.ghost,
                      onPressed: () =>
                          Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const RegisterPage())),
                    ),
                    const SizedBox(height: 14),
                    const Text('FR · الدارجة (bientôt)', style: TextStyle(fontSize: 11, color: EmmColors.ink400)),
                    const SizedBox(height: 18),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
