import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_note.dart';
import '../../auth/application/session_controller.dart';
import '../../auth/presentation/account_created_page.dart';
import '../../groups/data/groups_api.dart';
import '../../groups/presentation/my_groups_section.dart';
import '../../notifications/data/notifications_api.dart';
import '../../notifications/presentation/notifications_widgets.dart';

/// Onglet Accueil du supporter. Le fil d'actualité (écran 04) viendra ici ;
/// en attendant : salut, carte de membre, statut de joueur, ce qui arrive.
class HomePage extends ConsumerWidget {
  const HomePage({super.key});

  void _showMemberCode(BuildContext context, String code) {
    showDialog<void>(
      context: context,
      builder: (_) => Dialog(backgroundColor: Colors.transparent, child: MemberCodeCard(code: code, qrSize: 220)),
    );
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final session = ref.watch(sessionProvider);
    final user = session.user!;
    final caps = session.capabilities;
    final fan = user.isFemale ? 'Makarimista' : 'Makarimiste';
    listenToNewNotifications(ref);

    return Scaffold(
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(myInvitationsProvider);
          ref.invalidate(groupsProvider);
          ref.invalidate(notificationsProvider);
          await ref.read(sessionProvider.notifier).refreshProfile();
        },
        child: EmmScreenBody(
          children: [
            Row(
              children: [
                const EmmCrest(size: 44),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Salut ${user.firstName} 👋', style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w900)),
                      Text(fan, style: const TextStyle(color: EmmColors.gold300, fontWeight: FontWeight.w700)),
                    ],
                  ),
                ),
                const NotificationBell(),
              ],
            ),
            const SizedBox(height: 18),
            _FanCard(name: user.fullName, fan: fan, code: user.memberCode, female: user.isFemale, onTap: () => _showMemberCode(context, user.memberCode)),
            const SizedBox(height: 14),
            if (caps.isPlayer)
              EmmNote(
                icon: Icons.sports_soccer,
                child: Text('Tu es joueur ${caps.playerCategory ?? ''} cette saison · ID ${caps.playerId ?? ''}'),
              )
            else if (user.hasPendingPlayerRequest)
              const EmmNote(
                icon: Icons.sports_soccer,
                child: Text("Demande de joueur en attente : donne ton ID à ton coach pour qu'il t'ajoute à son groupe."),
              ),
            if (!user.hasRecoveryContact) ...[
              const SizedBox(height: 10),
              const EmmNote(
                warning: true,
                icon: Icons.warning_amber_rounded,
                child: Text('Ajoute un e-mail ou un téléphone dans ton profil pour ne jamais perdre ton compte.'),
              ),
            ],
            const NotificationsSection(),
            const MyGroupsSection(),
            const EmmSectionTitle('Bientôt dans l\'app'),
            const _SoonTile(icon: Icons.newspaper_rounded, title: 'Actualités & stories', subtitle: 'Le fil du club, les communiqués, les résultats'),
            const _SoonTile(icon: Icons.sports_score_rounded, title: 'Prochain match', subtitle: 'Compte à rebours, alertes de but, homme du match'),
            const _SoonTile(icon: Icons.confirmation_number_outlined, title: 'Billets & abonnements', subtitle: 'Achat en ligne, billet QR dans ton téléphone'),
            const _SoonTile(icon: Icons.stars_rounded, title: 'Makarem Fans', subtitle: 'Tes points de fidélité et tes récompenses'),
          ],
        ),
      ),
    );
  }
}

/// Carte de fan Makarimiste / Makarimista (écran 03 et 09 de la maquette).
class _FanCard extends StatelessWidget {
  const _FanCard({required this.name, required this.fan, required this.code, required this.female, required this.onTap});

  final String name;
  final String fan;
  final String code;
  final bool female;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final gradient = female
        ? const LinearGradient(colors: [Color(0xFF9FDCF7), Color(0xFF4BA8DE)], begin: Alignment.topLeft, end: Alignment.bottomRight)
        : const LinearGradient(colors: [EmmColors.navy700, EmmColors.navy950], begin: Alignment.topLeft, end: Alignment.bottomRight);
    final ink = female ? EmmColors.navy900 : Colors.white;
    final accent = female ? EmmColors.navy800 : EmmColors.gold300;

    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(20),
      child: Container(
        padding: const EdgeInsets.all(18),
        decoration: BoxDecoration(
          gradient: gradient,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: EmmColors.gold500.withValues(alpha: .6)),
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(fan.toUpperCase(), style: TextStyle(color: accent, fontWeight: FontWeight.w900, letterSpacing: 2, fontSize: 12)),
                  const SizedBox(height: 10),
                  Text(name, style: TextStyle(color: ink, fontWeight: FontWeight.w900, fontSize: 18)),
                  const SizedBox(height: 4),
                  Text('EMM · 1937 · $code', style: TextStyle(color: ink.withValues(alpha: .8), fontFamily: 'monospace', fontWeight: FontWeight.w700)),
                ],
              ),
            ),
            Column(
              children: [
                Icon(Icons.qr_code_2_rounded, size: 40, color: accent),
                Text('Mon ID', style: TextStyle(color: ink, fontSize: 10, fontWeight: FontWeight.w800)),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _SoonTile extends StatelessWidget {
  const _SoonTile({required this.icon, required this.title, required this.subtitle});

  final IconData icon;
  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(16)),
      child: Row(
        children: [
          Container(
            width: 42,
            height: 42,
            decoration: BoxDecoration(color: Colors.white.withValues(alpha: .06), borderRadius: BorderRadius.circular(12)),
            child: Icon(icon, color: EmmColors.cyan500),
          ),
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
          const Text('BIENTÔT', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w900, color: EmmColors.gold300)),
        ],
      ),
    );
  }
}
