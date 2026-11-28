import 'package:dio/dio.dart';

import '../../../app/config.dart';
import '../../../core/api/api_client.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/auth/token_storage.dart';
import '../domain/device_session.dart';
import '../domain/registration_form.dart';
import '../domain/user_profile.dart';

/// Résultat d'une inscription ou d'une connexion.
class Session {
  const Session({required this.user, required this.tokens});

  final UserProfile user;
  final Tokens tokens;
}

/// Appels à l'API d'authentification du back-end (apps/accounts).
class AuthApi {
  AuthApi(this._client);

  final ApiClient _client;
  Dio get _dio => _client.dio;

  Map<String, dynamic> get _device => {
        'platform': AppConfig.platform,
        'name': AppConfig.deviceName,
        'app_version': AppConfig.appVersion,
      };

  Future<Session> register(RegistrationForm form) => _call(() async {
        final response = await _dio.post<Map<String, dynamic>>(
          '/api/v1/auth/register/',
          data: {...form.toJson(), 'device': _device},
          options: ApiClient.public,
        );
        return _session(response.data!);
      });

  Future<Session> login(String identifier, String password) => _call(() async {
        final response = await _dio.post<Map<String, dynamic>>(
          '/api/v1/auth/login/',
          data: {'identifier': identifier.trim(), 'password': password, 'device': _device},
          options: ApiClient.public,
        );
        return _session(response.data!);
      });

  Future<UserProfile> me() => _call(() async {
        final response = await _dio.get<Map<String, dynamic>>('/api/v1/me/');
        return UserProfile.fromJson(response.data!);
      });

  Future<List<DeviceSession>> devices() => _call(() async {
        final response = await _dio.get<List<dynamic>>('/api/v1/me/devices/');
        return response.data!.map((d) => DeviceSession.fromJson(d as Map<String, dynamic>)).toList();
      });

  Future<void> revokeDevice(String deviceId) => _call(() async {
        await _dio.post<void>('/api/v1/me/devices/$deviceId/revoke/');
      });

  /// Mot de passe oublié : demande un code par e-mail. Renvoie le message du serveur
  /// (toujours le même, que le compte existe ou non).
  Future<String> forgotPassword(String identifier) => _call(() async {
        final response = await _dio.post<Map<String, dynamic>>(
          '/api/v1/auth/password/forgot/',
          data: {'identifier': identifier.trim()},
          options: ApiClient.public,
        );
        return response.data!['detail'] as String;
      });

  /// Nouveau mot de passe avec le code reçu. Tous les appareils sont déconnectés.
  Future<String> resetPassword({required String identifier, required String code, required String newPassword}) =>
      _call(() async {
        final response = await _dio.post<Map<String, dynamic>>(
          '/api/v1/auth/password/reset/',
          data: {'identifier': identifier.trim(), 'code': code.trim(), 'new_password': newPassword},
          options: ApiClient.public,
        );
        return response.data!['detail'] as String;
      });

  Future<void> logout(String refresh) => _call(() async {
        await _dio.post<void>('/api/v1/auth/logout/', data: {'refresh': refresh}, options: ApiClient.public);
      });

  Session _session(Map<String, dynamic> data) {
    final tokens = data['tokens'] as Map<String, dynamic>;
    return Session(
      user: UserProfile.fromJson(data['user'] as Map<String, dynamic>),
      tokens: Tokens(access: tokens['access'] as String, refresh: tokens['refresh'] as String),
    );
  }

  /// Transforme toute erreur réseau ou serveur en [ApiException] lisible.
  Future<T> _call<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }
}
