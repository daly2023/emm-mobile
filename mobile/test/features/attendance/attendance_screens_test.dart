import 'package:emm/app/theme.dart';
import 'package:emm/features/attendance/data/attendance_api.dart';
import 'package:emm/features/attendance/domain/attendance_models.dart';
import 'package:emm/features/attendance/presentation/attendance_page.dart';
import 'package:emm/features/attendance/presentation/session_sheet_page.dart';
import 'package:emm/features/auth/application/session_controller.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import '../auth/screens_test.dart' show MemoryTokenStorage;

final _session = TrainingSession(
  id: 's1',
  groupId: 'g1',
  groupTitle: 'Minimes U13 · 2026-27',
  category: 'U13',
  type: 'training',
  startsAt: DateTime.now().add(const Duration(hours: 2)),
  location: 'Stade',
  marked: 0,
  summary: const {'P': 0, 'R': 0, 'M': 0, 'A': 0},
);

/// Faux serveur : garde la feuille envoyée.
class _FakeAttendanceApi implements AttendanceApi {
  List<AttendanceEntry>? sent;

  @override
  Future<int> saveSheet(String id, List<AttendanceEntry> entries) async {
    sent = entries;
    return entries.length;
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Future<void> _pump(WidgetTester tester, Widget page, List<Override> overrides) async {
  tester.view.physicalSize = const Size(600, 1800);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [tokenStorageProvider.overrideWithValue(MemoryTokenStorage()), ...overrides],
      child: MaterialApp(theme: buildEmmTheme(googleFonts: false), home: page),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('la liste montre la séance avec « Appel à faire »', (tester) async {
    await _pump(tester, const AttendancePage(), [upcomingSessionsProvider.overrideWith((ref) async => [_session])]);
    expect(find.textContaining('Entraînement · '), findsOneWidget);
    expect(find.text('Minimes U13 · 2026-27 · Stade'), findsOneWidget);
    expect(find.text('Appel à faire'), findsOneWidget);
    expect(find.text('Nouvelle séance'), findsOneWidget);
  });

  testWidgets('feuille d\'appel : « Tous présents », un absent justifié, puis enregistrement', (tester) async {
    final api = _FakeAttendanceApi();
    final detail = SessionDetail(
      session: _session,
      canMark: true,
      canManage: true,
      roster: const [
        RosterLine(playerId: 'EMM-FB-0001', firstName: 'Ali', lastName: 'Ben', isUpgraded: false, unjustifiedAbsences: 0, alert: false),
        RosterLine(playerId: 'EMM-FB-0002', firstName: 'Sami', lastName: 'Ben', isUpgraded: true, unjustifiedAbsences: 3, alert: true),
      ],
    );
    await _pump(tester, const SessionSheetPage(sessionId: 's1'), [
      sessionDetailProvider.overrideWith((ref, id) async => detail),
      attendanceApiProvider.overrideWithValue(api),
    ]);

    expect(find.text('2 joueur(s) à noter'), findsOneWidget);
    expect(find.text('surclassé · ⚠ 3 absences non justifiées'), findsOneWidget);

    await tester.tap(find.text('Tous présents'));
    await tester.pump();
    expect(find.text('Tout le monde est noté'), findsOneWidget);

    // Sami finalement absent, absence justifiée
    await tester.tap(find.text('A').last);
    await tester.pump();
    await tester.tap(find.byType(Checkbox));
    await tester.pump();

    await tester.tap(find.text("Enregistrer l'appel"));
    await tester.pump();
    final sent = {for (final e in api.sent!) e.playerId: e};
    expect(sent['EMM-FB-0001']!.status, PresenceStatus.present);
    expect(sent['EMM-FB-0002']!.status, PresenceStatus.absent);
    expect(sent['EMM-FB-0002']!.justified, isTrue);
  });
}
