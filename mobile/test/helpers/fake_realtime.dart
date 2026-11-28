import 'dart:async';

import 'package:emm/core/realtime/realtime_client.dart';

import '../features/auth/screens_test.dart' show MemoryTokenStorage;

/// Faux client temps réel : pas de vraie connexion, on « pousse » les événements à la main.
class FakeRealtimeClient extends RealtimeClient {
  FakeRealtimeClient() : super(baseUrl: 'http://test', storage: MemoryTokenStorage(), onUnauthorized: () async {});

  final _controller = StreamController<Map<String, dynamic>>.broadcast();
  bool started = false;

  @override
  Stream<Map<String, dynamic>> get events => _controller.stream;

  @override
  void start() => started = true;

  @override
  void stop() => started = false;

  void push(Map<String, dynamic> event) => _controller.add(event);
}
