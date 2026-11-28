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
  /// Navigateur et PC (tests) sont rangés dans « web ».
  static String get platform => switch (defaultTargetPlatform) {
        _ when kIsWeb => 'web',
        TargetPlatform.iOS => 'ios',
        TargetPlatform.android => 'android',
        _ => 'web',
      };

  static String get deviceName => switch (defaultTargetPlatform) {
        _ when kIsWeb => 'Navigateur',
        TargetPlatform.iOS => 'iPhone',
        TargetPlatform.android => 'Android',
        TargetPlatform.windows => 'Windows',
        _ => 'Ordinateur',
      };
}
