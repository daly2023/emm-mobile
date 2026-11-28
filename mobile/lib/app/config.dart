import 'package:flutter/foundation.dart';

/// Configuration de l'app.
///
/// L'adresse de l'API peut être changée au lancement :
///   flutter run -d chrome --dart-define=API_URL=http://127.0.0.1:8000
class AppConfig {
  static const appVersion = '0.1.0';

  static const _apiUrlFromEnv = String.fromEnvironment('API_URL');

  /// Sur le PC (Chrome) : le serveur Django local.
  /// Dans l'émulateur Android : 10.0.2.2 désigne le PC qui le fait tourner.
  static String get apiUrl {
    if (_apiUrlFromEnv.isNotEmpty) return _apiUrlFromEnv;
    if (kIsWeb) return 'http://127.0.0.1:8000';
    if (defaultTargetPlatform == TargetPlatform.android) return 'http://10.0.2.2:8000';
    return 'http://127.0.0.1:8000';
  }

  /// Type d'appareil envoyé au serveur (liste « Mes appareils »).
  static String get platform {
    if (kIsWeb) return 'web';
    return defaultTargetPlatform == TargetPlatform.iOS ? 'ios' : 'android';
  }

  static String get deviceName {
    if (kIsWeb) return 'Navigateur';
    return defaultTargetPlatform == TargetPlatform.iOS ? 'iPhone' : 'Android';
  }
}
