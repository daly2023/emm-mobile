import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../auth/application/session_controller.dart';
import '../application/realtime_providers.dart';
import '../data/chat_api.dart';
import '../domain/chat_models.dart';

/// Une discussion (groupe de catégorie ou Administration ↔ staff).
///
/// Les nouveaux messages arrivent instantanément par la connexion temps réel (WebSocket).
/// Une vérification toutes les 30 s reste en secours (connexion coupée, réseau instable).
class ChatPage extends ConsumerStatefulWidget {
  const ChatPage({super.key, required this.conversationId, required this.title, this.pollEvery = const Duration(seconds: 30)});

  final String conversationId;
  final String title;

  /// Vérification de secours. null dans les tests (pas de vérification automatique).
  final Duration? pollEvery;

  @override
  ConsumerState<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends ConsumerState<ChatPage> {
  final _input = TextEditingController();
  final _scroll = ScrollController();
  final List<ChatMessage> _messages = [];
  Timer? _timer;
  StreamSubscription<Map<String, dynamic>>? _realtime;
  bool _loading = true;
  bool _sending = false;
  bool _canPost = true;
  String? _error;

  ChatApi get _api => ref.read(chatApiProvider);

  @override
  void initState() {
    super.initState();
    _loadInitial();
    if (widget.pollEvery != null) {
      _timer = Timer.periodic(widget.pollEvery!, (_) => _fetchNew());
    }
    _realtime = ref.read(realtimeProvider).events.listen(_onRealtimeEvent);
  }

  @override
  void dispose() {
    _realtime?.cancel();
    _timer?.cancel();
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _loadInitial() async {
    try {
      final results = await Future.wait([_api.messages(widget.conversationId), _api.conversation(widget.conversationId)]);
      if (!mounted) return;
      setState(() {
        _messages
          ..clear()
          ..addAll(results[0] as List<ChatMessage>);
        _canPost = (results[1] as ConversationSummary).canPost;
        _loading = false;
      });
      _scrollToBottom();
      await _api.markRead(widget.conversationId);
    } on ApiException catch (e) {
      if (mounted) {
        setState(() {
          _error = e.message;
          _loading = false;
        });
      }
    }
  }

  Future<void> _fetchNew() async {
    if (_loading || !mounted) return;
    try {
      final after = _messages.isEmpty ? null : _messages.last.createdAtRaw;
      final fresh = await _api.messages(widget.conversationId, after: after);
      final known = _messages.map((m) => m.id).toSet();
      final added = fresh.where((m) => !known.contains(m.id)).toList();
      if (added.isEmpty || !mounted) return;
      setState(() => _messages.addAll(added));
      _scrollToBottom();
      await _api.markRead(widget.conversationId);
    } on ApiException {
      // Réseau momentanément indisponible : on réessaiera au prochain tour.
    }
  }

  /// Message poussé par le serveur : ajouté tout de suite s'il concerne cette discussion.
  void _onRealtimeEvent(Map<String, dynamic> event) {
    if (event['type'] != 'message.new' || event['conversation_id'] != widget.conversationId || !mounted) return;
    final data = Map<String, dynamic>.from(event['message'] as Map);
    final myId = ref.read(sessionProvider).user?.id;
    final sender = data['sender'] as Map<String, dynamic>?;
    data['is_mine'] = sender != null && sender['id'] == myId;
    final message = ChatMessage.fromJson(data);
    if (_messages.any((m) => m.id == message.id)) return;
    setState(() => _messages.add(message));
    _scrollToBottom();
    _api.markRead(widget.conversationId).ignore();
  }

  Future<void> _send() async {
    final text = _input.text.trim();
    if (text.isEmpty || _sending) return;
    setState(() => _sending = true);
    try {
      final message = await _api.send(widget.conversationId, text);
      _input.clear();
      setState(() {
        if (!_messages.any((m) => m.id == message.id)) _messages.add(message);
      });
      _scrollToBottom();
    } on ApiException catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) _scroll.jumpTo(_scroll.position.maxScrollExtent);
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15))),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: Column(
              children: [
                Expanded(child: _buildMessages()),
                if (_canPost) _buildComposer() else const _ReadOnlyBar(),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildMessages() {
    if (_loading) return const Center(child: CircularProgressIndicator(color: EmmColors.gold500));
    if (_error != null) return Center(child: Text(_error!, style: const TextStyle(color: EmmColors.danger)));
    if (_messages.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text('Aucun message pour l\'instant. Écris le premier !', textAlign: TextAlign.center, style: TextStyle(color: EmmColors.ink400)),
        ),
      );
    }
    return ListView.builder(
      controller: _scroll,
      padding: const EdgeInsets.fromLTRB(12, 12, 12, 8),
      itemCount: _messages.length,
      itemBuilder: (context, i) {
        final message = _messages[i];
        final previous = i > 0 ? _messages[i - 1] : null;
        final showName = !message.isMine && (previous == null || previous.senderName != message.senderName || previous.isMine);
        return _Bubble(message: message, showName: showName);
      },
    );
  }

  Widget _buildComposer() {
    return Container(
      padding: const EdgeInsets.fromLTRB(12, 8, 8, 12),
      decoration: BoxDecoration(border: Border(top: BorderSide(color: Colors.white.withValues(alpha: .08)))),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: _input,
              minLines: 1,
              maxLines: 4,
              textInputAction: TextInputAction.send,
              onSubmitted: (_) => _send(),
              decoration: const InputDecoration(hintText: 'Écrire un message…'),
            ),
          ),
          const SizedBox(width: 8),
          IconButton.filled(
            style: IconButton.styleFrom(backgroundColor: EmmColors.cyan500),
            tooltip: 'Envoyer',
            onPressed: _sending ? null : _send,
            icon: _sending
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Icon(Icons.send_rounded, color: Colors.white),
          ),
        ],
      ),
    );
  }
}

class _Bubble extends StatelessWidget {
  const _Bubble({required this.message, required this.showName});

  final ChatMessage message;
  final bool showName;

  @override
  Widget build(BuildContext context) {
    final mine = message.isMine;
    final time = '${message.createdAt.hour.toString().padLeft(2, '0')}:${message.createdAt.minute.toString().padLeft(2, '0')}';
    return Align(
      alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        constraints: const BoxConstraints(maxWidth: 420),
        margin: EdgeInsets.only(top: showName ? 10 : 3),
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 6),
        decoration: BoxDecoration(
          gradient: mine ? EmmColors.brandGradient : null,
          color: mine ? null : EmmColors.navy800,
          borderRadius: BorderRadius.only(
            topLeft: const Radius.circular(16),
            topRight: const Radius.circular(16),
            bottomLeft: Radius.circular(mine ? 16 : 4),
            bottomRight: Radius.circular(mine ? 4 : 16),
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (showName && message.senderName != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 2),
                child: Text(message.senderName!, style: const TextStyle(color: EmmColors.gold300, fontWeight: FontWeight.w800, fontSize: 12)),
              ),
            Text(message.body, style: const TextStyle(height: 1.35)),
            const SizedBox(height: 2),
            Align(
              alignment: Alignment.bottomRight,
              child: Text(time, style: TextStyle(fontSize: 10, color: Colors.white.withValues(alpha: .6))),
            ),
          ],
        ),
      ),
    );
  }
}

class _ReadOnlyBar extends StatelessWidget {
  const _ReadOnlyBar();

  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(14),
        color: EmmColors.navy800,
        child: const Text('Conversation en lecture seule.', textAlign: TextAlign.center, style: TextStyle(color: EmmColors.ink400)),
      );
}
