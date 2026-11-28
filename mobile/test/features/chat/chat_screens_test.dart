import 'package:emm/app/theme.dart';
import 'package:emm/features/auth/application/session_controller.dart';
import 'package:emm/features/chat/data/chat_api.dart';
import 'package:emm/features/chat/domain/chat_models.dart';
import 'package:emm/features/chat/presentation/chat_page.dart';
import 'package:emm/features/chat/presentation/conversations_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:emm/features/chat/application/realtime_providers.dart';

import '../../helpers/fake_realtime.dart';
import '../auth/screens_test.dart' show MemoryTokenStorage;

/// Faux serveur de messagerie, en mémoire.
class _FakeChatApi implements ChatApi {
  final sent = <String>[];
  final List<ChatMessage> stored = [
    ChatMessage(id: '1', body: 'Bonjour Karim', isMine: false, senderName: 'Leila Haddad', createdAtRaw: '2026-11-28T10:00:00Z'),
  ];

  @override
  Future<List<ChatMessage>> messages(String id, {String? after}) async => List.of(stored);

  @override
  Future<ConversationSummary> conversation(String id) async =>
      const ConversationSummary(id: 'c1', kind: 'staff', title: 'Administration · Karim Trabelsi', subtitle: '', unread: 0, canPost: true);

  @override
  Future<ChatMessage> send(String id, String body) async {
    sent.add(body);
    final message = ChatMessage(id: '${stored.length + 1}', body: body, isMine: true, senderName: 'Karim', createdAtRaw: '2026-11-28T10:05:00Z');
    stored.add(message);
    return message;
  }

  @override
  Future<void> markRead(String id) async {}

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Future<void> _pump(WidgetTester tester, Widget page, List<Override> overrides) async {
  tester.view.physicalSize = const Size(600, 1200);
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
  testWidgets('la liste montre le canal admin et les non lus', (tester) async {
    await _pump(tester, const ConversationsPage(), [
      conversationsProvider.overrideWith(
        (ref) async => [
          ConversationSummary(
            id: 'c1',
            kind: 'staff',
            title: 'Administration · Karim Trabelsi',
            subtitle: "L'équipe admin du club",
            unread: 2,
            canPost: true,
            lastMessage: 'Réunion lundi',
            lastSender: 'Leila Haddad',
            lastAt: DateTime.now(),
          ),
          const ConversationSummary(id: 'g1', kind: 'group', title: 'Minimes U13 · 2026-27', subtitle: 'Minimes U13 · 2026-27', unread: 0, canPost: true),
        ],
      ),
    ]);
    expect(find.text('Administration · Karim Trabelsi'), findsOneWidget);
    expect(find.text('Leila Haddad : Réunion lundi'), findsOneWidget);
    expect(find.text('2'), findsOneWidget);
    expect(find.text('Minimes U13 · 2026-27'), findsWidgets);
  });

  testWidgets('un message poussé par le serveur apparaît tout de suite', (tester) async {
    final realtime = FakeRealtimeClient();
    await _pump(
      tester,
      const ChatPage(conversationId: 'c1', title: 'Administration · Karim Trabelsi', pollEvery: null),
      [chatApiProvider.overrideWithValue(_FakeChatApi()), realtimeProvider.overrideWithValue(realtime)],
    );
    realtime.push({
      'type': 'message.new',
      'conversation_id': 'c1',
      'message': {
        'id': '99',
        'kind': 'text',
        'body': 'Réunion lundi 18h',
        'is_important': false,
        'created_at': '2026-11-28T10:10:00Z',
        'sender': {'id': 'admin-1', 'name': 'Leila Haddad'},
      },
    });
    // Un message d'une AUTRE conversation n'apparaît pas ici
    realtime.push({
      'type': 'message.new',
      'conversation_id': 'autre',
      'message': {'id': '100', 'kind': 'text', 'body': 'Ailleurs', 'created_at': '2026-11-28T10:11:00Z', 'sender': null},
    });
    await tester.pumpAndSettle();
    expect(find.text('Réunion lundi 18h'), findsOneWidget);
    expect(find.text('Ailleurs'), findsNothing);
  });

  testWidgets('la discussion affiche les messages et envoie un nouveau message', (tester) async {
    final fake = _FakeChatApi();
    await _pump(
      tester,
      const ChatPage(conversationId: 'c1', title: 'Administration · Karim Trabelsi', pollEvery: null),
      [chatApiProvider.overrideWithValue(fake), realtimeProvider.overrideWithValue(FakeRealtimeClient())],
    );
    expect(find.text('Bonjour Karim'), findsOneWidget);
    expect(find.text('Leila Haddad'), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'Bien reçu');
    await tester.tap(find.byTooltip('Envoyer'));
    await tester.pumpAndSettle();
    expect(fake.sent, ['Bien reçu']);
    expect(find.text('Bien reçu'), findsOneWidget);
  });
}
