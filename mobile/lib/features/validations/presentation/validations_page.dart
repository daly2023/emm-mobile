import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_note.dart';
import '../data/validations_api.dart';
import '../domain/validation_models.dart';

/// Onglet Validations de l'admin : ce qui attend une décision de l'administration.
class ValidationsPage extends ConsumerWidget {
  const ValidationsPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final exits = ref.watch(playerExitsProvider);
    final requests = ref.watch(pendingRequestsProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Validations', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(playerExitsProvider);
          ref.invalidate(pendingRequestsProvider);
        },
        child: EmmScreenBody(
          children: [
            EmmSectionTitle('Départs à confirmer${_count(exits)}'),
            exits.when(
              loading: () => const _Loading(),
              error: (e, _) => EmmErrorBanner(e is ApiException ? e.message : 'Erreur de chargement.'),
              data: (list) => list.isEmpty
                  ? const EmmNote(icon: Icons.check_circle_outline, child: Text('Aucun départ à confirmer.'))
                  : Column(children: [for (final e in list) _ExitCard(exit: e)]),
            ),
            EmmSectionTitle('Demandes de joueur en attente${_count(requests)}'),
            requests.when(
              loading: () => const _Loading(),
              error: (e, _) => EmmErrorBanner(e is ApiException ? e.message : 'Erreur de chargement.'),
              data: (list) => list.isEmpty
                  ? const EmmNote(icon: Icons.check_circle_outline, child: Text('Aucune demande en attente.'))
                  : Column(children: [for (final r in list) _RequestCard(request: r)]),
            ),
            const SizedBox(height: 14),
            const EmmNote(
              child: Text(
                "Normalement, c'est le coach qui accepte les joueurs en ajoutant leur ID à son groupe. "
                'Ici, tu traites ce qui reste : les demandes oubliées et les départs signalés par les coachs.',
              ),
            ),
          ],
        ),
      ),
    );
  }

  String _count(AsyncValue<List<Object>> value) {
    final n = value.valueOrNull?.length ?? 0;
    return n > 0 ? ' ($n)' : '';
  }
}

class _Loading extends StatelessWidget {
  const _Loading();

  @override
  Widget build(BuildContext context) =>
      const Padding(padding: EdgeInsets.all(20), child: Center(child: CircularProgressIndicator(color: EmmColors.gold500)));
}

class _Card extends StatelessWidget {
  const _Card({required this.icon, required this.title, required this.lines, required this.actions});

  final IconData icon;
  final String title;
  final List<String> lines;
  final List<Widget> actions;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(16)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, color: EmmColors.gold300, size: 20),
              const SizedBox(width: 8),
              Expanded(child: Text(title, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15))),
            ],
          ),
          const SizedBox(height: 6),
          for (final line in lines) Text(line, style: const TextStyle(fontSize: 12.5, color: EmmColors.ink200, height: 1.45)),
          const SizedBox(height: 10),
          Wrap(spacing: 8, runSpacing: 8, children: actions),
        ],
      ),
    );
  }
}

class _ExitCard extends ConsumerWidget {
  const _ExitCard({required this.exit});

  final PlayerExit exit;

  Future<void> _confirm(BuildContext context, WidgetRef ref) async {
    final reason = await _askText(context, title: 'Confirmer le départ de ${exit.name} ?', hint: 'Motif (facultatif)', confirm: 'Confirmer le départ');
    if (reason == null || !context.mounted) return;
    await _run(context, ref, () => ref.read(validationsApiProvider).confirmExit(exit.id, reason: reason), '${exit.name} a quitté le club pour la saison.');
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final when = exit.removedAt == null ? '' : ' le ${exit.removedAt!.day.toString().padLeft(2, '0')}/${exit.removedAt!.month.toString().padLeft(2, '0')}';
    return _Card(
      icon: Icons.logout_rounded,
      title: exit.name,
      lines: [
        '${exit.playerId} · catégorie ${exit.category}',
        'Retiré du groupe par ${exit.removedBy ?? 'son coach'}$when',
      ],
      actions: [
        FilledButton(
          style: FilledButton.styleFrom(backgroundColor: EmmColors.danger.withValues(alpha: .85)),
          onPressed: () => _confirm(context, ref),
          child: const Text('Confirmer le départ', style: TextStyle(fontWeight: FontWeight.w800)),
        ),
        OutlinedButton(
          onPressed: () => _run(
            context,
            ref,
            () => ref.read(validationsApiProvider).restorePlayer(exit.id),
            '${exit.name} reste au club et retourne dans son groupe.',
          ),
          child: const Text('Le garder'),
        ),
      ],
    );
  }
}

class _RequestCard extends ConsumerWidget {
  const _RequestCard({required this.request});

  final PendingPlayerRequest request;

