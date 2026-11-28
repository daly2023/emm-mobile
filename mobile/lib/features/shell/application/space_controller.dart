import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../auth/application/session_controller.dart';
import '../domain/app_space.dart';

/// Espaces accessibles à la personne connectée, d'après ses droits.
final availableSpacesProvider = Provider<List<AppSpace>>(
  (ref) => AppSpace.availableFor(ref.watch(sessionProvider.select((s) => s.capabilities))),
);

/// Espace affiché. Par défaut : le plus « métier » (admin, sinon staff, sinon supporter).
/// Un coach qui est aussi supporter peut changer d'espace depuis son profil.
final currentSpaceProvider = NotifierProvider<SpaceController, AppSpace>(SpaceController.new);

class SpaceController extends Notifier<AppSpace> {
  AppSpace? _chosen;

  @override
  AppSpace build() {
    final available = ref.watch(availableSpacesProvider);
    // Si l'espace choisi n'est plus accessible (rôle retiré), on revient au premier.
    if (_chosen != null && available.contains(_chosen)) return _chosen!;
    _chosen = null;
    return available.first;
  }

  void choose(AppSpace space) {
    if (!ref.read(availableSpacesProvider).contains(space)) return;
    _chosen = space;
    state = space;
  }
}
