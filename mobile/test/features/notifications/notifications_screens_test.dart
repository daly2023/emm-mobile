import 'package:emm/app/theme.dart';
import 'package:emm/features/auth/application/session_controller.dart';
import 'package:emm/features/notifications/data/notifications_api.dart';
import 'package:emm/features/notifications/domain/notification_models.dart';
import 'package:emm/features/notifications/presentation/notifications_widgets.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import '../auth/screens_test.dart' show MemoryTokenStorage;

class _FakeNotificationsApi implements NotificationsApi {
  int markReadCalls = 0;

  @override
  Future<void> markRead({List<String>? ids}) async => markReadCalls++;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

final _now = DateTime.now();

NotificationList _list({int unread = 1}) => NotificationList(unread: unread, items: [
      AppNotification(
        id: 'n1',
        kind: 'attendance',
        title: 'Absence · Sami',
        body: "Sami a été noté absent à l'entraînement du samedi 30 nov. à 18:00.",
        sentAt: _now.subtract(const Duration(minutes: 5)),
        isRead: unread == 0,
        data: const {'group_id': 'g1'},
      ),
      for (var i = 0; i < 4; i++)
        AppNotification(id: 'old$i', kind: 'attendance', title: 'Ancienne $i', body: '…', sentAt: _now.subtract(Duration(days: 3 + i)), isRead: true),
    ]);

Future<void> _pump(WidgetTester tester, Widget page, {required List<Override> overrides}) async {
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
  test('âge des notifications', () {
    final now = DateTime(2026, 11, 30, 12);
    expect(notificationAge(now.subtract(const Duration(seconds: 20)), now: now), "à l'instant");
    expect(notificationAge(now.subtract(const Duration(minutes: 5)), now: now), 'il y a 5 min');
    expect(notificationAge(DateTime(2026, 11, 30, 9), now: now), 'il y a 3 h');
    expect(notificationAge(DateTime(2026, 11, 29, 20), now: now), 'hier');
    expect(notificationAge(DateTime(2026, 11, 25, 20), now: now), '25/11');
  });

  testWidgets("l'Accueil montre la cloche avec le nombre de non lues et les 3 dernières", (tester) async {
    await _pump(
      tester,
      const Column(children: [NotificationBell(), NotificationsSection()]),
      overrides: [notificationsProvider.overrideWith((ref) async => _list())],
    );
    expect(find.text('1'), findsOneWidget); // pastille
    expect(find.text('Notifications'), findsOneWidget);
    expect(find.text('Tout voir'), findsOneWidget);
    expect(find.text('Absence · Sami'), findsOneWidget);
    expect(find.text('il y a 5 min'), findsOneWidget);
    expect(find.byType(NotificationTile), findsNWidgets(3));
  });

  testWidgets('rien sur l\'Accueil quand il n\'y a aucune notification', (tester) async {
    await _pump(
      tester,
      const NotificationsSection(),
      overrides: [notificationsProvider.overrideWith((ref) async => const NotificationList(unread: 0, items: []))],
    );
    expect(find.text('Notifications'), findsNothing);
  });

  testWidgets('« Tout voir » liste tout et marque comme lu', (tester) async {
    final fake = _FakeNotificationsApi();
    await _pump(
      tester,
      const NotificationsPage(),
      overrides: [
        notificationsProvider.overrideWith((ref) async => _list(unread: fake.markReadCalls == 0 ? 1 : 0)),
        notificationsApiProvider.overrideWithValue(fake),
      ],
    );
    expect(find.byType(NotificationTile), findsNWidgets(5));
    expect(fake.markReadCalls, 1);
  });
}