  Future<void> _accept(BuildContext context, WidgetRef ref) async {
    final categoryId = await showDialog<String>(context: context, builder: (_) => _CategoryDialog(request: request));
    if (categoryId == null || !context.mounted) return;
    await _run(context, ref, () => ref.read(validationsApiProvider).acceptRequest(request.id, categoryId), '${request.name} est maintenant joueur.');
  }

  Future<void> _reject(BuildContext context, WidgetRef ref) async {
    final reason = await _askText(context, title: 'Refuser la demande de ${request.name} ?', hint: 'Motif (ex. inconnu du coach)', confirm: 'Refuser');
    if (reason == null || !context.mounted) return;
    await _run(context, ref, () => ref.read(validationsApiProvider).rejectRequest(request.id, reason: reason), 'Demande refusée.');
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final section = request.section == 'FB' ? 'Football' : 'Handball';
    return _Card(
      icon: request.forSelf ? Icons.person_outline : Icons.child_care_rounded,
      title: request.name,
      lines: [
        '$section${request.age != null ? ' · ${request.age} ans cette saison' : ''} · ID ${request.code}',
        request.forSelf ? 'Demande faite par lui-même' : 'Enfant · demande faite par ${request.requestedBy}',
      ],
      actions: [
        FilledButton(
          style: FilledButton.styleFrom(backgroundColor: EmmColors.ok),
          onPressed: () => _accept(context, ref),
          child: const Text('Accepter', style: TextStyle(fontWeight: FontWeight.w800)),
        ),
        OutlinedButton(onPressed: () => _reject(context, ref), child: const Text('Refuser')),
      ],
    );
  }
}

/// Choix de la catégorie à l'acceptation, avec celle proposée selon l'âge déjà sélectionnée.
class _CategoryDialog extends ConsumerStatefulWidget {
  const _CategoryDialog({required this.request});

  final PendingPlayerRequest request;

  @override
  ConsumerState<_CategoryDialog> createState() => _CategoryDialogState();
}

class _CategoryDialogState extends ConsumerState<_CategoryDialog> {
  List<ClubCategory>? _categories;
  String? _selected;

  @override
  void initState() {
    super.initState();
    ref.read(validationsApiProvider).categories(widget.request.section).then((list) {
      if (!mounted) return;
      setState(() {
        _categories = list;
        final suggested = widget.request.suggestedCategoryId;
        _selected = list.any((c) => c.id == suggested) ? suggested : (list.isNotEmpty ? list.first.id : null);
      });
    });
  }

  @override
  Widget build(BuildContext context) {
    final categories = _categories;
    return AlertDialog(
      backgroundColor: EmmColors.navy800,
      title: Text('Accepter ${widget.request.name}', style: const TextStyle(fontWeight: FontWeight.w900)),
      content: categories == null
          ? const SizedBox(height: 60, child: Center(child: CircularProgressIndicator()))
          : Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Catégorie pour la saison', style: TextStyle(color: EmmColors.ink400, fontSize: 12, fontWeight: FontWeight.w700)),
                DropdownButton<String>(
                  value: _selected,
                  isExpanded: true,
                  dropdownColor: EmmColors.navy800,
                  items: [
                    for (final c in categories)
                      DropdownMenuItem(
                        value: c.id,
                        child: Text('${c.name} ${c.code}${c.id == widget.request.suggestedCategoryId ? '  (selon son âge)' : ''}'),
                      ),
                  ],
                  onChanged: (v) => setState(() => _selected = v),
                ),
              ],
            ),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Annuler')),
        TextButton(onPressed: _selected == null ? null : () => Navigator.of(context).pop(_selected), child: const Text('Accepter')),
      ],
    );
  }
}

/// Petite fenêtre avec un champ texte facultatif. Renvoie le texte, ou null si annulé.
Future<String?> _askText(BuildContext context, {required String title, required String hint, required String confirm}) {
  final controller = TextEditingController();
  return showDialog<String>(
    context: context,
    builder: (context) => AlertDialog(
      backgroundColor: EmmColors.navy800,
      title: Text(title, style: const TextStyle(fontWeight: FontWeight.w900)),
      content: TextField(controller: controller, decoration: InputDecoration(hintText: hint)),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Annuler')),
        TextButton(onPressed: () => Navigator.of(context).pop(controller.text.trim()), child: Text(confirm)),
      ],
    ),
  );
}

/// Lance une action, affiche le résultat et recharge les deux listes.
Future<void> _run(BuildContext context, WidgetRef ref, Future<void> Function() action, String success) async {
  final messenger = ScaffoldMessenger.of(context);
  try {
    await action();
    messenger.showSnackBar(SnackBar(content: Text(success)));
  } on ApiException catch (e) {
    messenger.showSnackBar(SnackBar(content: Text(e.message)));
  }
  ref.invalidate(playerExitsProvider);
  ref.invalidate(pendingRequestsProvider);
}
