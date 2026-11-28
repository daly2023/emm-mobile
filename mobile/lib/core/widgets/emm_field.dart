import 'package:flutter/material.dart';

import '../../app/theme.dart';

/// Champ de formulaire de la maquette : petit libellé au-dessus, case arrondie.
/// [serverError] affiche l'erreur renvoyée par l'API sous le champ.
class EmmField extends StatelessWidget {
  const EmmField({
    super.key,
    required this.label,
    this.controller,
    this.hint,
    this.serverError,
    this.helper,
    this.obscure = false,
    this.keyboardType,
    this.textInputAction,
    this.validator,
    this.suffix,
    this.readOnly = false,
    this.onTap,
    this.autofillHints,
    this.monospace = false,
  });

  final String label;
  final TextEditingController? controller;
  final String? hint;
  final String? serverError;
  final String? helper;
  final bool obscure;
  final TextInputType? keyboardType;
  final TextInputAction? textInputAction;
  final FormFieldValidator<String>? validator;
  final Widget? suffix;
  final bool readOnly;
  final VoidCallback? onTap;
  final Iterable<String>? autofillHints;
  final bool monospace;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          EmmLabel(label),
          const SizedBox(height: 6),
          TextFormField(
            controller: controller,
            obscureText: obscure,
            keyboardType: keyboardType,
            textInputAction: textInputAction,
            validator: validator,
            readOnly: readOnly,
            onTap: onTap,
            autofillHints: autofillHints,
            style: TextStyle(
              fontWeight: FontWeight.w600,
              fontFamily: monospace ? 'monospace' : null,
              letterSpacing: monospace ? 1 : null,
            ),
            decoration: InputDecoration(
              hintText: hint,
              errorText: serverError,
              errorMaxLines: 3,
              helperText: helper,
              helperStyle: const TextStyle(color: EmmColors.ok, fontWeight: FontWeight.w700, fontSize: 11),
              suffixIcon: suffix,
            ),
          ),
        ],
      ),
    );
  }
}

class EmmLabel extends StatelessWidget {
  const EmmLabel(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Text(
        text,
        style: const TextStyle(color: EmmColors.ink400, fontSize: 11.5, fontWeight: FontWeight.w700),
      );
}
