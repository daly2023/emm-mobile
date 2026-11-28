import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../../groups/data/groups_api.dart';
import '../data/attendance_api.dart';
import 'format.dart';

/// Créer une séance pour un de mes groupes (écran 22 · Planning).
class CreateSessionPage extends ConsumerStatefulWidget {
  const CreateSessionPage({super.key});

  @override
  ConsumerState<CreateSessionPage> createState() => _CreateSessionPageState();
}

class _CreateSessionPageState extends ConsumerState<CreateSessionPage> {
  final _location = TextEditingController();
  final _notes = TextEditingController();
  String? _groupId;
  String _type = 'training';
  late DateTime _date = DateTime.now();
  TimeOfDay _time = const TimeOfDay(hour: 18, minute: 0);
  int _durationMinutes = 90;
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _location.dispose();
    _notes.dispose();
    super.dispose();
  }

  DateTime get _start => DateTime(_date.year, _date.month, _date.day, _time.hour, _time.minute);

  Future<void> _pickDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _date,
      firstDate: DateTime.now().subtract(const Duration(days: 30)),
      lastDate: DateTime.now().add(const Duration(days: 365)),
    );
    if (picked != null) setState(() => _date = picked);
  }

  Future<void> _pickTime() async {
    final picked = await showTimePicker(context: context, initialTime: _time);
    if (picked != null) setState(() => _time = picked);
  }

  Future<void> _save() async {
    if (_groupId == null) {
      setState(() => _error = 'Choisis le groupe.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await ref.read(attendanceApiProvider).create(
            groupId: _groupId!,
            type: _type,
            startsAt: _start,
            endsAt: _start.add(Duration(minutes: _durationMinutes)),
            location: _location.text.trim(),
            notes: _notes.text.trim(),
          );
      if (mounted) Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final groups = (ref.watch(groupsProvider).valueOrNull ?? const []).where((g) => g.canManage).toList();
    if (_groupId == null && groups.length == 1) _groupId = groups.first.id;

    return Scaffold(
      appBar: AppBar(title: const Text('Nouvelle séance', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: EmmScreenBody(
        children: [
          const EmmLabel('Groupe'),
          if (groups.isEmpty)
            const Padding(
              padding: EdgeInsets.only(top: 8),
              child: EmmNote(child: Text("Crée d'abord le groupe de ta catégorie (onglet Groupes).")),
            )
          else
            DropdownButton<String>(
              value: _groupId,
              isExpanded: true,
              hint: const Text('Choisir le groupe'),
              dropdownColor: EmmColors.navy800,
              items: [for (final g in groups) DropdownMenuItem(value: g.id, child: Text(g.title))],
              onChanged: (v) => setState(() => _groupId = v),
            ),
          const SizedBox(height: 14),
          const EmmLabel('Type'),
          const SizedBox(height: 6),
          SegmentedButton<String>(
            segments: const [
              ButtonSegment(value: 'training', label: Text('Entraînement')),
              ButtonSegment(value: 'match', label: Text('Match')),
              ButtonSegment(value: 'meeting', label: Text('Réunion')),
            ],
            selected: {_type},
            onSelectionChanged: (s) => setState(() => _type = s.first),
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(
                child: _PickerTile(icon: Icons.calendar_month, label: 'Date', value: formatDay(_date), onTap: _pickDate),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _PickerTile(icon: Icons.schedule, label: 'Heure', value: '${two(_time.hour)}:${two(_time.minute)}', onTap: _pickTime),
              ),
            ],
          ),
          const SizedBox(height: 14),
          const EmmLabel('Durée'),
          const SizedBox(height: 6),
          SegmentedButton<int>(
            segments: const [
              ButtonSegment(value: 60, label: Text('1 h')),
              ButtonSegment(value: 90, label: Text('1 h 30')),
              ButtonSegment(value: 120, label: Text('2 h')),
            ],
            selected: {_durationMinutes},
            onSelectionChanged: (s) => setState(() => _durationMinutes = s.first),
          ),
          const SizedBox(height: 14),
          EmmField(label: 'Lieu', controller: _location, hint: 'Stade Mustapha Ben Jannet'),
          EmmField(label: 'Remarque (facultatif)', controller: _notes, hint: 'Tenue bleue, RDV 17h45'),
          if (_error != null) ...[EmmErrorBanner(_error!), const SizedBox(height: 12)],
          EmmButton(label: 'Créer la séance', style: EmmButtonStyle.gold, loading: _saving, onPressed: groups.isEmpty ? null : _save),
        ],
      ),
    );
  }
}

class _PickerTile extends StatelessWidget {
  const _PickerTile({required this.icon, required this.label, required this.value, required this.onTap});

  final IconData icon;
  final String label;
  final String value;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(14),
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(14)),
        child: Row(
          children: [
            Icon(icon, color: EmmColors.cyan500, size: 20),
            const SizedBox(width: 8),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  EmmLabel(label),
                  Text(value, style: const TextStyle(fontWeight: FontWeight.w800)),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
