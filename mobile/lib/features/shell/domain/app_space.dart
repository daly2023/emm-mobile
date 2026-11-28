import 'package:flutter/material.dart';

import '../../auth/domain/capabilities.dart';

/// Les espaces de l'app (§9.2). Chacun a sa propre barre d'onglets.
/// Tout le monde a l'espace supporter ; le staff et l'équipe admin en ont un de plus.
enum AppSpace {
  supporter('Supporter', Icons.favorite_rounded),
  staff('Staff', Icons.sports_rounded),
  admin('Administration', Icons.admin_panel_settings_rounded);

  const AppSpace(this.label, this.icon);

  final String label;
  final IconData icon;

  /// Espaces accessibles, du plus « métier » au plus général.
  static List<AppSpace> availableFor(Capabilities caps) => [
        if (caps.isAdmin) AppSpace.admin,
        if (caps.isStaff) AppSpace.staff,
        AppSpace.supporter,
      ];
}
