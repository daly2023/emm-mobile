import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_note.dart';
import '../data/attendance_api.dart';
import '../domain/attendance_models.dart';
import 'format.dart';

/// Écran 23 · Feuille d'appel d'une séance : P / R / M / A pour chaque joueur du groupe.
class SessionSheetPage extends ConsumerWidget {
  const SessionSheetPage({super.key, required this.sessionId});

  final String sessionId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final detail = ref.watch(sessionDetailProvider(sessionId));
    return detail.when(
      loading: () => const Scaffold(body: Center(child: CircularProgressIndicator(color: EmmColors.gold500))),
      error: (e, _) => Scaffold(
        appBar: AppBar(),
        body: EmmScreenBody(children: [EmmErrorBanner(e is ApiException ? e.message : 'Impossible de charger la séance.')]),
      ),
      data: (d) => _Sheet(detail: d),
    );
  }
}

/// Saisie locale d'une ligne, avant l'enregistrement.
class _Line {
  _Line(this.roster) : status = roster.status, justified = roster.justified, note = roster.note;

  final RosterLine roster;
  PresenceStatus? status;
  bool justified;
  String note;
}

class _Sheet extends ConsumerStatefulWidget {
  const _Sheet({required this.detail});

  final SessionDetail detail;

  @override
  ConsumerState<_Sheet> createState() => _SheetState();
}

class _SheetState extends ConsumerState<_Sheet> {
  late final List<_Line> _lines = [for (final r in widget.detail.roster) _Line(r)];
  bool _saving = false;
  bool _dirty = false;

  TrainingSession get _session => widget.detail.session;

  void _set(_Line line, PresenceStatus status) => setState(() {
        line.status = status;
        if (!status.canBeJustified) line.justified = false;
        _dirty = true;
      });

  void _allPresent() => setState(() {
        for (final line in _lines) {
          line.status ??= PresenceStatus.present;
        }
        _dirty = true;
      });

  Future<void> _editNote(_Line line) async {
    final controller = TextEditingController(text: line.note);
    final note = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: EmmColors.navy800,
        title: Text('Note · ${line.roster.fullName}', style: const TextStyle(fontWeight: FontWeight.w900)),
        content: TextField(controller: controller, maxLength: 255, decoration: const InputDecoration(hintText: 'Ex. blessure à la cheville')),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Annuler')),
          TextButton(onPressed: () => Navigator.of(context).pop(controller.text.trim()), child: const Text('OK')),
        ],
      ),
    );
    if (note != null) {
      setState(() {
        line.note = note;
        _dirty = true;
      });
    }
  }

  Future<void> _save() async {
    final entries = [
      for (final line in _lines)
        if (line.status != null)
          AttendanceEntry(playerId: line.roster.playerId, status: line.status!, justified: line.justified, note: line.note),
    ];
    if (entries.isEmpty) return;
    setState(() => _saving = true);
    final messenger = ScaffoldMessenger.of(context);
    try {
      final saved = await ref.read(attendanceApiProvider).saveSheet(_session.id, entries);
      final missing = _lines.length - saved;
      messenger.showSnackBar(
        SnackBar(content: Text(missing > 0 ? 'Appel enregistré ($saved joueurs). $missing pas encore noté(s).' : 'Appel enregistré ✓')),
      );
      setState(() => _dirty = false);
      ref.invalidate(sessionDetailProvider(_session.id));
    } on ApiException catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _delete() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: EmmColors.navy800,
        title: const Text('Supprimer cette séance ?', style: TextStyle(fontWeight: FontWeight.w900)),
        content: const Text("L'appel déjà fait sera aussi supprimé.", style: TextStyle(color: EmmColors.ink200)),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(false), child: const Text('Annuler')),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Supprimer', style: TextStyle(color: EmmColors.danger, fontWeight: FontWeight.w800)),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      await ref.read(attendanceApiProvider).delete(_session.id);
      if (mounted) Navigator.of(context).pop();
    } on ApiException catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final canMark = widget.detail.canMark;
    final notMarked = _lines.where((l) => l.status == null).length;
    return Scaffold(
      appBar: AppBar(
        title: Text('${_session.typeLabel} · ${_session.category}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
        actions: [
          if (widget.detail.canManage)
            IconButton(tooltip: 'Supprimer la séance', icon: const Icon(Icons.delete_outline), onPressed: _delete),
        ],
      ),
      body: EmmScreenBody(
        children: [
          Text(
            [formatDayTime(_session.startsAt), if (_session.location.isNotEmpty) _session.location].join(' · '),
            style: const TextStyle(color: EmmColors.ink200, fontWeight: FontWeight.w700),
          ),
          if (_session.notes.isNotEmpty) ...[
            const SizedBox(height: 8),
            EmmNote(icon: Icons.sticky_note_2_outlined, child: Text(_session.notes)),
          ],
          const SizedBox(height: 14),
          if (_lines.isEmpty)
            const EmmNote(icon: Icons.groups_rounded, child: Text("Aucun joueur dans ce groupe : ajoute d'abord tes joueurs (onglet Groupes)."))
          else ...[
            if (canMark)
              Row(
                children: [
                  Expanded(
                    child: Text(
                      notMarked == 0 ? 'Tout le monde est noté' : '$notMarked joueur(s) à noter',
                      style: TextStyle(fontWeight: FontWeight.w800, color: notMarked == 0 ? EmmColors.ok : EmmColors.gold300),
                    ),
                  ),
                  TextButton.icon(
                    onPressed: notMarked == 0 ? null : _allPresent,
                    icon: const Icon(Icons.done_all_rounded),
                    label: const Text('Tous présents'),
                  ),
                ],
              ),
            const SizedBox(height: 6),
            for (final line in _lines)
              _PlayerRow(
                line: line,
                enabled: canMark,
                onStatus: (s) => _set(line, s),
                onJustified: (v) => setState(() {
                  line.justified = v;
                  _dirty = true;
                }),
                onNote: () => _editNote(line),
              ),
            const SizedBox(height: 16),
            if (canMark)
              EmmButton(
                label: _dirty ? "Enregistrer l'appel" : 'Appel enregistré',
                style: EmmButtonStyle.gold,
                loading: _saving,
                onPressed: _dirty ? _save : null,
              ),
          ],
        ],
      ),
    );
  }
}

