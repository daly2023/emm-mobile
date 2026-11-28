import 'package:flutter/material.dart';

import '../../app/theme.dart';
import 'emm_brand.dart';

/// Écran d'attente propre pour un onglet pas encore construit.
/// [screenRef] renvoie aux écrans de la maquette (ex. « écrans 05 »).
class ComingSoonPage extends StatelessWidget {
  const ComingSoonPage({
    super.key,
    required this.title,
    required this.icon,
    required this.description,
    this.items = const [],
    this.screenRef,
  });

  final String title;
  final IconData icon;
  final String description;

  /// Ce que l'écran contiendra.
  final List<String> items;
  final String? screenRef;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: EmmScreenBody(
        children: [
          const SizedBox(height: 24),
          Center(child: EmmBigIcon(icon: icon)),
          const SizedBox(height: 16),
          Text(title, textAlign: TextAlign.center, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w900)),
          const SizedBox(height: 6),
          Text(description, textAlign: TextAlign.center, style: const TextStyle(color: EmmColors.ink200, height: 1.5)),
          const SizedBox(height: 20),
          Center(
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              decoration: BoxDecoration(gradient: EmmColors.goldGradient, borderRadius: BorderRadius.circular(20)),
              child: const Text(
                'BIENTÔT',
                style: TextStyle(color: EmmColors.navy900, fontWeight: FontWeight.w900, fontSize: 11, letterSpacing: 2),
              ),
            ),
          ),
          if (items.isNotEmpty) ...[
            const SizedBox(height: 24),
            for (final item in items)
              Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(14)),
                child: Row(
                  children: [
                    const Icon(Icons.schedule_rounded, size: 18, color: EmmColors.gold300),
                    const SizedBox(width: 10),
                    Expanded(child: Text(item, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13))),
                  ],
                ),
              ),
          ],
          if (screenRef != null) ...[
            const SizedBox(height: 16),
            Text('Maquette : $screenRef', textAlign: TextAlign.center, style: const TextStyle(fontSize: 11, color: EmmColors.ink400)),
          ],
        ],
      ),
    );
  }
}
