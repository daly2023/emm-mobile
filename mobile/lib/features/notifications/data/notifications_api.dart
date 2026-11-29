import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../../core/api/api_exception.dart';
import '../../auth/application/session_controller.dart';
import '../domain/notification_models.dart';

class NotificationsApi {
  NotificationsApi(this._client);

  final ApiClient _client;
  Dio get _dio => _client.dio;

  Future<NotificationList> list() => _call(() async {
        final r = await _dio.get<Map<String, dynamic>>('/api/v1/notifications/');
        return NotificationList.fromJson(r.data!);
      });

  /// Sans [ids] : toutes mes notifications passent en « lues ».
  Future<void> markRead({List<String>? ids}) => _call(() => _dio.post<void>('/api/v1/notifications/read/', data: {'ids': ?ids}));

  Future<T> _call<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }
}

final notificationsApiProvider = Provider<NotificationsApi>((ref) => NotificationsApi(ref.read(apiClientProvider)));

/// Mes notifications. Rechargées quand une nouvelle arrive en temps réel (voir NotificationBell).
final notificationsProvider = FutureProvider<NotificationList>((ref) => ref.read(notificationsApiProvider).list());