class _PlayerRow extends StatelessWidget {
  const _PlayerRow({required this.line, required this.enabled, required this.onStatus, required this.onJustified, required this.onNote});

  final _Line line;
  final bool enabled;
  final ValueChanged<PresenceStatus> onStatus;
  final ValueChanged<bool> onJustified;
  final VoidCallback onNote;

  static const _colors = {
    PresenceStatus.present: EmmColors.ok,
    PresenceStatus.late: EmmColors.gold500,
    PresenceStatus.sick: EmmColors.cyan500,
    PresenceStatus.absent: EmmColors.danger,
  };

  @override
  Widget build(BuildContext context) {
    final r = line.roster;
    final tags = [
      if (r.isUpgraded) 'surclassé',
      if (r.alert) '⚠ ${r.unjustifiedAbsences} absences non justifiées',
    ];
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: EmmColors.navy800,
        borderRadius: BorderRadius.circular(14),
        border: r.alert ? Border.all(color: EmmColors.danger.withValues(alpha: .6)) : null,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(r.fullName, style: const TextStyle(fontWeight: FontWeight.w800)),
                    if (tags.isNotEmpty)
                      Text(tags.join(' · '), style: TextStyle(fontSize: 11, color: r.alert ? EmmColors.danger : EmmColors.ink400, fontWeight: FontWeight.w700)),
                  ],
                ),
              ),
              IconButton(
                tooltip: 'Note',
                visualDensity: VisualDensity.compact,
                icon: Icon(line.note.isEmpty ? Icons.edit_note_outlined : Icons.sticky_note_2, color: line.note.isEmpty ? EmmColors.ink400 : EmmColors.gold300),
                onPressed: enabled ? onNote : null,
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              for (final s in PresenceStatus.values) ...[
                Expanded(
                  child: _StatusButton(
                    status: s,
                    selected: line.status == s,
                    color: _colors[s]!,
                    onTap: enabled ? () => onStatus(s) : null,
                  ),
                ),
                if (s != PresenceStatus.absent) const SizedBox(width: 6),
              ],
            ],
          ),
          if (line.status?.canBeJustified ?? false)
            Row(
              children: [
                Checkbox(value: line.justified, onChanged: enabled ? (v) => onJustified(v ?? false) : null),
                const Text('Justifiée', style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700)),
              ],
            ),
          if (line.note.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 4),
              child: Text(line.note, style: const TextStyle(fontSize: 12, color: EmmColors.ink200, fontStyle: FontStyle.italic)),
            ),
        ],
      ),
    );
  }
}

class _StatusButton extends StatelessWidget {
  const _StatusButton({required this.status, required this.selected, required this.color, required this.onTap});

  final PresenceStatus status;
  final bool selected;
  final Color color;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Tooltip(
      message: status.label,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(10),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 150),
          height: 40,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: selected ? color : Colors.transparent,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: selected ? color : Colors.white.withValues(alpha: .15)),
          ),
          child: Text(
            status.code,
            style: TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: selected ? EmmColors.navy900 : Colors.white),
          ),
        ),
      ),
    );
  }
}
