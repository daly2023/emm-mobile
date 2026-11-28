import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Couleurs de la charte EMM, reprises de la maquette (avant-projet/maquette).
class EmmColors {
  static const navy950 = Color(0xFF050D20);
  static const navy900 = Color(0xFF081631);
  static const navy800 = Color(0xFF0E2147);
  static const navy700 = Color(0xFF1B2D6B);
  static const blue600 = Color(0xFF1F5FBF);
  static const cyan500 = Color(0xFF18A3E0);
  static const gold500 = Color(0xFFD4A045);
  static const gold300 = Color(0xFFF2D27A);
  static const ink200 = Color(0xFFC9D4EA);
  static const ink400 = Color(0xFF8597BD);
  static const ok = Color(0xFF2EBD7A);
  static const danger = Color(0xFFFF8A80);

  static const brandGradient = LinearGradient(
    colors: [cyan500, blue600, navy700],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const goldGradient = LinearGradient(
    colors: [Color(0xFF8C5E1C), Color(0xFFD9A441), Color(0xFFFFF0C2), Color(0xFFE5B657), Color(0xFF9B6B22)],
    stops: [0, .22, .48, .68, 1],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );
}

/// Thème sombre de l'app. [googleFonts] est désactivé dans les tests (pas d'internet).
ThemeData buildEmmTheme({bool googleFonts = true}) {
  final base = ThemeData(
    brightness: Brightness.dark,
    useMaterial3: true,
    scaffoldBackgroundColor: EmmColors.navy900,
    colorScheme: const ColorScheme.dark(
      primary: EmmColors.cyan500,
      secondary: EmmColors.gold500,
      surface: EmmColors.navy800,
      error: EmmColors.danger,
    ),
  );

  final textTheme = googleFonts ? GoogleFonts.montserratTextTheme(base.textTheme) : base.textTheme;

  return base.copyWith(
    textTheme: textTheme.apply(bodyColor: Colors.white, displayColor: Colors.white),
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.transparent,
      elevation: 0,
      centerTitle: true,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: EmmColors.navy800,
      hintStyle: const TextStyle(color: EmmColors.ink400),
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: BorderSide(color: Colors.white.withValues(alpha: .08)),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: BorderSide(color: Colors.white.withValues(alpha: .08)),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: EmmColors.cyan500, width: 1.5),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: EmmColors.danger),
      ),
      focusedErrorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: EmmColors.danger, width: 1.5),
      ),
    ),
    switchTheme: SwitchThemeData(
      thumbColor: const WidgetStatePropertyAll(Colors.white),
      trackColor: WidgetStateProperty.resolveWith(
        (states) => states.contains(WidgetState.selected) ? EmmColors.ok : Colors.white.withValues(alpha: .12),
      ),
      trackOutlineColor: const WidgetStatePropertyAll(Colors.transparent),
    ),
    snackBarTheme: const SnackBarThemeData(
      backgroundColor: EmmColors.navy700,
      contentTextStyle: TextStyle(color: Colors.white),
      behavior: SnackBarBehavior.floating,
    ),
  );
}
