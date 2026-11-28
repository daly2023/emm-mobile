import 'package:flutter/material.dart';

import '../../../app/theme.dart';

class EmmTab {
  const EmmTab({required this.label, required this.icon});

  final String label;
  final IconData icon;
}

/// Barre d'onglets de la maquette : flottante, arrondie, avec le blason au centre.
/// [tabs] contient 4 onglets : 2 à gauche du blason, 2 à droite.
class EmmTabBar extends StatelessWidget {
  const EmmTabBar({
    super.key,
    required this.tabs,
    required this.currentIndex,
    required this.onTap,
    required this.onCrestTap,
  }) : assert(tabs.length == 4);

  final List<EmmTab> tabs;
  final int currentIndex;
  final ValueChanged<int> onTap;
  final VoidCallback onCrestTap;

  @override
  Widget build(BuildContext context) {
    Widget tab(int index) {
      final selected = index == currentIndex;
      final color = selected ? Colors.white : EmmColors.ink400;
      return Expanded(
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: () => onTap(index),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              AnimatedContainer(
                duration: const Duration(milliseconds: 200),
                width: selected ? 18 : 0,
                height: 3,
                margin: const EdgeInsets.only(bottom: 5),
                decoration: BoxDecoration(color: EmmColors.gold500, borderRadius: BorderRadius.circular(2)),
              ),
              Icon(tabs[index].icon, color: color, size: 22),
              const SizedBox(height: 3),
              Text(
                tabs[index].label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(color: color, fontSize: 10.5, fontWeight: selected ? FontWeight.w800 : FontWeight.w600),
              ),
            ],
          ),
        ),
      );
    }

    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(14, 0, 14, 10),
        // Centrée et limitée en largeur (lisible dans Chrome comme sur téléphone)
        child: Align(
          alignment: Alignment.bottomCenter,
          heightFactor: 1,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 460),
          child: SizedBox(
            height: 78,
            child: Stack(
              clipBehavior: Clip.none,
              alignment: Alignment.bottomCenter,
              children: [
                Container(
                  height: 66,
                  decoration: BoxDecoration(
                    color: EmmColors.navy800,
                    borderRadius: BorderRadius.circular(24),
                    border: Border.all(color: Colors.white.withValues(alpha: .08)),
                    boxShadow: const [BoxShadow(color: Colors.black54, blurRadius: 24, offset: Offset(0, 8))],
                  ),
                  child: Row(children: [tab(0), tab(1), const SizedBox(width: 72), tab(2), tab(3)]),
                ),
                Positioned(
                  top: 0,
                  child: GestureDetector(
                    onTap: onCrestTap,
                    child: Container(
                      width: 62,
                      height: 62,
                      padding: const EdgeInsets.all(4),
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        gradient: EmmColors.goldGradient,
                        boxShadow: [BoxShadow(color: EmmColors.gold500.withValues(alpha: .4), blurRadius: 16)],
                      ),
                      child: Container(
                        decoration: const BoxDecoration(shape: BoxShape.circle, color: Colors.white),
                        padding: const EdgeInsets.all(6),
                        child: Image.asset('assets/images/crest.png', fit: BoxFit.contain),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
        ),
      ),
    );
  }
}
