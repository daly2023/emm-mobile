import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_note.dart';
import '../../chat/application/realtime_providers.dart';
import '../../groups/presentation/group_detail_page.dart';
import '../data/notifications_api.dart';
import '../domain/notification_models.dart';

/// « à l'instant », « il y a 5 min », « il y a 2 h », « hier », « 28/11 ».
String notificationAge(DateTime at, {DateTime? now}) {
  final n = now ?? DateTime.now();
  final diff = n.difference(at);
  if (diff.inMinutes < 1) return "à l'instant";
  if (diff.inHours < 1) return 'il y a ${diff.inMinutes} min';
  final today = DateTime(n.year, n.month, n.day);
  final day = DateTime(at.year, at.month, at.day);
  if (day == today) return 'il y a ${diff.inHours} h';
  if (today.difference(day).inDays == 1) return 'hier';
  return '${at.day.toString().padLeft(2, '0')}/${at.month.toString().padLeft(2, '0')}';
}

/// Écoute le temps réel : une notification arrive → la liste et la pastille se mettent à jour.
void listenToNewNotifications(WidgetRef ref) {
  ref.listen(realtimeEventsProvider, (_, event) {
    if (event.valueOrNull?['type'] == 'notification.new') ref.invalidate(notificationsProvider);
  });
}

void openNotifications(BuildContext context) =>
    Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const NotificationsPage()));

/// La cloche de l'Accueil, avec le nombre de notifications non lues.
class NotificationBell extends ConsumerWidget {
  const NotificationBell({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final unread = ref.watch(notificationsProvider).valueOrNull?.unread ?? 0;
    return IconButton(
      tooltip: 'Notifications',
      onPressed: () => openNotifications(context),
      icon: Badge(
        isLabelVisible: unread > 0,
        backgroundColor: EmmColors.danger,
        label: Text(unread > 9 ? '9+' : '$unread', style: const TextStyle(fontWeight: FontWeight.w900, color: EmmColors.navy900)),
        child: const Icon(Icons.notifications_none_rounded, color: Colors.white, size: 26),
      ),
    );
  }
}

/// Sur l'Accueil (écran 18) : les dernières notifications, puis « Tout voir ».
class NotificationsSection extends ConsumerWidget {
  const NotificationsSection({super.key, this.shown = 3});

  final int shown;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final items = ref.watch(notificationsProvider).valueOrNull?.items ?? const [];
    if (items.isEmpty) return const SizedBox.shrink();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            const Expanded(child: EmmSectionTitle('Notifications')),
            TextButton(
              onPressed: () => openNotifications(context),
              child: const Text('Tout voir', style: TextStyle(color: EmmColors.cyan500, fontWeight: FontWeight.w700)),
            ),
          ],
        ),
        for (final n in items.take(shown)) NotificationTile(notification: n),
      ],
    );
  }
}

/// « Tout voir » : toutes mes notifications. À l'ouverture, elles passent en « lues ».
class NotificationsPage extends ConsumerStatefulWidget {
  const NotificationsPage({super.key});

  @override
  ConsumerState<NotificationsPage> createState() => _NotificationsPageState();
}

class _NotificationsPageState extends ConsumerState<NotificationsPage> {
  @override
  void initState() {
    super.initState();
    _markAllRead();
  }

  Future<void> _markAllRead() async {
    final list = await ref.read(notificationsProvider.future).catchError((_) => const NotificationList(unread: 0, items: []));
    if (list.unread == 0) return;
    try {
      await ref.read(notificationsApiProvider).markRead();
    } on ApiException {
      return; // on réessaiera à la prochaine ouverture
    }
    ref.invalidate(notificationsProvider);
  }

  @override
  Widget build(BuildContext context) {
    listenToNewNotifications(ref);
    final list = ref.watch(notificationsProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Notifications', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: RefreshIndicator(
        onRefresh: () => ref.refresh(notificationsProvider.future),
        child: EmmScreenBody(
          children: [
            list.when(
              loading: () => const Padding(padding: EdgeInsets.all(32), child: Center(child: CircularProgressIndicator(color: EmmColors.gold500))),
              error: (e, _) => EmmErrorBanner(e is ApiException ? e.message : 'Impossible de charger les notifications.'),
              data: (data) => data.items.isEmpty
                  ? const EmmNote(
                      icon: Icons.notifications_none_rounded,
                      child: Text('Aucune notification pour l\'instant. Le club te préviendra ici (présences, convocations…).'),
                    )
                  : Column(children: [for (final n in data.items) NotificationTile(notification: n)]),
            ),
          ],
        ),
      ),
    );
  }
}

class NotificationTile extends StatelessWidget {
  const NotificationTile({super.key, required this.notification});

  final AppNotification notification;

  IconData get _icon => switch (notification.kind) {
        'attendance' => Icons.fact_check_outlined,
        _ => Icons.notifications_rounded,
      };

  @override
  Widget build(BuildContext context) {
    final n = notification;
    final groupId = n.groupId;
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(
        color: EmmColors.navy800,
        borderRadius: BorderRadius.circular(16),
        border: n.isRead ? null : Border.all(color: EmmColors.cyan500.withValues(alpha: .5)),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: groupId == null
            ? null
            : () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => GroupDetailPage(groupId: groupId))),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(color: Colors.white.withValues(alpha: .06), borderRadius: BorderRadius.circular(12)),
                child: Icon(_icon, color: EmmColors.cyan500),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(child: Text(n.title, style: const TextStyle(fontWeight: FontWeight.w800))),
                        Text(notificationAge(n.sentAt), style: const TextStyle(fontSize: 11, color: EmmColors.ink400)),
                      ],
                    ),
                    const SizedBox(height: 3),
                    Text(n.body, style: const TextStyle(fontSize: 12.5, color: EmmColors.ink200, height: 1.4)),
                  ],
                ),
              ),
              if (!n.isRead)
                Container(
                  width: 8,
                  height: 8,
                  margin: const EdgeInsets.only(left: 8, top: 6),
                  decoration: const BoxDecoration(color: EmmColors.cyan500, shape: BoxShape.circle),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
