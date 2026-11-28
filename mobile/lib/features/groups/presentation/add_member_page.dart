import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../data/groups_api.dart';
import '../domain/group_models.dart';

/// Ajouter quelqu'un au groupe avec son ID membre (écran 21) :
/// 1. le coach tape l'ID → 2. l'app montre QUI c'est et CE QUI VA SE PASSER → 3. il confirme.
class AddMemberPage extends ConsumerStatefulWidget {
  const AddMemberPage({super.key, required this.groupId, required this.groupTitle});

  final String groupId;
  final String groupTitle;

  @override
  ConsumerState<AddMemberPage> createState() => _AddMemberPageState();
}

class _AddMemberPageState extends ConsumerState<AddMemberPage> {
  final _code = TextEditingController();
  AdditionPlan? _preview;
  bool _checking = false;
  bool _adding = false;
  String? _error;

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _check() async {
    if (_code.text.trim().isEmpty) return;
    setState(() {
      _checking = true;
      _error = null;
      _preview = null;
    });
    try {
      final plan = await ref.read(groupsApiProvider).lookup(widget.groupId, _code.text);
      setState(() => _preview = plan);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _checking = false);
    }
  }

  Future<void> _confirm() async {
    setState(() {
      _adding = true;
      _error = null;
    });
    try {
      final plan = await ref.read(groupsApiProvider).addMember(widget.groupId, _code.text);
      if (!mounted) return;
      final message = switch (plan.outcome) {
        'register' => '${plan.name} est maintenant joueur (${plan.playerId}).',
        'upgrade' => '${plan.name} ajouté en surclassement.',
        'invite' => 'Proposition envoyée à ${plan.name}. Il doit l\'accepter dans son app.',
        _ => '${plan.name} ajouté au groupe.',
      };
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
      Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _adding = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final preview = _preview;
    return Scaffold(
      appBar: AppBar(title: const Text('Ajouter au groupe', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: EmmScreenBody(
        children: [
          Text(widget.groupTitle, style: const TextStyle(color: EmmColors.ink200, fontWeight: FontWeight.w700)),
          const SizedBox(height: 14),
          EmmField(
            label: 'ID membre (dans le profil du joueur ou du parent)',
            controller: _code,
            hint: 'M-482137',
            monospace: true,
            textInputAction: TextInputAction.search,
            suffix: IconButton(icon: const Icon(Icons.search, color: EmmColors.cyan500), onPressed: _check),
          ),
          EmmButton(label: 'Vérifier', style: EmmButtonStyle.ghost, loading: _checking, onPressed: _check),
          const SizedBox(height: 16),
          if (_error != null) ...[EmmErrorBanner(_error!), const SizedBox(height: 12)],
          if (preview != null) ...[
            _PreviewCard(plan: preview),
            const SizedBox(height: 14),
            if (preview.allowed)
              EmmButton(
                label: preview.outcome == 'invite' ? 'Envoyer la proposition' : 'Confirmer l\'ajout',
                style: EmmButtonStyle.gold,
                loading: _adding,
                onPressed: _confirm,
              ),
          ],
          const SizedBox(height: 18),
          const EmmNote(
            child: Text(
              "Vérifie toujours le nom avant de confirmer. Un supporter qui n'a pas demandé à être joueur "
              "reçoit une proposition : il ne devient joueur que s'il l'accepte.",
            ),
          ),
        ],
      ),
    );
  }
}

class _PreviewCard extends StatelessWidget {
  const _PreviewCard({required this.plan});

  final AdditionPlan plan;

  @override
  Widget build(BuildContext context) {
    final color = plan.allowed ? EmmColors.ok : EmmColors.danger;
    final icon = switch (plan.outcome) {
      'register' => Icons.how_to_reg_rounded,
      'add' => Icons.person_add_alt_1_rounded,
      'upgrade' => Icons.trending_up_rounded,
      'invite' => Icons.mark_email_unread_outlined,
      'not_found' => Icons.search_off_rounded,
      _ => Icons.block_rounded,
    };
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: color.withValues(alpha: .08),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: color.withValues(alpha: .6)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: color, size: 28),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (plan.name.isNotEmpty) Text(plan.name, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 16)),
                if (plan.category != null || plan.playerId != null)
                  Text(
                    [if (plan.playerId != null) plan.playerId!, if (plan.category != null) 'catégorie ${plan.category}'].join(' · '),
                    style: const TextStyle(fontSize: 12, color: EmmColors.ink400),
                  ),
                const SizedBox(height: 6),
                Text(plan.message, style: const TextStyle(color: EmmColors.ink200, height: 1.4)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
