import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../application/session_controller.dart';
import 'forgot_password_page.dart';
import 'register_page.dart';

/// Écran 32 · Connexion : identifiant, téléphone ou e-mail vérifié + mot de passe.
class LoginPage extends ConsumerStatefulWidget {
  const LoginPage({super.key});

  @override
  ConsumerState<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends ConsumerState<LoginPage> {
  final _formKey = GlobalKey<FormState>();
  final _identifier = TextEditingController();
  final _password = TextEditingController();
  bool _loading = false;
  bool _showPassword = false;
  String? _error;

  @override
  void dispose() {
    _identifier.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await ref.read(sessionProvider.notifier).login(_identifier.text, _password.text);
      // L'aiguillage de l'app affiche « Mon compte » et ferme cet écran.
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  String? _required(String? value) => (value == null || value.trim().isEmpty) ? 'Champ obligatoire.' : null;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(),
      body: Form(
        key: _formKey,
        child: AutofillGroup(
          child: EmmScreenBody(
            children: [
              const Center(child: EmmCrest(size: 64)),
              const SizedBox(height: 14),
              const Text('Bon retour', textAlign: TextAlign.center, style: TextStyle(fontSize: 24, fontWeight: FontWeight.w900)),
              const SizedBox(height: 4),
              const Text('Connecte-toi à EMM Mobile', textAlign: TextAlign.center, style: TextStyle(color: EmmColors.ink200)),
              const SizedBox(height: 24),
              EmmField(
                label: 'Identifiant, téléphone ou e-mail',
                controller: _identifier,
                hint: 'ahmed.bensalem',
                textInputAction: TextInputAction.next,
                autofillHints: const [AutofillHints.username],
                validator: _required,
              ),
              EmmField(
                label: 'Mot de passe',
                controller: _password,
                obscure: !_showPassword,
                textInputAction: TextInputAction.done,
                autofillHints: const [AutofillHints.password],
                validator: _required,
                suffix: IconButton(
                  icon: Icon(_showPassword ? Icons.visibility_off : Icons.visibility, color: EmmColors.ink400),
                  onPressed: () => setState(() => _showPassword = !_showPassword),
                ),
              ),
              Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => ForgotPasswordPage(initialIdentifier: _identifier.text.trim()),
                    ),
                  ),
                  child: const Text('Mot de passe oublié ?', style: TextStyle(color: EmmColors.cyan500, fontWeight: FontWeight.w700)),
                ),
              ),
              if (_error != null) ...[
                EmmErrorBanner(_error!),
                const SizedBox(height: 12),
              ],
              EmmButton(label: 'Se connecter', loading: _loading, onPressed: _submit),
              const OrDivider(),
              const SocialSignInButtons(),
              const SizedBox(height: 16),
              const Wrap(
                alignment: WrapAlignment.center,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 6,
                children: [
                  Icon(Icons.lock_outline, size: 14, color: EmmColors.ok),
                  Text('Connexion chiffrée · blocage 15 min après 5 essais', style: TextStyle(fontSize: 11, color: EmmColors.ink200)),
                ],
              ),
              const SizedBox(height: 8),
              Wrap(
                alignment: WrapAlignment.center,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  const Text('Pas encore de compte ?', style: TextStyle(fontSize: 13, color: EmmColors.ink200)),
                  TextButton(
                    onPressed: () => Navigator.of(context).pushReplacement(
                      MaterialPageRoute<void>(builder: (_) => const RegisterPage()),
                    ),
                    child: const Text('Créer mon compte', style: TextStyle(color: EmmColors.cyan500, fontWeight: FontWeight.w800)),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

