import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../../app/theme.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../application/session_controller.dart';

/// Écran 03 bis · Compte créé : l'identifiant de connexion et Mon ID (avec QR) à donner au coach.
class AccountCreatedPage extends ConsumerWidget {
  const AccountCreatedPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(sessionProvider).user!;
    return Scaffold(
      body: EmmScreenBody(
        children: [
          const SizedBox(height: 24),
          const Center(child: EmmBigIcon(icon: Icons.check_rounded, gold: true)),
          const SizedBox(height: 14),
          Text(
            'Bienvenue ${user.firstName} !',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 4),
          const Text(
            'Ton compte est actif. Note bien ces deux informations.',
            textAlign: TextAlign.center,
            style: TextStyle(color: EmmColors.ink200),
          ),
          const SizedBox(height: 22),
          const EmmLabel('Ton identifiant de connexion · pour te connecter'),
          const SizedBox(height: 6),
          IdentifierBox(value: user.username),
          const Padding(
            padding: EdgeInsets.only(top: 6),
            child: Text(
              'Toujours visible dans ton profil',
              style: TextStyle(color: EmmColors.ok, fontWeight: FontWeight.w700, fontSize: 11),
            ),
          ),
          const SizedBox(height: 16),
          MemberCodeCard(code: user.memberCode),
          const SizedBox(height: 14),
          if (user.hasPendingPlayerRequest)
            const EmmNote(
              icon: Icons.sports_soccer,
              child: Text.rich(
                TextSpan(
                  children: [
                    TextSpan(
                      text: 'Tu as coché « Je suis joueur du club » : ',
                      style: TextStyle(fontWeight: FontWeight.w800, color: Colors.white),
                    ),
                    TextSpan(
                      text:
                          "donne ton ID à ton coach. Dès qu'il t'ajoute au groupe de ta catégorie, ton espace joueur s'ouvre.",
                    ),
                  ],
                ),
              ),
            ),
          if (!user.hasRecoveryContact) ...[
            const SizedBox(height: 10),
            const EmmNote(
              warning: true,
              icon: Icons.warning_amber_rounded,
              child: Text(
                "Tu n'as donné ni e-mail ni téléphone : pense à en ajouter un depuis ton compte pour pouvoir le récupérer.",
              ),
            ),
          ],
          const SizedBox(height: 20),
          EmmButton(
            label: "Entrer dans l'app",
            onPressed: () => ref.read(sessionProvider.notifier).acknowledgeWelcome(),
          ),
        ],
      ),
    );
  }
}

/// Case qui affiche un identifiant en police à chasse fixe.
class IdentifierBox extends StatelessWidget {
  const IdentifierBox({super.key, required this.value});

  final String value;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      decoration: BoxDecoration(
        color: EmmColors.navy800,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: Colors.white.withValues(alpha: .08)),
      ),
      child: SelectableText(
        value,
        style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w800, fontSize: 16, letterSpacing: 1),
      ),
    );
  }
}

/// Carte blanche avec le QR et l'ID membre (à faire scanner par le coach).
class MemberCodeCard extends StatelessWidget {
  const MemberCodeCard({super.key, required this.code, this.qrSize = 170});

  final String code;
  final double qrSize;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(24)),
      child: Column(
        children: [
          QrImageView(
            data: code,
            size: qrSize,
            backgroundColor: Colors.white,
            eyeStyle: const QrEyeStyle(eyeShape: QrEyeShape.square, color: EmmColors.navy800),
            dataModuleStyle: const QrDataModuleStyle(dataModuleShape: QrDataModuleShape.square, color: EmmColors.navy800),
          ),
          const SizedBox(height: 10),
          SelectableText(
            'Mon ID · $code',
            style: const TextStyle(color: EmmColors.navy900, fontWeight: FontWeight.w900, fontSize: 15, fontFamily: 'monospace'),
          ),
          const Text('À donner (ou faire scanner) à ton coach', style: TextStyle(color: Color(0xFF55607C), fontSize: 12)),
        ],
      ),
    );
  }
}
