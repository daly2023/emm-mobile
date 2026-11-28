import 'package:flutter/material.dart';

import '../../app/theme.dart';

/// Blason officiel EMM avec son contour doré.
class EmmCrest extends StatelessWidget {
  const EmmCrest({super.key, this.size = 64});

  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      padding: EdgeInsets.all(size * .06),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(size * .28),
        boxShadow: [BoxShadow(color: EmmColors.cyan500.withValues(alpha: .25), blurRadius: 24, offset: const Offset(0, 10))],
        border: Border.all(color: EmmColors.gold500, width: 1.5),
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(size * .22),
        child: Image.asset('assets/images/crest.png', fit: BoxFit.contain),
      ),
    );
  }
}

/// Gros pictogramme rond des écrans « Compte créé », « Mot de passe »…
class EmmBigIcon extends StatelessWidget {
  const EmmBigIcon({super.key, required this.icon, this.gold = false});

  final IconData icon;
  final bool gold;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 72,
      height: 72,
      decoration: BoxDecoration(
        gradient: gold ? EmmColors.goldGradient : EmmColors.brandGradient,
        borderRadius: BorderRadius.circular(22),
      ),
      child: Icon(icon, size: 34, color: gold ? EmmColors.navy900 : Colors.white),
    );
  }
}

/// Boutons Google et Apple : visibles, mais pas encore branchés (comptes développeur à créer).
class SocialSignInButtons extends StatelessWidget {
  const SocialSignInButtons({super.key});

  void _soon(BuildContext context, String provider) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Connexion avec $provider : bientôt disponible.')),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        _SocialButton(
          background: Colors.white,
          foreground: const Color(0xFF1F1F1F),
          leading: const Text('G', style: TextStyle(color: Color(0xFF4285F4), fontWeight: FontWeight.w900, fontSize: 18)),
          label: 'Continuer avec Google',
          onTap: () => _soon(context, 'Google'),
        ),
        const SizedBox(height: 10),
        _SocialButton(
          background: Colors.black,
          foreground: Colors.white,
          leading: const Icon(Icons.apple, color: Colors.white, size: 22),
          label: 'Continuer avec Apple',
          onTap: () => _soon(context, 'Apple'),
        ),
      ],
    );
  }
}

class _SocialButton extends StatelessWidget {
  const _SocialButton({
    required this.background,
    required this.foreground,
    required this.leading,
    required this.label,
    required this.onTap,
  });

  final Color background;
  final Color foreground;
  final Widget leading;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: background,
      borderRadius: BorderRadius.circular(14),
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: onTap,
        child: SizedBox(
          height: 52,
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              leading,
              const SizedBox(width: 10),
              Text(label, style: TextStyle(color: foreground, fontWeight: FontWeight.w800, fontSize: 14)),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: foreground.withValues(alpha: .1),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text('BIENTÔT', style: TextStyle(color: foreground.withValues(alpha: .7), fontSize: 9, fontWeight: FontWeight.w900)),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Séparateur « ou ».
class OrDivider extends StatelessWidget {
  const OrDivider({super.key});

  @override
  Widget build(BuildContext context) {
    final line = Expanded(child: Container(height: 1, color: Colors.white.withValues(alpha: .1)));
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 18),
      child: Row(
        children: [
          line,
          const Padding(
            padding: EdgeInsets.symmetric(horizontal: 10),
            child: Text('ou', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: EmmColors.ink400)),
          ),
          line,
        ],
      ),
    );
  }
}

/// Mise en page commune des écrans : défilement + largeur limitée (lisible dans Chrome).
class EmmScreenBody extends StatelessWidget {
  const EmmScreenBody({super.key, required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 460),
          child: ListView(padding: const EdgeInsets.fromLTRB(20, 8, 20, 32), children: children),
        ),
      ),
    );
  }
}
