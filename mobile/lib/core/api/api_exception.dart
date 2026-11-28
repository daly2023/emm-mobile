import 'package:dio/dio.dart';

/// Erreur renvoyée par l'API, au format unique du back-end :
///   {"code": "invalid", "message": "…", "fields": {"phone": ["…"]}}
class ApiException implements Exception {
  ApiException({required this.code, required this.message, this.fields = const {}, this.statusCode});

  final String code;
  final String message;

  /// Erreurs par champ du formulaire : {"phone": "Numéro déjà utilisé."}
  final Map<String, String> fields;
  final int? statusCode;

  bool get isNetworkError => code == 'network';

  factory ApiException.fromDio(DioException error) {
    final response = error.response;
    if (response == null) {
      return ApiException(
        code: 'network',
        message: 'Impossible de joindre le serveur. Vérifie ta connexion (ou que le back-end tourne).',
      );
    }
    final data = response.data;
    if (data is Map && data['code'] is String) {
      return ApiException(
        code: data['code'] as String,
        message: (data['message'] ?? '').toString(),
        fields: _parseFields(data['fields']),
        statusCode: response.statusCode,
      );
    }
    return ApiException(
      code: 'server_error',
      message: 'Le serveur a rencontré un problème. Réessaie dans un instant.',
      statusCode: response.statusCode,
    );
  }

  static Map<String, String> _parseFields(Object? raw) {
    if (raw is! Map) return const {};
    final result = <String, String>{};
    raw.forEach((key, value) {
      if (value is List && value.isNotEmpty) {
        result[key.toString()] = value.first.toString();
      } else if (value is Map) {
        // Erreur dans un sous-objet (ex. "device") : on garde le premier message
        final nested = _parseFields(value);
        if (nested.isNotEmpty) result[key.toString()] = nested.values.first;
      } else if (value != null) {
        result[key.toString()] = value.toString();
      }
    });
    return result;
  }

  @override
  String toString() => 'ApiException($code, $message)';
}
