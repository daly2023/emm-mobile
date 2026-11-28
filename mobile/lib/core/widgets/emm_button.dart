import 'package:flutter/material.dart';

import '../../app/theme.dart';

enum EmmButtonStyle { primary, gold, ghost }

/// Bouton de la maquette : dégradé bleu (primary), or (gold) ou contour (ghost).
class EmmButton extends StatelessWidget {
  const EmmButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.style = EmmButtonStyle.primary,
    this.loading = false,
    this.icon,
  });

  final String label;
  final VoidCallback? onPressed;
  final EmmButtonStyle style;
  final bool loading;
  final Widget? icon;

  @override
  Widget build(BuildContext context) {
    final enabled = onPressed != null && !loading;
    final gradient = switch (style) {
      EmmButtonStyle.primary => EmmColors.brandGradient,
      EmmButtonStyle.gold => EmmColors.goldGradient,
      EmmButtonStyle.ghost => null,
    };
    final textColor = style == EmmButtonStyle.gold ? EmmColors.navy900 : Colors.white;

    return Opacity(
      opacity: enabled ? 1 : .55,
      child: Container(
        height: 52,
        decoration: BoxDecoration(
          gradient: gradient,
          borderRadius: BorderRadius.circular(14),
          border: style == EmmButtonStyle.ghost
              ? Border.all(color: Colors.white.withValues(alpha: .14), width: 1.5)
              : null,
        ),
        child: Material(
          color: Colors.transparent,
          child: InkWell(
            borderRadius: BorderRadius.circular(14),
            onTap: enabled ? onPressed : null,
            child: Center(
              child: loading
                  ? SizedBox(
                      width: 22,
                      height: 22,
                      child: CircularProgressIndicator(strokeWidth: 2.5, color: textColor),
                    )
                  : Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 12),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          if (icon != null) ...[icon!, const SizedBox(width: 10)],
                          // Un texte long se réduit au lieu de déborder sur les petits écrans
                          Flexible(
                            child: Text(
                              label,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(color: textColor, fontWeight: FontWeight.w800, fontSize: 14.5),
                            ),
                          ),
                        ],
                      ),
                    ),
            ),
          ),
        ),
      ),
    );
  }
}
