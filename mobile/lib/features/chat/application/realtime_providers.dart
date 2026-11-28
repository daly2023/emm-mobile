import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/config.dart';
import '../../../core/realtime/realtime_client.dart';
import '../../auth/application/session_controller.dart';

/// La connexion temps réel de l'app (démarrée par la structure de l'app après connexion).
final realtimeProvider = Provider<RealtimeClient>((ref) {
  final client = RealtimeClient(
    baseUrl: AppConfig.apiUrl,
    storage: ref.read(tokenStorageProvider),
    // Une requête authentifiée suffit : le client API renouvelle le token s'il a expiré.
    onUnauthorized: () => ref.read(authApiProvider).me(),
  );
  ref.onDispose(client.stop);
  return client;
});

/// Les événements poussés par le serveur, à écouter dans les écrans.
final realtimeEventsProvider = StreamProvider<Map<String, dynamic>>((ref) => ref.watch(realtimeProvider).events);
