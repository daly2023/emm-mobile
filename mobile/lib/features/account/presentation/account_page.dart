import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_note.dart';
import '../../auth/application/session_controller.dart';
import '../../auth/domain/device_session.dart';
import '../../auth/presentation/account_created_page.dart';

/// Liste des appareils connectés, rechargée à la demande.
final devicesProvider = FutureProvider.autoDispose<List<DeviceSession>>(
  (ref) => ref.read(authApiProvider).devices(),
);

/// Écran 33 · Mon compte & sécurité.
class AccountPage extends ConsumerWidget {
  const AccountPage({super.key});

  Future<void> _refresh(WidgetRef ref) async {
    ref.invalidate(devicesProvider);
    await ref.read(sessionProvider.notifier).refreshProfile();
  }

  void _showMemberCode(BuildContext context, String code) {
    showDialog<void>(
      context: context,
      builder: (_) => Dialog(
        backgroundColor: Colors.transparent,
        child: MemberCodeCard(code: code, qrSize: 220),
      ),
    );
  }

  void _soon(BuildContext context, String what) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$what : bientôt disponible.')));

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(sessionProvider).user!;
    final devices = ref.watch(devicesProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Mon compte', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: RefreshIndicator(
        onRefresh: () => _refresh(ref),
        child: EmmScreenBody(
          children: [
            Row(
              children: [
                const EmmCrest(size: 52),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(user.fullName, style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w900)),
                      Text(
                        user.isFemale ? 'Makarimista' : 'Makarimiste',
                        style: const TextStyle(color: EmmColors.gold300, fontWeight: FontWeight.w700),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            if (user.hasPendingPlayerRequest) ...[
              const SizedBox(height: 14),
              const EmmNote(
                icon: Icons.sports_soccer,
                child: Text('Demande de joueur en attente : donne ton ID à ton coach pour qu\'il t\'ajoute à son groupe.'),
              ),
            ],
            const EmmSectionTitle('Mes identifiants'),
            EmmInfoRow(
              label: 'Identifiant de connexion',
              trailing: SelectableText(user.username, style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w800)),
            ),
            EmmInfoRow(
              label: 'Mon ID · à donner au coach',
              trailing: InkWell(
                onTap: () => _showMemberCode(context, user.memberCode),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      user.memberCode,
                      style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w800, color: EmmColors.gold300),
                    ),
                    const SizedBox(width: 6),
                    const Icon(Icons.qr_code_2, size: 18, color: EmmColors.gold300),
                  ],
                ),
              ),
            ),
            const EmmSectionTitle('Récupération du compte'),
            EmmInfoRow(
              label: user.email ?? 'E-mail',
              trailing: _ContactStatus(
                present: user.email != null,
                verified: user.isEmailVerified,
                onAdd: () => _soon(context, 'Ajouter un e-mail'),
              ),
            ),
            EmmInfoRow(
              label: user.phone ?? 'Téléphone',
              trailing: _ContactStatus(
                present: user.phone != null,
                verified: user.isPhoneVerified,
                onAdd: () => _soon(context, 'Ajouter un téléphone'),
              ),
            ),
            if (!user.hasRecoveryContact) ...[
              const SizedBox(height: 10),
              const EmmNote(
                warning: true,
                icon: Icons.warning_amber_rounded,
                child: Text('Ajoute un e-mail ou un numéro pour ne jamais perdre ton compte.'),
              ),
            ],
            const EmmSectionTitle('Appareils connectés'),
            devices.when(
              loading: () => const Padding(
                padding: EdgeInsets.all(16),
                child: Center(child: CircularProgressIndicator(color: EmmColors.gold500)),
              ),
              error: (error, _) => EmmErrorBanner(error is ApiException ? error.message : 'Impossible de charger les appareils.'),
              data: (list) => Column(children: [for (final d in list) _DeviceTile(device: d)]),
            ),
            const SizedBox(height: 24),
            EmmButton(
              label: 'Se déconnecter',
              style: EmmButtonStyle.ghost,
              icon: const Icon(Icons.logout, color: EmmColors.danger, size: 18),
              onPressed: () => ref.read(sessionProvider.notifier).logout(),
            ),
          ],
        ),
      ),
    );
  }
}

class _ContactStatus extends StatelessWidget {
  const _ContactStatus({required this.present, required this.verified, required this.onAdd});

  final bool present;
  final bool verified;
  final VoidCallback onAdd;

  @override
  Widget build(BuildContext context) {
    if (!present) {
      return InkWell(
        onTap: onAdd,
        child: const Text('+ Ajouter', style: TextStyle(color: EmmColors.cyan500, fontWeight: FontWeight.w800)),
      );
    }
    return Text(
      verified ? '✓ vérifié' : 'non vérifié',
      style: TextStyle(color: verified ? EmmColors.ok : EmmColors.ink400, fontWeight: FontWeight.w800),
    );
  }
}

class _DeviceTile extends ConsumerWidget {
  const _DeviceTile({required this.device});

  final DeviceSession device;

  Future<void> _revoke(BuildContext context, WidgetRef ref) async {
    final messenger = ScaffoldMessenger.of(context);
    try {
      await ref.read(authApiProvider).revokeDevice(device.id);
      ref.invalidate(devicesProvider);
      messenger.showSnackBar(SnackBar(content: Text('${device.label} a été déconnecté.')));
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  String _lastSeen() {
    final seen = device.lastSeenAt;
    if (seen == null) return '';
    final diff = DateTime.now().difference(seen.toLocal());
    if (diff.inMinutes < 2) return 'maintenant';
    if (diff.inHours < 1) return 'il y a ${diff.inMinutes} min';
    if (diff.inDays < 1) return 'il y a ${diff.inHours} h';
    return 'il y a ${diff.inDays} j';
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final icon = switch (device.platform) { 'web' => Icons.laptop, _ => Icons.smartphone };
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(14)),
      child: Row(
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(color: Colors.white.withValues(alpha: .06), borderRadius: BorderRadius.circular(12)),
            child: Icon(icon, color: EmmColors.cyan500, size: 20),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(device.label, style: const TextStyle(fontWeight: FontWeight.w800)),
                Text(_lastSeen(), style: const TextStyle(fontSize: 11, color: EmmColors.ink400)),
              ],
            ),
          ),
          if (device.isCurrent)
            const Text('CET APPAREIL', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, color: EmmColors.ok))
          else
            TextButton(
              onPressed: () => _revoke(context, ref),
              child: const Text('Déconnecter', style: TextStyle(color: EmmColors.danger, fontWeight: FontWeight.w800, fontSize: 12)),
            ),
        ],
      ),
    );
  }
}
