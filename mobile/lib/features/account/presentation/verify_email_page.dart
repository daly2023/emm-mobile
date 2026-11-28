import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../../auth/application/session_controller.dart';

/// Écran 30 · Vérification de l'e-mail. Le code est envoyé à l'ouverture de l'écran.
class VerifyEmailPage extends ConsumerStatefulWidget {
  const VerifyEmailPage({super.key, this.sendOnOpen = true});

  /// Faux dans les tests (pas de serveur).
  final bool sendOnOpen;

  @override
  ConsumerState<VerifyEmailPage> createState() => _VerifyEmailPageState();
}

class _VerifyEmailPageState extends ConsumerState<VerifyEmailPage> {
  final _code = TextEditingController();
  bool _loading = false;
  bool _sending = false;
  String? _info;
  String? _error;

  @override
  void initState() {
    super.initState();
    if (widget.sendOnOpen) WidgetsBinding.instance.addPostFrameCallback((_) => _send());
  }

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    setState(() {
      _sending = true;
      _error = null;
    });
    try {
      final message = await ref.read(authApiProvider).sendEmailCode();
      if (mounted) setState(() => _info = message);
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  Future<void> _verify() async {
    if (!RegExp(r'^\d{6}$').hasMatch(_code.text.trim())) {
      setState(() => _error = 'Le code a 6 chiffres.');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final user = await ref.read(authApiProvider).verifyEmail(_code.text);
      ref.read(sessionProvider.notifier).updateUser(user);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('E-mail vérifié ✓')));
      Navigator.of(context).pop();
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final email = ref.watch(sessionProvider).user?.email ?? '';
    return Scaffold(
      appBar: AppBar(),
      body: EmmScreenBody(
        children: [
          const SizedBox(height: 8),
          const Center(child: EmmBigIcon(icon: Icons.mark_email_read_outlined)),
          const SizedBox(height: 14),
          const Text('Vérifie ton e-mail', textAlign: TextAlign.center, style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900)),
          const SizedBox(height: 6),
          Text(
            'Un code à 6 chiffres a été envoyé à\n$email',
            textAlign: TextAlign.center,
            style: const TextStyle(color: EmmColors.ink200, height: 1.5),
          ),
          const SizedBox(height: 20),
          EmmField(label: 'Code reçu', controller: _code, hint: '482917', keyboardType: TextInputType.number, monospace: true),
          Wrap(
            alignment: WrapAlignment.center,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              const Text('Code valable 10 min · ', style: TextStyle(fontSize: 12, color: EmmColors.ink400)),
              TextButton(
                onPressed: _sending ? null : _send,
                child: Text(
                  _sending ? 'Envoi…' : 'Renvoyer le code',
                  style: const TextStyle(color: EmmColors.cyan500, fontWeight: FontWeight.w700),
                ),
              ),
            ],
          ),
          if (_info != null) ...[EmmNote(icon: Icons.mail_outline, child: Text(_info!)), const SizedBox(height: 12)],
          if (_error != null) ...[EmmErrorBanner(_error!), const SizedBox(height: 12)],
          EmmButton(label: 'Vérifier', loading: _loading, onPressed: _verify),
          const SizedBox(height: 8),
          EmmButton(label: 'Plus tard', style: EmmButtonStyle.ghost, onPressed: () => Navigator.of(context).pop()),
          const SizedBox(height: 16),
          const EmmNote(
            child: Text(
              'Ton compte fonctionne déjà. Vérifier ton e-mail te permet de récupérer ton compte '
              'si tu oublies ton mot de passe, et de te connecter avec ton e-mail.',
            ),
          ),
        ],
      ),
    );
  }
}
