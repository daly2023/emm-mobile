import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../../auth/application/session_controller.dart';

/// Changer son mot de passe en étant connecté. Les autres appareils sont déconnectés.
class ChangePasswordPage extends ConsumerStatefulWidget {
  const ChangePasswordPage({super.key});

  @override
  ConsumerState<ChangePasswordPage> createState() => _ChangePasswordPageState();
}

class _ChangePasswordPageState extends ConsumerState<ChangePasswordPage> {
  final _formKey = GlobalKey<FormState>();
  final _current = TextEditingController();
  final _new = TextEditingController();
  final _confirm = TextEditingController();
  bool _show = false;
  bool _loading = false;
  Map<String, String> _fieldErrors = const {};
  String? _error;

  @override
  void dispose() {
    _current.dispose();
    _new.dispose();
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
      final message = await ref.read(authApiProvider).changePassword(
            currentPassword: _current.text,
            newPassword: _new.text,
          );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
      Navigator.of(context).pop();
    } on ApiException catch (error) {
      setState(() {
        _fieldErrors = error.fields;
        _error = error.fields.isEmpty ? error.message : null;
      });
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  String? _required(String? v) => (v == null || v.isEmpty) ? 'Champ obligatoire.' : null;

  @override
  Widget build(BuildContext context) {
    final eye = IconButton(
      icon: Icon(_show ? Icons.visibility_off : Icons.visibility, color: EmmColors.ink400),
      onPressed: () => setState(() => _show = !_show),
    );
    return Scaffold(
      appBar: AppBar(title: const Text('Changer mon mot de passe', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: Form(
        key: _formKey,
        child: EmmScreenBody(
          children: [
            const SizedBox(height: 8),
            const Center(child: EmmBigIcon(icon: Icons.key_rounded, gold: true)),
            const SizedBox(height: 18),
            EmmField(
              label: 'Mot de passe actuel',
              controller: _current,
              obscure: !_show,
              validator: _required,
              serverError: _fieldErrors['current_password'],
              suffix: eye,
            ),
            EmmField(
              label: 'Nouveau mot de passe',
              controller: _new,
              obscure: !_show,
              validator: _required,
              serverError: _fieldErrors['new_password'],
              autofillHints: const [AutofillHints.newPassword],
            ),
            EmmField(
              label: 'Confirmer le nouveau mot de passe',
              controller: _confirm,
              obscure: !_show,
              validator: (v) => v != _new.text ? 'Les deux mots de passe sont différents.' : null,
            ),
            const EmmNote(
              icon: Icons.devices_outlined,
              child: Text('Cet appareil reste connecté. Tes autres appareils seront déconnectés par sécurité.'),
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
