import 'package:emm/app/theme.dart';
import 'package:emm/features/attendance/data/attendance_api.dart';
import 'package:emm/features/attendance/domain/attendance_models.dart';
import 'package:emm/features/auth/application/session_controller.dart';
import 'package:emm/features/groups/data/groups_api.dart';
import 'package:emm/features/groups/domain/group_models.dart';
import 'package:emm/features/groups/presentation/add_member_page.dart';
import 'package:emm/features/groups/presentation/group_detail_page.dart';
import 'package:emm/features/groups/presentation/groups_page.dart';
import 'package:emm/features/groups/presentation/my_groups_section.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import '../auth/screens_test.dart' show MemoryTokenStorage;

const _u13 = CategoryOption(id: 'c1', code: 'U13', name: 'Minimes', section: 'FB');

GroupSummary _group({bool manage = true, String role = 'staff', int players = 2}) => GroupSummary(
      id: 'g1',
      title: 'Minimes U13 · 2026-27',
      category: _u13,
      season: '2026-27',
      playersCount: players,
      canManage: manage,
      isReadOnly: false,
      myRole: role,
    );

/// Faux client : renvoie des données fixes au lieu d'appeler le serveur.
class _FakeGroupsApi implements GroupsApi {
  AdditionPlan plan = const AdditionPlan(
    outcome: 'register',
    allowed: true,
    message: 'Demande de joueur en attente : il deviendra joueur de cette catégorie.',
    name: 'Ahmed Ben Ali',
  );

