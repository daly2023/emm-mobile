import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_note.dart';
import '../data/groups_api.dart';
import '../domain/group_models.dart';
import 'group_detail_page.dart';

/// Onglet Groupes du staff (écran 21) : les groupes des catégories que je gère.
class GroupsPage extends ConsumerWidget {
  const GroupsPage({super.key});

  Future<void> _create(BuildContext context, WidgetRef ref) async {
    final created = await showDialog<GroupSummary>(context: context, builder: (_) => const _CreateGroupDialog());
    if (created != null && context.mounted) {
      ref.invalidate(groupsProvider);
      await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => GroupDetailPage(groupId: created.id)));
      ref.invalidate(groupsProvider);
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final groups = ref.watch(groupsProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Mes groupes', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: RefreshIndicator(
        onRefresh: () => ref.refresh(groupsProvider.future),
        child: EmmScreenBody(
          children: [
            groups.when(
              loading: () => const Padding(padding: EdgeInsets.all(32), child: Center(child: CircularProgressIndicator(color: EmmColors.gold500))),
              error: (e, _) => EmmErrorBanner(e is ApiException ? e.message : 'Impossible de charger les groupes.'),
              data: (list) {
                final managed = list.where((g) => g.canManage).toList();
                if (managed.isEmpty) {
                  return const EmmNote(
                    icon: Icons.groups_rounded,
                    child: Text(
                      "Tu n'as pas encore de groupe. Crée le groupe de ta catégorie, puis ajoute tes joueurs "
                      'avec leur ID membre (M-…).',
                    ),
                  );
                }
                return Column(children: [for (final g in managed) _GroupCard(group: g)]);
              },
            ),
            const SizedBox(height: 16),
            EmmButton(
              label: 'Créer un groupe',
              icon: const Icon(Icons.add_rounded, color: Colors.white, size: 20),
              onPressed: () => _create(context, ref),
            ),
            const SizedBox(height: 14),
            const EmmNote(
              child: Text(
                'Les groupes appartiennent à la catégorie, pas à toi : si tu quittes ton rôle, '
                'le prochain coach les récupère avec tout leur historique.',
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _GroupCard extends ConsumerWidget {
  const _GroupCard({required this.group});

  final GroupSummary group;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(18)),
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: () async {
          await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => GroupDetailPage(groupId: group.id)));
          ref.invalidate(groupsProvider);
        },
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Container(
                width: 48,
                height: 48,
                decoration: BoxDecoration(gradient: EmmColors.brandGradient, borderRadius: BorderRadius.circular(14)),
                alignment: Alignment.center,
                child: Text(group.category.code, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(group.title, style: const TextStyle(fontWeight: FontWeight.w900)),
                    const SizedBox(height: 2),
                    Text('${group.playersCount} joueur(s) · saison ${group.season}', style: const TextStyle(fontSize: 12, color: EmmColors.ink400)),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right, color: EmmColors.ink400),
            ],
          ),
        ),
      ),
    );
  }
}

class _CreateGroupDialog extends ConsumerStatefulWidget {
  const _CreateGroupDialog();

  @override
  ConsumerState<_CreateGroupDialog> createState() => _CreateGroupDialogState();
}

class _CreateGroupDialogState extends ConsumerState<_CreateGroupDialog> {
  final _title = TextEditingController();
  List<CategoryOption>? _categories;
  CategoryOption? _selected;
  bool _loading = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    ref.read(groupsApiProvider).manageableCategories().then((list) {
      if (!mounted) return;
      setState(() {
        _categories = list;
        _selected = list.isNotEmpty ? list.first : null;
      });
    }).catchError((Object e) {
      if (mounted) setState(() => _error = e is ApiException ? e.message : 'Erreur de chargement.');
    });
  }

  @override
  void dispose() {
    _title.dispose();
    super.dispose();
  }

  Future<void> _create() async {
    if (_selected == null) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final group = await ref.read(groupsApiProvider).createGroup(categoryId: _selected!.id, title: _title.text);
      if (mounted) Navigator.of(context).pop(group);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final categories = _categories;
    return AlertDialog(
      backgroundColor: EmmColors.navy800,
      title: const Text('Nouveau groupe', style: TextStyle(fontWeight: FontWeight.w900)),
      content: categories == null && _error == null
          ? const SizedBox(height: 60, child: Center(child: CircularProgressIndicator()))
          : Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (categories != null && categories.isEmpty)
                  const Text("Tu ne gères aucune catégorie : l'administration doit d'abord te donner le rôle de coach.")
                else if (categories != null) ...[
                  const Text('Catégorie', style: TextStyle(color: EmmColors.ink400, fontSize: 12, fontWeight: FontWeight.w700)),
                  DropdownButton<CategoryOption>(
                    value: _selected,
                    isExpanded: true,
                    dropdownColor: EmmColors.navy800,
                    items: [for (final c in categories) DropdownMenuItem(value: c, child: Text(c.label))],
                    onChanged: (c) => setState(() => _selected = c),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _title,
                    decoration: const InputDecoration(hintText: 'Nom (facultatif) · ex. U13 · Gardiens'),
                  ),
                ],
                if (_error != null) ...[const SizedBox(height: 10), Text(_error!, style: const TextStyle(color: EmmColors.danger))],
              ],
            ),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Annuler')),
        if (categories != null && categories.isNotEmpty)
          TextButton(onPressed: _loading ? null : _create, child: Text(_loading ? 'Création…' : 'Créer')),
      ],
    );
  }
}
