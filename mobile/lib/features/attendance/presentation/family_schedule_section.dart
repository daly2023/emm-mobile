import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/widgets/emm_note.dart';
import '../data/attendance_api.dart';
import '../domain/attendance_models.dart';
import 'format.dart';

/// Couleur de chaque présence, la même que sur la feuille d'appel du coach.
const presenceColors = {
  PresenceStatus.present: EmmColors.ok,
  PresenceStatus.late: EmmColors.gold500,
  PresenceStatus.sick: EmmColors.cyan500,
  PresenceStatus.absent: EmmColors.danger,
};

/// Dans le détail d'un groupe, côté joueur et parent : les prochaines séances,
/// puis les présences de chacun de mes joueurs (moi-même ou mes enfants).
class FamilyScheduleSection extends ConsumerWidget {
  const FamilyScheduleSection({super.key, required this.groupId});

  final String groupId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final view = ref.watch(familyViewProvider(groupId));
    return view.when(
      loading: () => const Padding(
        padding: EdgeInsets.symmetric(vertical: 16),
        child: Center(child: CircularProgressIndicator(color: EmmColors.gold500)),
      ),
      error: (_, _) => const EmmErrorBanner('Impossible de charger les séances.'),
      data: (data) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const EmmSectionTitle('Prochaines séances'),
          if (data.upcoming.isEmpty)
            const EmmNote(icon: Icons.event_available_rounded, child: Text('Aucune séance prévue pour le moment.'))
          else
            for (final s in data.upcoming) _UpcomingTile(session: s),
          for (final p in data.players) ...[
            EmmSectionTitle(p.isMe ? 'Mes présences' : 'Présences de ${p.firstName}'),
            _PlayerAttendanceCard(player: p),
          ],
        ],
      ),
    );
  }
}

class _UpcomingTile extends StatelessWidget {
  const _UpcomingTile({required this.session});

  final FamilySession session;

  @override
  Widget build(BuildContext context) {
    final time = session.endsAt == null ? formatTime(session.startsAt) : '${formatTime(session.startsAt)} – ${formatTime(session.endsAt!)}';
    final icon = switch (session.type) { 'match' => Icons.sports_soccer, 'meeting' => Icons.groups_2_rounded, _ => Icons.directions_run_rounded };
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(color: EmmColors.navy800, borderRadius: BorderRadius.circular(14)),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: session.type == 'match' ? EmmColors.gold300 : EmmColors.cyan500),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${session.typeLabel} · ${formatDay(session.startsAt)}', style: const TextStyle(fontWeight: FontWeight.w800)),
                Text(
                  [time, if (session.location.isNotEmpty) session.location].join(' · '),
                  style: const TextStyle(fontSize: 12, color: EmmColors.ink200),
                ),
                if (session.notes.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text(session.notes, style: const TextStyle(fontSize: 12, color: EmmColors.ink400, fontStyle: FontStyle.italic)),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _PlayerAttendanceCard extends StatefulWidget {
  const _PlayerAttendanceCard({required this.player});

  final PlayerAttendance player;

  @override
  State<_PlayerAttendanceCard> createState() => _PlayerAttendanceCardState();
}

class _PlayerAttendanceCardState extends State<_PlayerAttendanceCard> {
  static const _shown = 5;
  bool _all = false;

  @override
  Widget build(BuildContext context) {
    final p = widget.player;
    final history = _all ? p.history : p.history.take(_shown).toList();
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: EmmColors.navy800,
        borderRadius: BorderRadius.circular(16),
        border: p.alert ? Border.all(color: EmmColors.danger.withValues(alpha: .6)) : null,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              for (final s in PresenceStatus.values) Expanded(child: _Count(status: s, count: p.counts[s.code] ?? 0)),
            ],
          ),
          if (p.alert) ...[
            const SizedBox(height: 10),
            Text(
              '${p.unjustifiedAbsences} absences non justifiées cette saison. Pense à prévenir le coach en cas d\'empêchement.',
              style: const TextStyle(fontSize: 12, color: EmmColors.danger, fontWeight: FontWeight.w700, height: 1.4),
            ),
          ],
          const SizedBox(height: 8),
          if (p.history.isEmpty)
            const Padding(
              padding: EdgeInsets.only(top: 6),
              child: Text('Aucune présence notée pour l\'instant.', style: TextStyle(fontSize: 12, color: EmmColors.ink400)),
            ),
          for (final m in history) _MarkRow(mark: m),
          if (p.history.length > _shown)
            TextButton(
              onPressed: () => setState(() => _all = !_all),
              child: Text(_all ? 'Voir moins' : 'Voir tout (${p.history.length})', style: const TextStyle(color: EmmColors.cyan500)),
            ),
        ],
      ),
    );
  }
}

class _Count extends StatelessWidget {
  const _Count({required this.status, required this.count});

  final PresenceStatus status;
  final int count;

  @override
  Widget build(BuildContext context) {
    final color = presenceColors[status]!;
    return Column(
      children: [
        Text('$count', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w900, color: color)),
        Text(status.label, style: const TextStyle(fontSize: 11, color: EmmColors.ink400)),
      ],
    );
  }
}

class _MarkRow extends StatelessWidget {
  const _MarkRow({required this.mark});

  final FamilyMark mark;

  @override
  Widget build(BuildContext context) {
    final color = presenceColors[mark.status]!;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        children: [
          Container(
            width: 26,
            height: 26,
            alignment: Alignment.center,
            decoration: BoxDecoration(color: color.withValues(alpha: .18), borderRadius: BorderRadius.circular(8)),
            child: Text(mark.status.code, style: TextStyle(fontWeight: FontWeight.w900, color: color, fontSize: 12)),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text('${mark.typeLabel} · ${formatDay(mark.startsAt)}', style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
          ),
          Text(
            [mark.status.label, if (mark.justified) 'justifié'].join(' · '),
            style: TextStyle(fontSize: 12, color: color, fontWeight: FontWeight.w700),
          ),
        ],
      ),
    );
  }
}
