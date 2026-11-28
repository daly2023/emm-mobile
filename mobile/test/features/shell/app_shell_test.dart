import 'package:emm/app/theme.dart';
import 'package:emm/features/account/presentation/account_page.dart';
import 'package:emm/features/attendance/data/attendance_api.dart';
import 'package:emm/features/auth/application/session_controller.dart';
import 'package:emm/features/auth/domain/capabilities.dart';
import 'package:emm/features/auth/domain/user_profile.dart';
import 'package:emm/features/chat/application/realtime_providers.dart';
import 'package:emm/features/chat/data/chat_api.dart';
import 'package:emm/features/groups/data/groups_api.dart';
import 'package:emm/features/shell/domain/app_space.dart';
import 'package:emm/features/shell/presentation/app_shell.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../helpers/fake_realtime.dart';

const _user = UserProfile(
  id: '1',
  username: 'ahmed.bensalem',
  memberCode: 'M-482137',
  firstName: 'Ahmed',
  lastName: 'Ben Salem',
  gender: 'M',
);

/// Session déjà connectée, sans serveur.
class _SignedInSession extends SessionController {
  _SignedInSession(this.caps);

  final Capabilities caps;

  @override
  SessionState build() => SessionState(status: SessionStatus.signedIn, user: _user, capabilities: caps);
}

Future<void> _pumpShell(WidgetTester tester, Capabilities caps) async {
  tester.view.physicalSize = const Size(500, 1000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        sessionProvider.overrideWith(() => _SignedInSession(caps)),
        devicesProvider.overrideWith((ref) async => []),
        groupsProvider.overrideWith((ref) async => []),
        myInvitationsProvider.overrideWith((ref) async => []),
        conversationsProvider.overrideWith((ref) async => []),
        realtimeProvider.overrideWithValue(FakeRealtimeClient()),
        upcomingSessionsProvider.overrideWith((ref) async => []),
        pastSessionsProvider.overrideWith((ref) async => []),
      ],
      child: MaterialApp(theme: buildEmmTheme(googleFonts: false), home: const AppShell()),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  group('capacités', () {
    test('lecture de la réponse du serveur', () {
      final caps = Capabilities.fromJson({
        'roles': [
          {'role': 'coach', 'name': 'Coach', 'section': 'FB', 'category': 'U13', 'season': '2026-27'},
        ],
        'is_player': true,
        'player': {'player_id': 'EMM-FB-0001', 'section': 'FB', 'season': '2026-27', 'category': 'U13', 'status': 'registered'},
        'children': ['EMM-FB-0003'],
        'permissions': {
          'attendance.mark': [
            {'section': 'FB', 'category': 'U13'},
          ],
        },
        'features': ['news', 'chat'],
      });
      expect(caps.roles, ['coach']);
      expect(caps.isPlayer, isTrue);
      expect(caps.playerCategory, 'U13');
      expect(caps.isParent, isTrue);
      expect(caps.can('attendance.mark'), isTrue);
      expect(caps.isStaff, isTrue);
      expect(caps.isAdmin, isFalse);
      expect(caps.hasFeature('chat'), isTrue);
    });

    test('espaces : un supporter n\'a que le sien, un coach-admin les a tous', () {
      expect(AppSpace.availableFor(Capabilities.empty), [AppSpace.supporter]);
      final both = Capabilities(roles: const ['admin'], permissions: const {'attendance.mark'});
      expect(AppSpace.availableFor(both), [AppSpace.admin, AppSpace.staff, AppSpace.supporter]);
    });
  });

  testWidgets('un supporter voit Accueil, EMM TV, Store, Profil', (tester) async {
    await _pumpShell(tester, Capabilities.empty);
    for (final label in ['Accueil', 'EMM TV', 'Store', 'Profil']) {
      expect(find.text(label), findsWidgets);
    }
    expect(find.text('Salut Ahmed 👋'), findsOneWidget);
    expect(find.text('Groupes'), findsNothing);
  });

  testWidgets('un coach arrive sur l\'espace staff', (tester) async {
    await _pumpShell(tester, const Capabilities(roles: ['coach'], permissions: {'attendance.mark', 'chat.manage_group'}));
    expect(find.text('Messages'), findsWidgets);
    expect(find.text('Groupes'), findsWidgets);
    expect(find.text('Présences'), findsWidgets);
  });

  testWidgets('le blason central ouvre le menu rapide avec Mon ID', (tester) async {
    await _pumpShell(tester, Capabilities.empty);
    await tester.tap(find.byType(Image).last);
    await tester.pumpAndSettle();
    expect(find.text('Mon ID'), findsWidgets);
    expect(find.text('Soutenir EMM'), findsOneWidget);
  });
}
