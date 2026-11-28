import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_note.dart';
import '../../auth/application/session_controller.dart';
import '../data/groups_api.dart';
import '../domain/group_models.dart';
import 'group_detail_page.dart';

/// Sur l'Accueil du supporter : les propositions du coach à accepter,
/// puis les groupes dont je fais partie (comme joueur ou comme parent).
class MyGroupsSection extends ConsumerWidget {
  const MyGroupsSection({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final invitations = ref.watch(myInvitationsProvider).valueOrNull ?? const [];
    final groups = (ref.watch(groupsProvider).valueOrNull ?? const []).where((g) => !g.canManage).toList();
    if (invitations.isEmpty && groups.isEmpty) return const SizedBox.shrink();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (final invitation in invitations) ...[const SizedBox(height: 12), _InvitationCard(invitation: invitation)],
        if (groups.isNotEmpty) ...[
          const EmmSectionTitle('Mes groupes'),
          for (final group in groups) _MyGroupTile(group: group),
        ],
      ],
    );
  }
}

class _InvitationCard extends ConsumerStatefulWidget {
  const _InvitationCard({required this.invitation});

  final GroupInvitation invitation;

  @override
  ConsumerState<_InvitationCard> createState() => _InvitationCardState();
}

class _InvitationCardState extends ConsumerState<_InvitationCard> {
  bool _busy = false;

  Future<void> _answer({required bool accept}) async {
    setState(() => _busy = true);
    final messenger = ScaffoldMessenger.of(context);
    try {
      final api = ref.read(groupsApiProvider);
      if (accept) {
        await api.acceptInvitation(widget.invitation.id);
        await ref.read(sessionProvider.notifier).refreshProfile(); // devient joueur
        messenger.showSnackBar(SnackBar(content: Text('Bienvenue dans le groupe ${widget.invitation.group} !')));
      } else {
        await api.declineInvitation(widget.invitation.id);
        messenger.showSnackBar(const SnackBar(content: Text('Proposition refusée.')));
      }
      ref.invalidate(myInvitationsProvider);
      ref.invalidate(groupsProvider);
    } on ApiException catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final inv = widget.invitation;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: EmmColors.gold300.withValues(alpha: .08),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: EmmColors.gold500),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.sports_soccer, color: EmmColors.gold300),
              SizedBox(width: 8),
              Text('Proposition du club', style: TextStyle(fontWeight: FontWeight.w900, color: EmmColors.gold300)),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            '${inv.invitedBy ?? 'Le coach'} veut t\'ajouter comme joueur ${inv.category} dans « ${inv.group} ».',
            style: const TextStyle(fontWeight: FontWeight.w700, height: 1.4),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: FilledButton(
                  style: FilledButton.styleFrom(backgroundColor: EmmColors.ok),
                  onPressed: _busy ? null : () => _answer(accept: true),
                  child: const Text('Accepter', style: TextStyle(fontWeight: FontWeight.w800)),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: OutlinedButton(
                  onPressed: _busy ? null : () => _answer(accept: false),
                  child: const Text('Refuser', style: TextStyle(color: EmmColors.ink200)),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _MyGroupTile extends StatelessWidget {
  const _MyGroupTile({required this.group});

  final GroupSummary group;

  @override
  Widget build(BuildContext context) {
    final role = group.myRole == 'parent' ? 'en tant que parent' : 'en tant que joueur';
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(16)),
      child: ListTile(
        onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => GroupDetailPage(groupId: group.id))),
        leading: const Icon(Icons.groups_rounded, color: EmmColors.cyan500),
        title: Text(group.title, style: const TextStyle(fontWeight: FontWeight.w800)),
        subtitle: Text('${group.playersCount} joueur(s) · $role', style: const TextStyle(fontSize: 12, color: EmmColors.ink400)),
        trailing: const Icon(Icons.chevron_right, color: EmmColors.ink400),
      ),
    );
  }
}
