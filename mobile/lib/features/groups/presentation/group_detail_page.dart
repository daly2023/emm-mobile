import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_note.dart';
import '../../attendance/data/attendance_api.dart';
import '../../attendance/presentation/family_schedule_section.dart';
import '../../chat/presentation/chat_page.dart';
import '../data/groups_api.dart';
import '../domain/group_models.dart';
import 'add_member_page.dart';

/// Détail d'un groupe : ses joueurs. Le coach ajoute, retire, ajoute toute la catégorie.
/// Un joueur ou un parent voit la liste sans pouvoir la modifier, ainsi que les prochaines
/// séances et ses présences (ou celles de son enfant).
class GroupDetailPage extends ConsumerWidget {
  const GroupDetailPage({super.key, required this.groupId});

  final String groupId;

  Future<void> _addWholeCategory(BuildContext context, WidgetRef ref) async {
    final messenger = ScaffoldMessenger.of(context);
    try {
      final added = await ref.read(groupsApiProvider).addWholeCategory(groupId);
      ref.invalidate(groupDetailProvider(groupId));
      messenger.showSnackBar(
        SnackBar(content: Text(added == 0 ? 'Tous les joueurs de la catégorie sont déjà dans le groupe.' : '$added joueur(s) ajouté(s).')),
      );
    } on ApiException catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    }
  }

  Future<void> _remove(BuildContext context, WidgetRef ref, GroupPlayer player) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: EmmColors.navy800,
        title: Text('Retirer ${player.fullName} ?', style: const TextStyle(fontWeight: FontWeight.w900)),
        content: Text(
          player.isUpgraded
              ? 'Il est ici en surclassement : il sort du groupe mais reste joueur de sa catégorie.'
              : "Il sort du groupe, et l'administration sera prévenue pour confirmer son départ du club.",
          style: const TextStyle(color: EmmColors.ink200, height: 1.5),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(false), child: const Text('Annuler')),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Retirer', style: TextStyle(color: EmmColors.danger, fontWeight: FontWeight.w800)),
          ),
        ],
      ),
    );
    if (confirmed != true || !context.mounted) return;
    final messenger = ScaffoldMessenger.of(context);
    try {
      final message = await ref.read(groupsApiProvider).removePlayer(groupId, player.playerId);
      ref.invalidate(groupDetailProvider(groupId));
      messenger.showSnackBar(SnackBar(content: Text(message)));
    } on ApiException catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final detail = ref.watch(groupDetailProvider(groupId));
    return Scaffold(
      appBar: AppBar(title: Text(detail.valueOrNull?.summary.title ?? 'Groupe', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: RefreshIndicator(
        onRefresh: () {
          ref.invalidate(familyViewProvider(groupId));
          return ref.refresh(groupDetailProvider(groupId).future);
        },
        child: detail.when(
          loading: () => const Center(child: CircularProgressIndicator(color: EmmColors.gold500)),
          error: (e, _) => EmmScreenBody(children: [EmmErrorBanner(e is ApiException ? e.message : 'Impossible de charger le groupe.')]),
          data: (group) {
            final manage = group.summary.canManage;
            return EmmScreenBody(
              children: [
                Text(
                  '${group.summary.category.label} · saison ${group.summary.season}',
                  style: const TextStyle(color: EmmColors.ink200, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 14),
                if (manage) ...[
                  EmmButton(
                    label: 'Ajouter par ID membre',
                    icon: const Icon(Icons.person_add_alt_1_rounded, color: Colors.white, size: 20),
                    onPressed: () async {
                      final added = await Navigator.of(context).push<bool>(
                        MaterialPageRoute(builder: (_) => AddMemberPage(groupId: groupId, groupTitle: group.summary.title)),
                      );
                      if (added == true) ref.invalidate(groupDetailProvider(groupId));
                    },
                  ),
                  const SizedBox(height: 10),
                  EmmButton(
                    label: 'Ajouter toute la catégorie ${group.summary.category.code}',
                    style: EmmButtonStyle.ghost,
                    onPressed: () => _addWholeCategory(context, ref),
                  ),
                ],
                if (!manage) FamilyScheduleSection(groupId: groupId),
                if (group.pendingInvitations.isNotEmpty) ...[
                  const EmmSectionTitle('Propositions en attente'),
                  for (final invitation in group.pendingInvitations)
                    _Row(
                      leading: const Icon(Icons.hourglass_top_rounded, color: EmmColors.gold300, size: 20),
                      title: invitation.name,
                      subtitle: 'Doit accepter ta proposition dans son app',
                    ),
                ],
                EmmSectionTitle('Joueurs (${group.players.length})'),
                if (group.players.isEmpty)
                  EmmNote(
                    icon: Icons.groups_rounded,
                    child: Text(manage
                        ? 'Aucun joueur pour l\'instant. Demande leur ID membre à tes joueurs (dans leur profil) et ajoute-les.'
                        : 'Aucun joueur pour l\'instant.'),
                  ),
                for (final player in group.players)
                  _Row(
                    leading: CircleAvatar(
                      backgroundColor: EmmColors.navy700,
                      child: Text(player.initials, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: Colors.white)),
                    ),
                    title: player.fullName,
                    subtitle: [
                      player.playerId,
                      if (player.isUpgraded) 'surclassé (${player.category ?? '?'})',
                      if (!player.hasAccount) 'géré par ses parents',
                    ].join(' · '),
                    trailing: manage
                        ? IconButton(
                            tooltip: 'Retirer du groupe',
                            icon: const Icon(Icons.person_remove_outlined, color: EmmColors.danger),
                            onPressed: () => _remove(context, ref, player),
                          )
                        : null,
                  ),
                const EmmSectionTitle('Discussion'),
                EmmButton(
                  label: 'Ouvrir la discussion du groupe',
                  icon: const Icon(Icons.forum_rounded, color: Colors.white, size: 20),
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(builder: (_) => ChatPage(conversationId: groupId, title: group.summary.title)),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _Row extends StatelessWidget {
  const _Row({required this.leading, required this.title, required this.subtitle, this.trailing});

  final Widget leading;
  final String title;
  final String subtitle;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(14)),
      child: Row(
        children: [
          leading,
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: const TextStyle(fontWeight: FontWeight.w800)),
                Text(subtitle, style: const TextStyle(fontSize: 11.5, color: EmmColors.ink400)),
              ],
            ),
          ),
          ?trailing,
        ],
      ),
    );
  }
}
