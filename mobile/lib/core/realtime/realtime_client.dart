import 'dart:async';
import 'dart:convert';

import 'package:web_socket_channel/web_socket_channel.dart';

import '../auth/token_storage.dart';

/// Connexion temps réel au serveur (WebSocket, §10.3).
///
/// - Une seule connexion pour toute l'app, ouverte quand on est connecté.
/// - Le serveur y pousse les nouveaux messages instantanément ([events]).
/// - Si la connexion tombe, elle se rouvre toute seule (attente croissante : 2 s, 4 s… 30 s).
/// - Si le serveur refuse le token (code 4401, token expiré), [onUnauthorized] le fait
///   renouveler, puis on se reconnecte.
class RealtimeClient {
  RealtimeClient({required this.baseUrl, required this.storage, required this.onUnauthorized});

  static const unauthorizedCode = 4401;

  final String baseUrl;
  final TokenStorage storage;

  /// Doit renouveler le token d'accès (une requête API authentifiée suffit).
  final Future<void> Function() onUnauthorized;

  final _events = StreamController<Map<String, dynamic>>.broadcast();
  WebSocketChannel? _channel;
  StreamSubscription<dynamic>? _subscription;
  Timer? _reconnectTimer;
  Timer? _pingTimer;
  bool _running = false;
  int _failures = 0;

  /// Événements reçus du serveur, ex. {"type": "message.new", "conversation_id": …, "message": {…}}.
  Stream<Map<String, dynamic>> get events => _events.stream;

  bool get isConnected => _channel != null;

  void start() {
    if (_running) return;
    _running = true;
    _connect();
  }

  void stop() {
    _running = false;
    _reconnectTimer?.cancel();
    _pingTimer?.cancel();
    _subscription?.cancel();
    _channel?.sink.close();
    _channel = null;
  }

  Uri _uri(String token) {
    final http = Uri.parse(baseUrl);
    return http.replace(
      scheme: http.scheme == 'https' ? 'wss' : 'ws',
      path: '/ws/chat/',
      queryParameters: {'token': token},
    );
  }

  Future<void> _connect() async {
    if (!_running) return;
    final tokens = await storage.read();
    if (tokens == null) return;
    try {
      final channel = WebSocketChannel.connect(_uri(tokens.access));
      await channel.ready;
      if (!_running) {
        channel.sink.close();
        return;
      }
      _channel = channel;
      _failures = 0;
      _subscription = channel.stream.listen(_onData, onDone: () => _onClosed(channel.closeCode), onError: (_) => _onClosed(null));
      // Garde la connexion ouverte (certains réseaux coupent les connexions silencieuses)
      _pingTimer?.cancel();
      _pingTimer = Timer.periodic(const Duration(seconds: 25), (_) => channel.sink.add(jsonEncode({'type': 'ping'})));
    } catch (_) {
      _scheduleReconnect();
    }
  }

  void _onData(dynamic raw) {
    try {
      final data = jsonDecode(raw as String);
      if (data is Map<String, dynamic> && data['type'] != 'pong') _events.add(data);
    } catch (_) {
      // Message illisible : ignoré
    }
  }

  Future<void> _onClosed(int? code) async {
    _pingTimer?.cancel();
    _subscription?.cancel();
    _channel = null;
    if (!_running) return;
    if (code == unauthorizedCode) {
      try {
        await onUnauthorized(); // renouvelle le token d'accès
      } catch (_) {
        // La session a expiré : l'app ramène à la connexion
      }
    }
    _scheduleReconnect();
  }

  void _scheduleReconnect() {
    if (!_running) return;
    _failures++;
    final seconds = (2 << (_failures - 1).clamp(0, 4)).clamp(2, 30);
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(Duration(seconds: seconds), _connect);
  }
}
