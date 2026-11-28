import 'package:emm/app/theme.dart';
import 'package:emm/features/auth/application/session_controller.dart';
import 'package:emm/features/validations/data/validations_api.dart';
import 'package:emm/features/validations/domain/validation_models.dart';
import 'package:emm/features/validations/presentation/validations_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import '../auth/screens_test.dart' show MemoryTokenStorage;

Future<void> _pump(WidgetTester tester, List<PlayerExit> exits, List<PendingPlayerRequest> requests) async {
  tester.view.physicalSize = const Size(600, 1600);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        tokenStorageProvider.overrideWithValue(MemoryTokenStorage()),
        playerExitsProvider.overrideWith((ref) async => exits),
        pendingRequestsProvider.overrideWith((ref) async => requests),
      ],
      child: MaterialApp(theme: buildEmmTheme(googleFonts: false), home: const ValidationsPage()),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('affiche les départs et les demandes avec leurs actions', (tester) async {
    await _pump(
      tester,
      const [PlayerExit(id: 'e1', playerId: 'EMM-FB-0002', name: 'Youssef Jlassi', category: 'U13', removedBy: 'Karim Trabelsi')],
      const [
        PendingPlayerRequest(
          id: 'r1',
          name: 'Amine Gharbi',
          code: 'M-731905',
          forSelf: false,
          section: 'FB',
          requestedBy: 'Mohamed Gharbi',
          age: 9,
        ),
      ],
    );
    expect(find.text('Départs à confirmer (1)'), findsOneWidget);
    expect(find.text('Youssef Jlassi'), findsOneWidget);
    expect(find.text('Retiré du groupe par Karim Trabelsi'), findsOneWidget);
    expect(find.text('Confirmer le départ'), findsOneWidget);
    expect(find.text('Le garder'), findsOneWidget);

    expect(find.text('Demandes de joueur en attente (1)'), findsOneWidget);
    expect(find.text('Enfant · demande faite par Mohamed Gharbi'), findsOneWidget);
    expect(find.text('Football · 9 ans cette saison · ID M-731905'), findsOneWidget);
  });

  testWidgets('rien à traiter : messages rassurants', (tester) async {
    await _pump(tester, const [], const []);
    expect(find.text('Aucun départ à confirmer.'), findsOneWidget);
    expect(find.text('Aucune demande en attente.'), findsOneWidget);
  });
}
