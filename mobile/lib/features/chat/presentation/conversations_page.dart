import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_note.dart';
import '../application/realtime_providers.dart';
import '../data/chat_api.dart';
import '../domain/chat_models.dart';
import 'chat_page.dart';

/// Onglet Messages (staff et admin) : toutes mes conversations, la plus récente en premier.
class ConversationsPage extends ConsumerWidget {
  const ConversationsPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // Un nouveau message arrive en temps réel → la liste (non lus, dernier message) se met à jour
    ref.listen(realtimeEventsProvider, (_, event) {
      if (event.valueOrNull?['type'] == 'message.new') ref.invalidate(conversationsProvider);
    });
    final conversations = ref.watch(conversationsProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Messages', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: RefreshIndicator(
        onRefresh: () => ref.refresh(conversationsProvider.future),
        child: EmmScreenBody(
          children: [
            conversations.when(
              loading: () => const Padding(padding: EdgeInsets.all(32), child: Center(child: CircularProgressIndicator(color: EmmColors.gold500))),
              error: (e, _) => EmmErrorBanner(e is ApiException ? e.message : 'Impossible de charger les messages.'),
              data: (list) => list.isEmpty
                  ? const EmmNote(icon: Icons.forum_outlined, child: Text('Aucune conversation pour l\'instant.'))
                  : Column(children: [for (final c in list) ConversationTile(conversation: c)]),
            ),
          ],
        ),
      ),
    );
  }
}

class ConversationTile extends ConsumerWidget {
  const ConversationTile({super.key, required this.conversation});

  final ConversationSummary conversation;

  String _time(DateTime? at) {
    if (at == null) return '';
    final local = at.toLocal();
    final now = DateTime.now();
    if (local.year == now.year && local.month == now.month && local.day == now.day) {
      return '${local.hour.toString().padLeft(2, '0')}:${local.minute.toString().padLeft(2, '0')}';
    }
    return '${local.day.toString().padLeft(2, '0')}/${local.month.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final c = conversation;
    final unread = c.unread > 0;
    final preview = c.lastMessage == null ? c.subtitle : '${c.lastSender ?? ''} : ${c.lastMessage}';
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(16)),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () async {
          await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => ChatPage(conversationId: c.id, title: c.title)));
          ref.invalidate(conversationsProvider);
        },
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              Container(
                width: 46,
                height: 46,
                decoration: BoxDecoration(
                  gradient: c.isAdminChannel ? EmmColors.goldGradient : EmmColors.brandGradient,
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Icon(
                  c.isAdminChannel ? Icons.admin_panel_settings_rounded : Icons.groups_rounded,
                  color: c.isAdminChannel ? EmmColors.navy900 : Colors.white,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(c.title, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w900)),
                    const SizedBox(height: 2),
                    Text(
                      preview,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(fontSize: 12, color: unread ? Colors.white : EmmColors.ink400, fontWeight: unread ? FontWeight.w700 : FontWeight.w500),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Text(_time(c.lastAt), style: const TextStyle(fontSize: 11, color: EmmColors.ink400)),
                  const SizedBox(height: 4),
                  if (unread)
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                      decoration: BoxDecoration(color: EmmColors.cyan500, borderRadius: BorderRadius.circular(10)),
                      child: Text('${c.unread}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w900)),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
