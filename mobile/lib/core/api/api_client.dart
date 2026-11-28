import 'package:dio/dio.dart';

import '../auth/token_storage.dart';

/// Client HTTP de l'API EMM.
///
/// - Ajoute le token d'accès à chaque requête.
/// - Si le serveur répond 401 (token d'accès expiré, il dure 15 min), il renouvelle
///   les tokens avec le refresh puis rejoue la requête, sans que l'utilisateur ne voie rien.
/// - Si le renouvellement échoue (refresh expiré ou appareil déconnecté à distance),
///   il vide les tokens et prévient l'app ([onSessionExpired]).
class ApiClient {
  ApiClient({required String baseUrl, required this.storage, required this.onSessionExpired})
      : dio = Dio(_options(baseUrl)),
        _plain = Dio(_options(baseUrl)) {
    dio.interceptors.add(
      QueuedInterceptorsWrapper(onRequest: _attachToken, onError: _refreshOnUnauthorized),
    );
  }

  /// Marqueur à mettre sur les requêtes qui n'envoient pas de token (inscription, connexion…).
  static final Options public = Options(extra: {'public': true});

  final Dio dio;
  final TokenStorage storage;
  final void Function() onSessionExpired;

  /// Client sans intercepteur, pour le renouvellement et la requête rejouée.
  final Dio _plain;

  static BaseOptions _options(String baseUrl) => BaseOptions(
        baseUrl: baseUrl,
        connectTimeout: const Duration(seconds: 10),
        receiveTimeout: const Duration(seconds: 20),
        contentType: Headers.jsonContentType,
        headers: {'Accept-Language': 'fr'},
      );

  Future<void> _attachToken(RequestOptions options, RequestInterceptorHandler handler) async {
    if (options.extra['public'] != true) {
      final tokens = await storage.read();
      if (tokens != null) options.headers['Authorization'] = 'Bearer ${tokens.access}';
    }
    handler.next(options);
  }

  Future<void> _refreshOnUnauthorized(DioException error, ErrorInterceptorHandler handler) async {
    final request = error.requestOptions;
    final unauthorized = error.response?.statusCode == 401;
    if (!unauthorized || request.extra['public'] == true || request.extra['retried'] == true) {
      return handler.next(error);
    }

    final tokens = await storage.read();
    if (tokens == null) return handler.next(error);

    // 1. Renouveler les tokens
    final Tokens fresh;
    try {
      final response = await _plain.post<Map<String, dynamic>>(
        '/api/v1/auth/refresh/',
        data: {'refresh': tokens.refresh},
      );
      fresh = Tokens(
        access: response.data!['access'] as String,
        refresh: response.data!['refresh'] as String,
      );
      await storage.save(fresh);
    } on DioException catch (refreshError) {
      // Pas de réseau : on garde la session, la personne réessaiera.
      if (refreshError.response == null) return handler.next(error);
      await storage.clear();
      onSessionExpired();
      return handler.next(error);
    }

    // 2. Rejouer la requête d'origine avec le nouveau token
    request.headers['Authorization'] = 'Bearer ${fresh.access}';
    request.extra['retried'] = true;
    try {
      return handler.resolve(await _plain.fetch(request));
    } on DioException catch (retryError) {
      return handler.next(retryError);
    }
  }
}
