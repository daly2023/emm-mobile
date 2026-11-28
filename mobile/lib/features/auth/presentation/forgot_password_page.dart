import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../application/session_controller.dart';
import 'reset_password_page.dart';

/// Écran 32 bis · Mot de passe oublié : choisir comment recevoir son code.
class ForgotPasswordPage extends ConsumerStatefulWidget {
  const ForgotPasswordPage({super.key, this.initialIdentifier = ''});

  final String initialIdentifier;

  @override
  ConsumerState<ForgotPasswordPage> createState() => _ForgotPasswordPageState();
}

class _ForgotPasswordPageState extends ConsumerState<ForgotPasswordPage> {
  final _formKey = GlobalKey<FormState>();
  late final _identifier = TextEditingController(text: widget.initialIdentifier);
  bool _loading = false;
  String? _error;

  @override
  void dispose() {
    _identifier.dispose();
    super.dispose();
  }

  Future<void> _sendCode() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final message = await ref.read(authApiProvider).forgotPassword(_identifier.text);
      if (!mounted) return;
      await Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (_) => ResetPasswordPage(identifier: _identifier.text.trim(), serverMessage: message),
        ),
      );
    } on ApiException catch (error) {
      setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _showClubInfo() {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: EmmColors.navy800,
        title: const Text('Récupérer mon compte au club', style: TextStyle(fontWeight: FontWeight.w900)),
        content: const Text(
          "Sans e-mail ni téléphone, rends-toi au club avec une pièce d'identité. "
          "Un administrateur vérifie ton identité et te remet un code à usage unique, valable 15 minutes. "
          'Tu le saisis ensuite ici, puis tu choisis toi-même ton nouveau mot de passe.\n\n'
          "Bientôt disponible dans l'app.",
          style: TextStyle(color: EmmColors.ink200, height: 1.5),
        ),
        actions: [TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Compris'))],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Mot de passe oublié', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: Form(
        key: _formKey,
        child: EmmScreenBody(
          children: [
            const SizedBox(height: 8),
            const Center(child: EmmBigIcon(icon: Icons.key_rounded)),
            const SizedBox(height: 14),
            const Text('Récupérer mon compte', textAlign: TextAlign.center, style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900)),
            const SizedBox(height: 4),
            const Text('Choisis comment recevoir ton code', textAlign: TextAlign.center, style: TextStyle(color: EmmColors.ink200)),
            const SizedBox(height: 20),
            EmmField(
              label: 'Identifiant, téléphone ou e-mail',
              controller: _identifier,
              hint: 'ahmed.bensalem',
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Champ obligatoire.' : null,
            ),
            const _Choice(
              icon: Icons.mail_outline,
              title: 'Par e-mail',
              subtitle: 'Code à 6 chiffres envoyé à l\'e-mail de ton compte · valable 10 min',
              tag: 'GRATUIT',
              selected: true,
            ),
            const _Choice(
              icon: Icons.sms_outlined,
              title: 'Par SMS',
              subtitle: 'Disponible quand le club activera les SMS',
              tag: 'BIENTÔT',
              enabled: false,
            ),
            _Choice(
              icon: Icons.badge_outlined,
              title: 'Au club, en personne',
              subtitle: 'Sans e-mail ni téléphone : un administrateur te remet un code à usage unique',
              tag: 'SANS E-MAIL',
              onTap: _showClubInfo,
            ),
            const SizedBox(height: 6),
            if (_error != null) ...[EmmErrorBanner(_error!), const SizedBox(height: 12)],
            EmmButton(label: 'Recevoir mon code', loading: _loading, onPressed: _sendCode),
            const SizedBox(height: 14),
            const EmmNote(
              child: Text(
                "Avec Google ou Apple, il n'y a pas de mot de passe à oublier. "
                'Après le code, tu choisis toi-même ton nouveau mot de passe.',
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _Choice extends StatelessWidget {
  const _Choice({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.tag,
    this.selected = false,
    this.enabled = true,
    this.onTap,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final String tag;
  final bool selected;
  final bool enabled;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Opacity(
      opacity: enabled ? 1 : .45,
      child: Container(
        margin: const EdgeInsets.only(bottom: 10),
        decoration: BoxDecoration(
          color: EmmColors.navy800,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: selected ? EmmColors.cyan500 : Colors.white.withValues(alpha: .07)),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Row(
              children: [
                Container(
                  width: 44,
                  height: 44,
                  decoration: BoxDecoration(gradient: EmmColors.brandGradient, borderRadius: BorderRadius.circular(14)),
                  child: Icon(icon, color: Colors.white, size: 22),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(title, style: const TextStyle(fontWeight: FontWeight.w900)),
                      const SizedBox(height: 2),
                      Text(subtitle, style: const TextStyle(fontSize: 11, color: EmmColors.ink400, height: 1.4)),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 4),
                  decoration: BoxDecoration(color: Colors.white.withValues(alpha: .08), borderRadius: BorderRadius.circular(8)),
                  child: Text(tag, style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w900, color: EmmColors.ink200)),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
