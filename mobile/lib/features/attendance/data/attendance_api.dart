import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../../core/api/api_exception.dart';
import '../../auth/application/session_controller.dart';
import '../domain/attendance_models.dart';

class AttendanceApi {
  AttendanceApi(this._client);

  final ApiClient _client;
  Dio get _dio => _client.dio;

  /// Séances de mes groupes : à venir (y compris celles du jour) ou passées.
  Future<List<TrainingSession>> mySessions({bool past = false}) => _call(() async {
        final r = await _dio.get<List<dynamic>>('/api/v1/sessions/', queryParameters: {'when': past ? 'past' : 'upcoming'});
        return [for (final s in r.data!) TrainingSession.fromJson(s as Map<String, dynamic>)];
      });

  Future<TrainingSession> create({
    required String groupId,
    required String type,
    required DateTime startsAt,
    DateTime? endsAt,
    String location = '',
    String notes = '',
  }) =>
      _call(() async {
        final r = await _dio.post<Map<String, dynamic>>('/api/v1/groups/$groupId/sessions/', data: {
          'type': type,
          'starts_at': startsAt.toUtc().toIso8601String(),
          if (endsAt != null) 'ends_at': endsAt.toUtc().toIso8601String(),
          'location': location,
          'notes': notes,
        });
        return TrainingSession.fromJson(r.data!);
      });

  Future<SessionDetail> detail(String id) => _call(() async {
        final r = await _dio.get<Map<String, dynamic>>('/api/v1/sessions/$id/');
        return SessionDetail.fromJson(r.data!);
      });

  Future<int> saveSheet(String id, List<AttendanceEntry> entries) => _call(() async {
        final r = await _dio.put<Map<String, dynamic>>(
          '/api/v1/sessions/$id/attendance/',
          data: {'entries': [for (final e in entries) e.toJson()]},
        );
        return r.data!['saved'] as int;
      });

  /// Joueur ou parent : prochaines séances du groupe et présences de mes joueurs.
  Future<FamilyView> familyView(String groupId) => _call(() async {
        final r = await _dio.get<Map<String, dynamic>>('/api/v1/groups/$groupId/my-attendance/');
        return FamilyView.fromJson(r.data!);
      });

  Future<void> delete(String id) => _call(() => _dio.delete<void>('/api/v1/sessions/$id/'));

  Future<T> _call<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }
}

final attendanceApiProvider = Provider<AttendanceApi>((ref) => AttendanceApi(ref.read(apiClientProvider)));

final upcomingSessionsProvider =
    FutureProvider.autoDispose<List<TrainingSession>>((ref) => ref.read(attendanceApiProvider).mySessions());

final pastSessionsProvider =
    FutureProvider.autoDispose<List<TrainingSession>>((ref) => ref.read(attendanceApiProvider).mySessions(past: true));

final sessionDetailProvider =
    FutureProvider.autoDispose.family<SessionDetail, String>((ref, id) => ref.read(attendanceApiProvider).detail(id));

final familyViewProvider =
    FutureProvider.autoDispose.family<FamilyView, String>((ref, groupId) => ref.read(attendanceApiProvider).familyView(groupId));
