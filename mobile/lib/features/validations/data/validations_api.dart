import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../../core/api/api_exception.dart';
import '../../auth/application/session_controller.dart';
import '../domain/validation_models.dart';

class ValidationsApi {
  ValidationsApi(this._client);

  final ApiClient _client;
  Dio get _dio => _client.dio;

  Future<List<PlayerExit>> exits() => _call(() async {
        final r = await _dio.get<List<dynamic>>('/api/v1/admin/player-exits/');
        return [for (final e in r.data!) PlayerExit.fromJson(e as Map<String, dynamic>)];
      });

  Future<void> confirmExit(String id, {String reason = ''}) =>
      _call(() => _dio.post<void>('/api/v1/admin/player-exits/$id/confirm/', data: {'reason': reason}));

  Future<void> restorePlayer(String id) => _call(() => _dio.post<void>('/api/v1/admin/player-exits/$id/restore/'));

  Future<List<PendingPlayerRequest>> requests() => _call(() async {
        final r = await _dio.get<List<dynamic>>('/api/v1/admin/player-requests/');
        return [for (final p in r.data!) PendingPlayerRequest.fromJson(p as Map<String, dynamic>)];
      });

  Future<void> acceptRequest(String id, String categoryId) =>
      _call(() => _dio.post<void>('/api/v1/admin/player-requests/$id/accept/', data: {'category': categoryId}));

  Future<void> rejectRequest(String id, {String reason = ''}) =>
      _call(() => _dio.post<void>('/api/v1/admin/player-requests/$id/reject/', data: {'reason': reason}));

  Future<List<ClubCategory>> categories(String section) => _call(() async {
        final r = await _dio.get<List<dynamic>>('/api/v1/club/categories/', queryParameters: {'section': section});
        return [for (final c in r.data!) ClubCategory.fromJson(c as Map<String, dynamic>)];
      });

  Future<T> _call<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }
}

final validationsApiProvider = Provider<ValidationsApi>((ref) => ValidationsApi(ref.read(apiClientProvider)));

final playerExitsProvider = FutureProvider.autoDispose<List<PlayerExit>>((ref) => ref.read(validationsApiProvider).exits());

final pendingRequestsProvider =
    FutureProvider.autoDispose<List<PendingPlayerRequest>>((ref) => ref.read(validationsApiProvider).requests());
