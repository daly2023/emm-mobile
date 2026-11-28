import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../../auth/application/session_controller.dart';
import 'verify_email_page.dart';

enum ContactKind { email, phone }

/// Ajouter ou modifier son e-mail ou son téléphone (récupération du compte).
class EditContactPage extends ConsumerStatefulWidget {
  const EditContactPage({super.key, required this.kind, this.initialValue});

  final ContactKind kind;
  final String? initialValue;

  @override
  ConsumerState<EditContactPage> createState() => _EditContactPageState();
}

class _EditContactPageState extends ConsumerState<EditContactPage> {
  late final _value = TextEditingController(text: widget.initialValue ?? '');
  bool _loading = false;
  String? _fieldError;
  String? _error;

  bool get _isEmail => widget.kind == ContactKind.email;
  bool get _hadValue => (widget.initialValue ?? '').isNotEmpty;

  @override
  void dispose() {
    _value.dispose();
    super.dispose();
  }

  Future<void> _save({bool remove = false}) async {
    setState(() {
      _loading = true;
      _fieldError = null;
      _error = null;
    });
    final value = remove ? '' : _value.text;
    try {
      final api = ref.read(authApiProvider);
      final user = _isEmail ? await api.updateContact(email: value) : await api.updateContact(phone: value);
      ref.read(sessionProvider.notifier).updateUser(user);
      if (!mounted) return;

      if (_isEmail && user.email != null && !user.isEmailVerified) {
        // On enchaîne directement sur la vérification (écran 30)
        await Navigator.of(context).pushReplacement(MaterialPageRoute<void>(builder: (_) => const VerifyEmailPage()));
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(remove ? 'Supprimé de ton compte.' : 'Enregistré.')),
      );
      Navigator.of(context).pop();
    } on ApiException catch (error) {
      setState(() {
        _fieldError = error.fields[_isEmail ? 'email' : 'phone'];
        _error = _fieldError == null ? error.message : null;
      });
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final title = _isEmail ? 'Mon e-mail' : 'Mon téléphone';
    return Scaffold(
      appBar: AppBar(title: Text(title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: EmmScreenBody(
        children: [
          const SizedBox(height: 8),
          Center(child: EmmBigIcon(icon: _isEmail ? Icons.mail_outline : Icons.phone_iphone)),
          const SizedBox(height: 18),
          EmmField(
            label: _isEmail ? 'E-mail' : 'Téléphone',
            controller: _value,
            hint: _isEmail ? 'ahmed.b@exemple.tn' : '22 123 456',
            keyboardType: _isEmail ? TextInputType.emailAddress : TextInputType.phone,
            serverError: _fieldError,
          ),
          EmmNote(
            icon: Icons.info_outline,
            child: Text(
              _isEmail
                  ? 'Un code de vérification te sera envoyé. Un e-mail vérifié te permet de récupérer ton compte '
                      'et de te connecter avec.'
                  : "Ton numéro servira à récupérer ton compte. La vérification par SMS arrivera quand le club l'aura activée.",
            ),
          ),
          const SizedBox(height: 16),
          if (_error != null) ...[EmmErrorBanner(_error!), const SizedBox(height: 12)],
          EmmButton(label: 'Enregistrer', loading: _loading, onPressed: () => _save()),
          if (_hadValue) ...[
            const SizedBox(height: 10),
            TextButton(
              onPressed: _loading ? null : () => _save(remove: true),
              child: Text(
                _isEmail ? 'Retirer cet e-mail' : 'Retirer ce numéro',
                style: const TextStyle(color: EmmColors.danger, fontWeight: FontWeight.w700),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
