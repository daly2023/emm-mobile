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
import '../../shell/application/space_controller.dart';
import '../../shell/domain/app_space.dart';
import 'change_password_page.dart';
import 'edit_contact_page.dart';
import 'verify_email_page.dart';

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

  void _open(BuildContext context, Widget page) =>
      Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));

  Future<void> _revokeOthers(BuildContext context, WidgetRef ref) async {
    final messenger = ScaffoldMessenger.of(context);
    try {
      final message = await ref.read(authApiProvider).revokeOtherDevices();
      ref.invalidate(devicesProvider);
      messenger.showSnackBar(SnackBar(content: Text(message)));
    } on ApiException catch (error) {
      messenger.showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  Future<void> _confirmDelete(BuildContext context) async {
    await showDialog<void>(context: context, builder: (_) => const _DeleteAccountDialog());
  }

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
            const _SpaceSwitcher(),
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
            InkWell(
              onTap: () => _open(context, EditContactPage(kind: ContactKind.email, initialValue: user.email)),
              child: EmmInfoRow(
                label: user.email ?? 'E-mail',
                trailing: _ContactStatus(
                  present: user.email != null,
                  verified: user.isEmailVerified,
                  onAdd: () => _open(context, const EditContactPage(kind: ContactKind.email)),
                  onVerify: () => _open(context, const VerifyEmailPage()),
                ),
              ),
            ),
            InkWell(
              onTap: () => _open(context, EditContactPage(kind: ContactKind.phone, initialValue: user.phone)),
              child: EmmInfoRow(
                label: user.phone ?? 'Téléphone',
                trailing: _ContactStatus(
                  present: user.phone != null,
                  verified: user.isPhoneVerified,
                  onAdd: () => _open(context, const EditContactPage(kind: ContactKind.phone)),
                ),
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
            const EmmSectionTitle('Sécurité'),
            _ActionRow(
              icon: Icons.key_rounded,
              label: 'Changer mon mot de passe',
              onTap: () => _open(context, const ChangePasswordPage()),
            ),
            _ActionRow(
              icon: Icons.devices_outlined,
              label: 'Déconnecter tous les autres appareils',
              onTap: () => _revokeOthers(context, ref),
            ),
            const SizedBox(height: 24),
            EmmButton(
              label: 'Se déconnecter',
              style: EmmButtonStyle.ghost,
              icon: const Icon(Icons.logout, color: EmmColors.danger, size: 18),
              onPressed: () => ref.read(sessionProvider.notifier).logout(),
            ),
            const SizedBox(height: 18),
            Center(
              child: TextButton(
                onPressed: () => _confirmDelete(context),
                child: const Text(
                  'Supprimer mon compte',
                  style: TextStyle(color: EmmColors.danger, fontWeight: FontWeight.w700, fontSize: 12),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ContactStatus extends StatelessWidget {
  const _ContactStatus({required this.present, required this.verified, required this.onAdd, this.onVerify});

  final bool present;
  final bool verified;
  final VoidCallback onAdd;

  /// Pour l'e-mail : ouvrir la vérification. Absent pour le téléphone (SMS pas encore activés).
  final VoidCallback? onVerify;

  @override
  Widget build(BuildContext context) {
    if (!present) {
      return InkWell(
        onTap: onAdd,
        child: const Text('+ Ajouter', style: TextStyle(color: EmmColors.cyan500, fontWeight: FontWeight.w800)),
      );
    }
    if (verified) {
      return const Text('✓ vérifié', style: TextStyle(color: EmmColors.ok, fontWeight: FontWeight.w800));
    }
    if (onVerify != null) {
      return InkWell(
        onTap: onVerify,
        child: const Text('Vérifier', style: TextStyle(color: EmmColors.gold300, fontWeight: FontWeight.w800)),
      );
    }
    return const Text('non vérifié', style: TextStyle(color: EmmColors.ink400, fontWeight: FontWeight.w800));
  }
}

/// Choix de l'espace affiché, seulement si la personne en a plusieurs
/// (ex. un coach qui est aussi supporter).
class _SpaceSwitcher extends ConsumerWidget {
  const _SpaceSwitcher();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final spaces = ref.watch(availableSpacesProvider);
    if (spaces.length < 2) return const SizedBox.shrink();
    final current = ref.watch(currentSpaceProvider);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const EmmSectionTitle('Mon espace'),
        SegmentedButton<AppSpace>(
          segments: [
            for (final s in spaces) ButtonSegment(value: s, label: Text(s.label), icon: Icon(s.icon, size: 16)),
          ],
          selected: {current},
          onSelectionChanged: (selection) => ref.read(currentSpaceProvider.notifier).choose(selection.first),
        ),
      ],
    );
  }
}

class _ActionRow extends StatelessWidget {
  const _ActionRow({required this.icon, required this.label, required this.onTap});

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 14),
        decoration: BoxDecoration(border: Border(bottom: BorderSide(color: Colors.white.withValues(alpha: .07)))),
        child: Row(
          children: [
            Icon(icon, size: 18, color: EmmColors.cyan500),
            const SizedBox(width: 12),
            Expanded(child: Text(label, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13))),
            const Icon(Icons.chevron_right, color: EmmColors.ink400),
          ],
        ),
      ),
    );
  }
}

/// Confirmation de la suppression du compte, avec le mot de passe.
class _DeleteAccountDialog extends ConsumerStatefulWidget {
  const _DeleteAccountDialog();

  @override
  ConsumerState<_DeleteAccountDialog> createState() => _DeleteAccountDialogState();
}

class _DeleteAccountDialogState extends ConsumerState<_DeleteAccountDialog> {
  final _password = TextEditingController();
  bool _loading = false;
  String? _error;

  @override
  void dispose() {
    _password.dispose();
    super.dispose();
  }

  Future<void> _delete() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await ref.read(sessionProvider.notifier).deleteAccount(_password.text);
      // L'aiguillage de l'app revient à l'accueil et ferme cette fenêtre.
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.fields['password'] ?? error.fields['current_password'] ?? error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      backgroundColor: EmmColors.navy800,
      title: const Text('Supprimer mon compte ?', style: TextStyle(fontWeight: FontWeight.w900)),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Ton compte sera supprimé définitivement : tes informations personnelles sont effacées et '
            'tu ne pourras plus te connecter. Ton historique au club (matchs, saisons) est conservé sans ton nom.',
            style: TextStyle(color: EmmColors.ink200, height: 1.5, fontSize: 13),
          ),
          const SizedBox(height: 14),
          TextField(
            controller: _password,
            obscureText: true,
            decoration: InputDecoration(hintText: 'Ton mot de passe, pour confirmer', errorText: _error, errorMaxLines: 3),
          ),
        ],
      ),
      actions: [
        TextButton(onPressed: _loading ? null : () => Navigator.of(context).pop(), child: const Text('Annuler')),
        TextButton(
          onPressed: _loading ? null : _delete,
          child: Text(
            _loading ? 'Suppression…' : 'Supprimer définitivement',
            style: const TextStyle(color: EmmColors.danger, fontWeight: FontWeight.w800),
          ),
        ),
      ],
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
