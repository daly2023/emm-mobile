import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../application/session_controller.dart';

/// Écran 31 · Nouveau mot de passe : le code reçu + le nouveau mot de passe choisi par la personne.
class ResetPasswordPage extends ConsumerStatefulWidget {
  const ResetPasswordPage({super.key, required this.identifier, required this.serverMessage});

  final String identifier;

  /// Message du serveur après la demande de code.
  final String serverMessage;

  @override
  ConsumerState<ResetPasswordPage> createState() => _ResetPasswordPageState();
}

class _ResetPasswordPageState extends ConsumerState<ResetPasswordPage> {
  final _formKey = GlobalKey<FormState>();
  final _code = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  bool _showPassword = false;
  bool _loading = false;
  bool _resending = false;
  Map<String, String> _fieldErrors = const {};
  String? _error;

  @override
  void dispose() {
    _code.dispose();
    _password.dispose();
    _confirm.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    setState(() {
      _fieldErrors = const {};
      _error = null;
    });
    if (!_formKey.currentState!.validate()) return;
    setState(() => _loading = true);
    try {
      final message = await ref.read(authApiProvider).resetPassword(
            identifier: widget.identifier,
            code: _code.text,
            newPassword: _password.text,
          );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
      // Retour à l'accueil : la personne se connecte avec son nouveau mot de passe.
      Navigator.of(context).popUntil((route) => route.isFirst);
    } on ApiException catch (error) {
      setState(() {
        _fieldErrors = error.fields;
        _error = error.fields.isEmpty ? error.message : null;
      });
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _resend() async {
    setState(() => _resending = true);
    try {
      final message = await ref.read(authApiProvider).forgotPassword(widget.identifier);
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _resending = false);
    }
  }

  String? _required(String? value) => (value == null || value.trim().isEmpty) ? 'Champ obligatoire.' : null;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(),
      body: Form(
        key: _formKey,
        child: EmmScreenBody(
          children: [
            const Center(child: EmmBigIcon(icon: Icons.key_rounded, gold: true)),
            const SizedBox(height: 14),
            const Text(
              'Choisis un nouveau mot de passe',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900),
            ),
            const SizedBox(height: 4),
            const Text(
              "Toi seul le connais, même l'administrateur ne le voit pas.",
              textAlign: TextAlign.center,
              style: TextStyle(color: EmmColors.ink200),
            ),
            const SizedBox(height: 16),
            EmmNote(icon: Icons.mail_outline, child: Text(widget.serverMessage)),
            const SizedBox(height: 16),
            EmmField(
              label: 'Code reçu (6 chiffres)',
              controller: _code,
              hint: '482917',
              keyboardType: TextInputType.number,
              monospace: true,
              validator: (v) => (v == null || !RegExp(r'^\d{6}$').hasMatch(v.trim())) ? 'Le code a 6 chiffres.' : null,
              serverError: _fieldErrors['code'],
            ),
            Align(
              alignment: Alignment.centerRight,
              child: TextButton(
                onPressed: _resending ? null : _resend,
                child: Text(
                  _resending ? 'Envoi…' : 'Renvoyer un code',
                  style: const TextStyle(color: EmmColors.cyan500, fontWeight: FontWeight.w700),
                ),
              ),
            ),
            EmmField(
              label: 'Nouveau mot de passe',
              controller: _password,
              obscure: !_showPassword,
              validator: _required,
              serverError: _fieldErrors['new_password'],
              autofillHints: const [AutofillHints.newPassword],
              suffix: IconButton(
                icon: Icon(_showPassword ? Icons.visibility_off : Icons.visibility, color: EmmColors.ink400),
                onPressed: () => setState(() => _showPassword = !_showPassword),
              ),
            ),
            EmmField(
              label: 'Confirmer le mot de passe',
              controller: _confirm,
              obscure: !_showPassword,
              validator: (v) => v != _password.text ? 'Les deux mots de passe sont différents.' : null,
            ),
            const Wrap(
              spacing: 14,
              runSpacing: 4,
              children: [
                _Rule('8 caractères minimum'),
                _Rule('Pas trop courant'),
                _Rule('Différent de ton nom'),
                _Rule('Pas que des chiffres'),
              ],
            ),
            const SizedBox(height: 14),
            const EmmNote(
              icon: Icons.devices_outlined,
              child: Text('Tous tes appareils seront déconnectés par sécurité.'),
            ),
            const SizedBox(height: 16),
            if (_error != null) ...[EmmErrorBanner(_error!), const SizedBox(height: 12)],
            EmmButton(label: 'Enregistrer', style: EmmButtonStyle.gold, loading: _loading, onPressed: _submit),
          ],
        ),
      ),
    );
  }
}

class _Rule extends StatelessWidget {
  const _Rule(this.text);

  final String text;

  @override
  Widget build(BuildContext context) =>
      Text('✓ $text', style: const TextStyle(color: EmmColors.ok, fontSize: 11.5, fontWeight: FontWeight.w700));
}
