import 'package:flutter/material.dart';

import '../../app/theme.dart';

/// Encadré d'information de la maquette. [warning] = encadré doré (ex. récupération du compte).
class EmmNote extends StatelessWidget {
  const EmmNote({super.key, required this.child, this.icon = Icons.lock_outline, this.warning = false});

  final Widget child;
  final IconData icon;
  final bool warning;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: warning ? EmmColors.gold300.withValues(alpha: .07) : Colors.transparent,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: warning ? EmmColors.gold300.withValues(alpha: .55) : Colors.white.withValues(alpha: .18),
        ),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 16, color: EmmColors.gold300),
          const SizedBox(width: 8),
          Expanded(
            child: DefaultTextStyle.merge(
              style: const TextStyle(fontSize: 12, height: 1.5, color: EmmColors.ink200),
              child: child,
            ),
          ),
        ],
      ),
    );
  }
}

/// Bandeau rouge pour une erreur générale renvoyée par l'API.
class EmmErrorBanner extends StatelessWidget {
  const EmmErrorBanner(this.message, {super.key});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0x1FE53935),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0x80E53935)),
      ),
      child: Row(
        children: [
          const Icon(Icons.error_outline, color: EmmColors.danger, size: 18),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              message,
              style: const TextStyle(color: Color(0xFFFFB3A3), fontWeight: FontWeight.w700, fontSize: 13),
            ),
          ),
        ],
      ),
    );
  }
}

/// Titre de section avec la barre dorée de la maquette.
class EmmSectionTitle extends StatelessWidget {
  const EmmSectionTitle(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 22, bottom: 10),
      child: Row(
        children: [
          Container(width: 3, height: 16, decoration: BoxDecoration(color: EmmColors.gold500, borderRadius: BorderRadius.circular(2))),
          const SizedBox(width: 8),
          // Un titre long passe à la ligne au lieu de déborder
          Flexible(child: Text(text, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900))),
        ],
      ),
    );
  }
}

/// Ligne « libellé ……… valeur » (écran 33).
class EmmInfoRow extends StatelessWidget {
  const EmmInfoRow({super.key, required this.label, required this.trailing});

  final String label;
  final Widget trailing;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 13),
      decoration: BoxDecoration(border: Border(bottom: BorderSide(color: Colors.white.withValues(alpha: .07)))),
      child: Row(
        children: [
          Expanded(child: Text(label, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13))),
          trailing,
        ],
      ),
    );
  }
}
