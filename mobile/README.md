# EMM Mobile — application Flutter (Android + iOS)

Projet Flutter créé avec `flutter create`, **non modifié** pour l'instant (application compteur d'exemple). Voir [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) §9 et §13.

| | |
|---|---|
| Identifiant Android et iOS | `tn.makaremmahdia1937.emm` (définitif après publication sur les stores) |
| Nom du paquet Dart | `emm` |
| Plateformes | Android, iOS |
| Créé avec | Flutter 3.41.9 · Dart 3.11.5 |

## Lancer l'app sur Android

```powershell
cd mobile
flutter run
```

## Ce qu'il contiendra

- Thème EMM (bleu marine `#081631`, or `#D4A045`) repris de la maquette (`avant-projet/maquette/`, non versionnée).
- Langues : français + darija (de droite à gauche).
- Client API généré automatiquement depuis le schéma OpenAPI du back-end.
- Tests sur Android depuis le PC, et sur iPhone via Codemagic + TestFlight.
