# EMM Mobile — application Flutter (Android + iOS)

Voir [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) §9 et §13.

| | |
|---|---|
| Identifiant Android et iOS | `tn.makaremmahdia1937.emm` (définitif après publication sur les stores) |
| Nom du paquet Dart | `emm` |
| Plateformes | Android, iOS, et Web pour les tests sur le PC |
| Créé avec | Flutter 3.41.9 · Dart 3.11.5 |

## État : authentification

Écrans de la maquette (`avant-projet/maquette/index.html`) déjà branchés sur l'API :

| Écran | Fichier |
|---|---|
| 01 · Splash | `lib/features/splash/presentation/splash_page.dart` |
| 03 · Inscription | `lib/features/auth/presentation/register_page.dart` |
| 03 bis · Compte créé | `lib/features/auth/presentation/account_created_page.dart` |
| 32 · Connexion | `lib/features/auth/presentation/login_page.dart` |
| 33 · Mon compte | `lib/features/account/presentation/account_page.dart` |

Pas encore branchés : Google / Apple (boutons « bientôt »), vérification d'e-mail, mot de passe oublié,
ajout d'un enfant, empreinte / Face ID, darija.

## Organisation

```
lib/
├── main.dart
├── app/            app.dart (aiguillage selon la connexion) · theme.dart · config.dart
├── core/
│   ├── api/        client HTTP (renouvelle les tokens tout seul) · erreurs de l'API
│   ├── auth/       stockage sécurisé des tokens
│   └── widgets/    composants de la maquette (champs, boutons, encadrés, blason)
└── features/
    ├── auth/       application/ (session) · data/ (appels API) · domain/ (modèles) · presentation/ (écrans)
    ├── account/    presentation/
    └── splash/     presentation/
```

## Tester dans Chrome (sur le PC)

1. Lancer le back-end (voir le README à la racine) : `python manage.py runserver`
2. Dans un autre terminal :

```powershell
cd mobile
flutter run -d chrome
```

L'app appelle l'API sur `http://127.0.0.1:8000`. Pour une autre adresse :
`flutter run -d chrome --dart-define=API_URL=http://192.168.1.10:8000`

## Tests

```powershell
cd mobile
flutter analyze
flutter test
```
