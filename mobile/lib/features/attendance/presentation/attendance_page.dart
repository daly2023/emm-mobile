import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_note.dart';
import '../data/attendance_api.dart';
import '../domain/attendance_models.dart';
import 'create_session_page.dart';
import 'format.dart';
import 'session_sheet_page.dart';

/// Onglet Présences du staff (écrans 22 et 23) : les séances de mes groupes.
class AttendancePage extends ConsumerStatefulWidget {
  const AttendancePage({super.key});

  @override
  ConsumerState<AttendancePage> createState() => _AttendancePageState();
}

class _AttendancePageState extends ConsumerState<AttendancePage> {
  bool _past = false;

  void _refresh() {
    ref.invalidate(upcomingSessionsProvider);
    ref.invalidate(pastSessionsProvider);
  }

  @override
  Widget build(BuildContext context) {
    final sessions = ref.watch(_past ? pastSessionsProvider : upcomingSessionsProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Présences', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: RefreshIndicator(
        onRefresh: () async => _refresh(),
        child: EmmScreenBody(
          children: [
            SegmentedButton<bool>(
              segments: const [
                ButtonSegment(value: false, label: Text('À venir'), icon: Icon(Icons.event_rounded, size: 16)),
                ButtonSegment(value: true, label: Text('Passées'), icon: Icon(Icons.history_rounded, size: 16)),
              ],
              selected: {_past},
              onSelectionChanged: (s) => setState(() => _past = s.first),
            ),
            const SizedBox(height: 14),
            sessions.when(
              loading: () => const Padding(padding: EdgeInsets.all(32), child: Center(child: CircularProgressIndicator(color: EmmColors.gold500))),
              error: (e, _) => EmmErrorBanner(e is ApiException ? e.message : 'Impossible de charger les séances.'),
              data: (list) => list.isEmpty
                  ? EmmNote(
                      icon: Icons.event_busy_rounded,
                      child: Text(_past ? 'Aucune séance passée.' : 'Aucune séance prévue. Crée la prochaine séance de ton groupe.'),
                    )
                  : Column(children: [for (final s in list) _SessionCard(session: s, onChanged: _refresh)]),
            ),
            const SizedBox(height: 16),
            EmmButton(
              label: 'Nouvelle séance',
              icon: const Icon(Icons.add_rounded, color: Colors.white, size: 20),
              onPressed: () async {
                final created = await Navigator.of(context).push<bool>(MaterialPageRoute(builder: (_) => const CreateSessionPage()));
                if (created == true) _refresh();
              },
            ),
          ],
        ),
      ),
    );
  }
}

class _SessionCard extends StatelessWidget {
  const _SessionCard({required this.session, required this.onChanged});

  final TrainingSession session;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = session;
    final icon = switch (s.type) { 'match' => Icons.sports_score_rounded, 'meeting' => Icons.groups_2_rounded, _ => Icons.sports_rounded };
    final done = s.marked > 0;
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(16)),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () async {
          await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => SessionSheetPage(sessionId: s.id)));
          onChanged();
        },
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Container(
                width: 52,
                padding: const EdgeInsets.symmetric(vertical: 8),
                decoration: BoxDecoration(gradient: EmmColors.brandGradient, borderRadius: BorderRadius.circular(14)),
                child: Column(
                  children: [
                    Icon(icon, color: Colors.white, size: 20),
                    const SizedBox(height: 2),
                    Text(formatTime(s.startsAt), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 12)),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('${s.typeLabel} · ${formatDay(s.startsAt)}', style: const TextStyle(fontWeight: FontWeight.w900)),
                    Text(
                      [s.groupTitle, if (s.location.isNotEmpty) s.location].join(' · '),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 12, color: EmmColors.ink400),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      done ? 'Appel fait · P ${s.summary['P']} · R ${s.summary['R']} · M ${s.summary['M']} · A ${s.summary['A']}' : "Appel à faire",
                      style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: done ? EmmColors.ok : EmmColors.gold300),
                    ),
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
