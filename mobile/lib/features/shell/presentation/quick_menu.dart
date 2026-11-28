import 'package:flutter/material.dart';

import '../../../app/theme.dart';
import '../../auth/presentation/account_created_page.dart';
import '../domain/app_space.dart';

/// Menu rapide ouvert par le blason central, adapté à l'espace (légende de la maquette).
Future<void> showQuickMenu(BuildContext context, {required AppSpace space, required String memberCode}) {
  return showModalBottomSheet<void>(
    context: context,
    backgroundColor: EmmColors.navy800,
    showDragHandle: true,
    shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
    builder: (sheetContext) {
      void soon(String what) {
        Navigator.of(sheetContext).pop();
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$what : bientôt disponible.')));
      }

      final actions = <_QuickAction>[
        _QuickAction(
          icon: Icons.qr_code_2_rounded,
          label: 'Mon ID',
          onTap: () {
            Navigator.of(sheetContext).pop();
            showDialog<void>(
              context: context,
              builder: (_) => Dialog(backgroundColor: Colors.transparent, child: MemberCodeCard(code: memberCode, qrSize: 220)),
            );
          },
        ),
        ...switch (space) {
          AppSpace.supporter => [
              _QuickAction(icon: Icons.confirmation_number_outlined, label: 'Mon billet', onTap: () => soon('Billets')),
              _QuickAction(icon: Icons.volunteer_activism_outlined, label: 'Soutenir EMM', onTap: () => soon('Soutenir le club')),
              _QuickAction(icon: Icons.live_tv_rounded, label: 'Direct', onTap: () => soon('EMM TV en direct')),
            ],
          AppSpace.staff => [
              _QuickAction(icon: Icons.fact_check_outlined, label: 'Faire l\'appel', onTap: () => soon('Présences')),
              _QuickAction(icon: Icons.person_add_alt_1_rounded, label: 'Ajouter un joueur', onTap: () => soon('Groupes')),
              _QuickAction(icon: Icons.campaign_outlined, label: 'Message important', onTap: () => soon('Messagerie')),
            ],
          AppSpace.admin => [
              _QuickAction(icon: Icons.manage_accounts_outlined, label: 'Attribuer un rôle', onTap: () => soon('Rôles')),
              _QuickAction(icon: Icons.how_to_reg_outlined, label: 'Demandes', onTap: () => soon('Demandes de joueur')),
              _QuickAction(icon: Icons.send_rounded, label: 'Publier', onTap: () => soon('Publication')),
            ],
        },
      ];

      return SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
          child: GridView.count(
            crossAxisCount: 4,
            shrinkWrap: true,
            mainAxisSpacing: 12,
            crossAxisSpacing: 12,
            children: actions,
          ),
        ),
      );
    },
  );
}

class _QuickAction extends StatelessWidget {
  const _QuickAction({required this.icon, required this.label, required this.onTap});

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      borderRadius: BorderRadius.circular(16),
      onTap: onTap,
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(gradient: EmmColors.brandGradient, borderRadius: BorderRadius.circular(14)),
            child: Icon(icon, color: Colors.white),
          ),
          const SizedBox(height: 6),
          Text(label, textAlign: TextAlign.center, maxLines: 2, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
        ],
      ),
    );
  }
}
