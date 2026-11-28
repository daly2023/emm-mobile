import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../../core/api/api_exception.dart';
import '../../auth/application/session_controller.dart';
import '../domain/group_models.dart';

/// Appels à l'API des groupes (apps/messaging du back-end).
class GroupsApi {
  GroupsApi(this._client);

  final ApiClient _client;
  Dio get _dio => _client.dio;

  Future<List<GroupSummary>> groups() => _call(() async {
        final r = await _dio.get<List<dynamic>>('/api/v1/groups/');
        return [for (final g in r.data!) GroupSummary.fromJson(g as Map<String, dynamic>)];
      });

  Future<List<CategoryOption>> manageableCategories() => _call(() async {
        final r = await _dio.get<List<dynamic>>('/api/v1/groups/categories/');
        return [for (final c in r.data!) CategoryOption.fromJson(c as Map<String, dynamic>)];
      });

  Future<GroupSummary> createGroup({required String categoryId, String title = ''}) => _call(() async {
        final r = await _dio.post<Map<String, dynamic>>('/api/v1/groups/', data: {'category': categoryId, 'title': title});
        return GroupSummary.fromJson(r.data!);
      });

  Future<GroupDetail> detail(String groupId) => _call(() async {
        final r = await _dio.get<Map<String, dynamic>>('/api/v1/groups/$groupId/');
        return GroupDetail.fromJson(r.data!);
      });

  Future<AdditionPlan> lookup(String groupId, String code) => _call(() async {
        final r = await _dio.get<Map<String, dynamic>>('/api/v1/groups/$groupId/lookup/', queryParameters: {'code': code.trim()});
        return AdditionPlan.fromJson(r.data!);
      });

  Future<AdditionPlan> addMember(String groupId, String code) => _call(() async {
        final r = await _dio.post<Map<String, dynamic>>('/api/v1/groups/$groupId/members/', data: {'code': code.trim()});
        return AdditionPlan.fromJson(r.data!);
      });

  Future<int> addWholeCategory(String groupId) => _call(() async {
        final r = await _dio.post<Map<String, dynamic>>('/api/v1/groups/$groupId/members/whole-category/');
        return r.data!['added'] as int;
      });

  /// Renvoie le message à afficher (départ à confirmer, ou simple sortie du groupe).
  Future<String> removePlayer(String groupId, String playerId) => _call(() async {
        final r = await _dio.post<Map<String, dynamic>>('/api/v1/groups/$groupId/players/$playerId/remove/');
        return r.data!['message'] as String;
      });

  Future<List<GroupInvitation>> myInvitations() => _call(() async {
        final r = await _dio.get<List<dynamic>>('/api/v1/me/group-invitations/');
        return [for (final i in r.data!) GroupInvitation.fromJson(i as Map<String, dynamic>)];
      });

  Future<void> acceptInvitation(String id) => _call(() => _dio.post<void>('/api/v1/group-invitations/$id/accept/'));

  Future<void> declineInvitation(String id) => _call(() => _dio.post<void>('/api/v1/group-invitations/$id/decline/'));

  Future<T> _call<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }
}

// --- Fournisseurs ----------------------------------------------------------------

final groupsApiProvider = Provider<GroupsApi>((ref) => GroupsApi(ref.read(apiClientProvider)));

final groupsProvider = FutureProvider.autoDispose<List<GroupSummary>>((ref) => ref.read(groupsApiProvider).groups());

final groupDetailProvider =
    FutureProvider.autoDispose.family<GroupDetail, String>((ref, id) => ref.read(groupsApiProvider).detail(id));

final myInvitationsProvider =
    FutureProvider.autoDispose<List<GroupInvitation>>((ref) => ref.read(groupsApiProvider).myInvitations());
