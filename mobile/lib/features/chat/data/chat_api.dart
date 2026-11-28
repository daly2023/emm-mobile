import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_client.dart';
import '../../../core/api/api_exception.dart';
import '../../auth/application/session_controller.dart';
import '../domain/chat_models.dart';

/// Appels à l'API de la messagerie (apps/messaging du back-end).
class ChatApi {
  ChatApi(this._client);

  final ApiClient _client;
  Dio get _dio => _client.dio;

  Future<List<ConversationSummary>> conversations() => _call(() async {
        final r = await _dio.get<List<dynamic>>('/api/v1/conversations/');
        return [for (final c in r.data!) ConversationSummary.fromJson(c as Map<String, dynamic>)];
      });

  Future<ConversationSummary> conversation(String id) => _call(() async {
        final r = await _dio.get<Map<String, dynamic>>('/api/v1/conversations/$id/');
        return ConversationSummary.fromJson(r.data!);
      });

  /// Les derniers messages, ou seulement ceux arrivés après [after] (mise à jour).
  Future<List<ChatMessage>> messages(String id, {String? after}) => _call(() async {
        final r = await _dio.get<List<dynamic>>(
          '/api/v1/conversations/$id/messages/',
          queryParameters: {'after': ?after},
        );
        return [for (final m in r.data!) ChatMessage.fromJson(m as Map<String, dynamic>)];
      });

  Future<ChatMessage> send(String id, String body) => _call(() async {
        final r = await _dio.post<Map<String, dynamic>>('/api/v1/conversations/$id/messages/', data: {'body': body});
        return ChatMessage.fromJson(r.data!);
      });

  Future<void> markRead(String id) => _call(() => _dio.post<void>('/api/v1/conversations/$id/read/'));

  Future<T> _call<T>(Future<T> Function() request) async {
    try {
      return await request();
    } on DioException catch (error) {
      throw ApiException.fromDio(error);
    }
  }
}

final chatApiProvider = Provider<ChatApi>((ref) => ChatApi(ref.read(apiClientProvider)));

final conversationsProvider =
    FutureProvider.autoDispose<List<ConversationSummary>>((ref) => ref.read(chatApiProvider).conversations());