  @override
  Future<AdditionPlan> lookup(String groupId, String code) async => plan;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Future<void> _pump(WidgetTester tester, Widget page, {List<Override> overrides = const []}) async {
  tester.view.physicalSize = const Size(600, 1600);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [tokenStorageProvider.overrideWithValue(MemoryTokenStorage()), ...overrides],
      child: MaterialApp(theme: buildEmmTheme(googleFonts: false), home: Scaffold(body: page)),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('le coach voit ses groupes et le bouton de création', (tester) async {
    await _pump(tester, const GroupsPage(), overrides: [groupsProvider.overrideWith((ref) async => [_group()])]);
    expect(find.text('Minimes U13 · 2026-27'), findsOneWidget);
    expect(find.text('2 joueur(s) · saison 2026-27'), findsOneWidget);
    expect(find.text('Créer un groupe'), findsOneWidget);
  });

  testWidgets('détail : le coach peut ajouter et retirer, voit les surclassés et les propositions', (tester) async {
    final detail = GroupDetail(
      summary: _group(),
      players: const [
        GroupPlayer(playerId: 'EMM-FB-0001', firstName: 'Ahmed', lastName: 'Ben Ali', category: 'U13', isUpgraded: false, hasAccount: true),
        GroupPlayer(playerId: 'EMM-FB-0007', firstName: 'Amine', lastName: 'Gharbi', category: 'U11', isUpgraded: true, hasAccount: false),
      ],
      pendingInvitations: const [PendingInvitation(id: 'i1', name: 'Sami Sansdemande')],
    );
    await _pump(tester, const GroupDetailPage(groupId: 'g1'), overrides: [groupDetailProvider.overrideWith((ref, id) async => detail)]);

    expect(find.text('Ajouter par ID membre'), findsOneWidget);
    expect(find.text('Ajouter toute la catégorie U13'), findsOneWidget);
    expect(find.text('Sami Sansdemande'), findsOneWidget);
    expect(find.text('EMM-FB-0007 · surclassé (U11) · géré par ses parents'), findsOneWidget);
    expect(find.byTooltip('Retirer du groupe'), findsNWidgets(2));
  });

  testWidgets('détail : un joueur voit la liste sans pouvoir la modifier, les séances et ses présences', (tester) async {
    final detail = GroupDetail(summary: _group(manage: false, role: 'player'), players: const [], pendingInvitations: const []);
    final now = DateTime.now();
    final family = FamilyView(
      upcoming: [FamilySession(id: 's1', type: 'match', startsAt: now.add(const Duration(days: 1)), location: 'Stade Mahdia')],
      players: [
        PlayerAttendance(
          playerId: 'EMM-FB-0001',
          firstName: 'Ali',
          lastName: 'Test',
          isMe: true,
          counts: const {'P': 2, 'R': 0, 'M': 1, 'A': 3},
          unjustifiedAbsences: 3,
          alert: true,
          history: [
            FamilyMark(sessionId: 's0', type: 'training', startsAt: now.subtract(const Duration(days: 1)), status: PresenceStatus.sick, justified: true),
          ],
        ),
      ],
    );
    await _pump(tester, const GroupDetailPage(groupId: 'g1'), overrides: [
      groupDetailProvider.overrideWith((ref, id) async => detail),
      familyViewProvider.overrideWith((ref, id) async => family),
    ]);
    expect(find.text('Ajouter par ID membre'), findsNothing);
    expect(find.byTooltip('Retirer du groupe'), findsNothing);
    expect(find.text('Prochaines séances'), findsOneWidget);
    expect(find.text('Match · Demain'), findsOneWidget);
    expect(find.text('Mes présences'), findsOneWidget);
    expect(find.text('Entraînement · Hier'), findsOneWidget);
    expect(find.text('Malade · justifié'), findsOneWidget);
    expect(find.textContaining('3 absences non justifiées'), findsOneWidget);
  });

  testWidgets('détail : un parent voit les présences de son enfant', (tester) async {
    final detail = GroupDetail(summary: _group(manage: false, role: 'parent'), players: const [], pendingInvitations: const []);
    const family = FamilyView(upcoming: [], players: [
      PlayerAttendance(
        playerId: 'EMM-FB-0002',
        firstName: 'Sami',
        lastName: 'Test',
        isMe: false,
        counts: {'P': 0, 'R': 0, 'M': 0, 'A': 0},
        unjustifiedAbsences: 0,
        alert: false,
        history: [],
      ),
    ]);
    await _pump(tester, const GroupDetailPage(groupId: 'g1'), overrides: [
      groupDetailProvider.overrideWith((ref, id) async => detail),
      familyViewProvider.overrideWith((ref, id) async => family),
    ]);
    expect(find.text('Aucune séance prévue pour le moment.'), findsOneWidget);
    expect(find.text('Présences de Sami'), findsOneWidget);
    expect(find.text("Aucune présence notée pour l'instant."), findsOneWidget);
  });

  testWidgets('ajout par ID : l\'aperçu montre le nom et ce qui va se passer avant de confirmer', (tester) async {
    final fake = _FakeGroupsApi();
    await _pump(
      tester,
      const AddMemberPage(groupId: 'g1', groupTitle: 'Minimes U13 · 2026-27'),
      overrides: [groupsApiProvider.overrideWithValue(fake)],
    );
    await tester.enterText(find.byType(TextFormField), 'M-482137');
    await tester.tap(find.text('Vérifier'));
    await tester.pumpAndSettle();
    expect(find.text('Ahmed Ben Ali'), findsOneWidget);
    expect(find.text("Confirmer l'ajout"), findsOneWidget);

    // Un ID refusé n'affiche pas de bouton de confirmation
    fake.plan = const AdditionPlan(outcome: 'refused_older', allowed: false, message: 'Catégorie plus âgée.', name: 'Grand Frere');
    await tester.tap(find.text('Vérifier'));
    await tester.pumpAndSettle();
    expect(find.text('Catégorie plus âgée.'), findsOneWidget);
    expect(find.text("Confirmer l'ajout"), findsNothing);
  });

  testWidgets('le supporter voit la proposition du coach et ses groupes', (tester) async {
    await _pump(
      tester,
      const SingleChildScrollView(child: MyGroupsSection()),
      overrides: [
        myInvitationsProvider.overrideWith(
          (ref) async => const [GroupInvitation(id: 'i1', group: 'Minimes U13 · 2026-27', category: 'U13', section: 'FB', invitedBy: 'Karim Trabelsi')],
        ),
        groupsProvider.overrideWith((ref) async => [_group(manage: false, role: 'parent', players: 12)]),
      ],
    );
    expect(find.textContaining('Karim Trabelsi veut t\'ajouter comme joueur U13'), findsOneWidget);
    expect(find.text('Accepter'), findsOneWidget);
    expect(find.text('12 joueur(s) · en tant que parent'), findsOneWidget);
  });
}
