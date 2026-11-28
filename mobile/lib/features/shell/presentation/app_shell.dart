import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/widgets/coming_soon.dart';
import '../../account/presentation/account_page.dart';
import '../../auth/application/session_controller.dart';
import '../../home/presentation/home_page.dart';
import '../application/space_controller.dart';
import '../domain/app_space.dart';
import 'emm_tab_bar.dart';
import 'quick_menu.dart';

/// Un onglet : son bouton dans la barre et son écran.
class _TabEntry {
  const _TabEntry(this.tab, this.page);

  final EmmTab tab;
  final Widget page;
}

/// Les onglets de chaque espace (§9.2). Le Profil est toujours le dernier :
/// tout le monde garde l'accès à son compte, quel que soit son rôle.
List<_TabEntry> _tabsFor(AppSpace space) => switch (space) {
      AppSpace.supporter => const [
          _TabEntry(EmmTab(label: 'Accueil', icon: Icons.home_rounded), HomePage()),
          _TabEntry(
            EmmTab(label: 'EMM TV', icon: Icons.live_tv_rounded),
            ComingSoonPage(
              title: 'EMM TV',
              icon: Icons.live_tv_rounded,
              description: 'Les directs, replays et émissions du club, dans l\'app.',
              items: ['Directs des matchs (YouTube intégré)', 'Replays et meilleurs moments', 'Vote homme du match'],
              screenRef: 'écran 05',
            ),
          ),
          _TabEntry(
            EmmTab(label: 'Store', icon: Icons.shopping_bag_outlined),
            ComingSoonPage(
              title: 'EMM Store',
              icon: Icons.shopping_bag_outlined,
              description: 'La boutique officielle : maillots, survêtements, collection.',
              items: ['Commande en ligne', 'Retrait au club', 'Points Makarem Fans'],
              screenRef: 'écran 06',
            ),
          ),
          _TabEntry(EmmTab(label: 'Profil', icon: Icons.person_rounded), AccountPage()),
        ],
      AppSpace.staff => const [
          _TabEntry(
            EmmTab(label: 'Accueil', icon: Icons.home_rounded),
            ComingSoonPage(
              title: 'Accueil staff',
              icon: Icons.sports_rounded,
              description: 'Ta semaine : séances, convocations, messages importants.',
              items: ['Planning de la semaine', 'Messages non lus', 'Alertes d\'absences'],
              screenRef: 'écrans 21 à 24',
            ),
          ),
          _TabEntry(
            EmmTab(label: 'Groupes', icon: Icons.groups_rounded),
            ComingSoonPage(
              title: 'Mes groupes',
              icon: Icons.groups_rounded,
              description: 'Les groupes de ta catégorie. Ajoute un joueur avec son ID membre : il devient joueur.',
              items: ['Ajout par ID membre (M-…)', 'Ajouter toute la catégorie', 'Message important avec accusés de lecture'],
              screenRef: 'écran 21',
            ),
          ),
          _TabEntry(
            EmmTab(label: 'Présences', icon: Icons.fact_check_outlined),
            ComingSoonPage(
              title: 'Présences',
              icon: Icons.fact_check_outlined,
              description: 'L\'appel de chaque séance : présent, retard, malade, absent.',
              items: ['Feuille d\'appel P / R / M / A', 'Parents prévenus en cas d\'absence', 'Alerte après 3 absences'],
              screenRef: 'écran 23',
            ),
          ),
          _TabEntry(EmmTab(label: 'Profil', icon: Icons.person_rounded), AccountPage()),
        ],
      AppSpace.admin => const [
          _TabEntry(
            EmmTab(label: 'Tableau', icon: Icons.dashboard_outlined),
            ComingSoonPage(
              title: 'Tableau de bord',
              icon: Icons.dashboard_outlined,
              description: 'La vue d\'ensemble du club : comptes, demandes, saison en cours.',
              screenRef: 'écran 25',
            ),
          ),
          _TabEntry(
            EmmTab(label: 'Comptes', icon: Icons.manage_accounts_outlined),
            ComingSoonPage(
              title: 'Comptes & rôles',
              icon: Icons.manage_accounts_outlined,
              description: 'Retrouve un compte par son ID membre et attribue-lui un rôle.',
              items: ['Attribuer un rôle (coach, staff…)', 'Code de récupération au club', 'Suspendre un compte'],
              screenRef: 'écran 34',
            ),
          ),
          _TabEntry(
            EmmTab(label: 'Validations', icon: Icons.how_to_reg_outlined),
            ComingSoonPage(
              title: 'Validations',
              icon: Icons.how_to_reg_outlined,
              description: 'Les demandes de joueur restantes et les départs à confirmer.',
              items: ['Demandes de joueur en attente', 'Départs à confirmer', 'Stories à valider'],
            ),
          ),
          _TabEntry(EmmTab(label: 'Profil', icon: Icons.person_rounded), AccountPage()),
        ],
    };

/// Structure de l'app après connexion : les onglets de l'espace courant + le blason central.
class AppShell extends ConsumerStatefulWidget {
  const AppShell({super.key});

  @override
  ConsumerState<AppShell> createState() => _AppShellState();
}

class _AppShellState extends ConsumerState<AppShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final space = ref.watch(currentSpaceProvider);
    // Changer d'espace ramène au premier onglet
    ref.listen<AppSpace>(currentSpaceProvider, (previous, next) {
      if (previous != next) setState(() => _index = 0);
    });

    final tabs = _tabsFor(space);
    final index = _index.clamp(0, tabs.length - 1);
    final memberCode = ref.watch(sessionProvider.select((s) => s.user?.memberCode)) ?? '';

    return Scaffold(
      body: IndexedStack(index: index, children: [for (final t in tabs) t.page]),
      bottomNavigationBar: EmmTabBar(
        tabs: [for (final t in tabs) t.tab],
        currentIndex: index,
        onTap: (i) => setState(() => _index = i),
        onCrestTap: () => showQuickMenu(context, space: space, memberCode: memberCode),
      ),
    );
  }
}
