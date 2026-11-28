import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/widgets/emm_brand.dart';
import '../../../core/widgets/emm_button.dart';
import '../../../core/widgets/emm_field.dart';
import '../../../core/widgets/emm_note.dart';
import '../application/session_controller.dart';
import '../domain/registration_form.dart';

/// Écran 03 · Inscription : vrai prénom et vrai nom, e-mail et téléphone facultatifs.
/// L'identifiant de connexion et l'ID membre sont créés par le serveur.
class RegisterPage extends ConsumerStatefulWidget {
  const RegisterPage({super.key});

  @override
  ConsumerState<RegisterPage> createState() => _RegisterPageState();
}

class _RegisterPageState extends ConsumerState<RegisterPage> {
  final _formKey = GlobalKey<FormState>();
  final _firstName = TextEditingController();
  final _lastName = TextEditingController();
  final _birthDateText = TextEditingController();
  final _password = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();

  DateTime? _birthDate;
  String _gender = 'M';
  bool _isPlayer = false;
  String _playerSection = 'FB';
  bool _acceptTerms = false;
  bool _showPassword = false;
  bool _loading = false;

  /// Erreurs renvoyées par le serveur, par champ (« first_name », « phone »…).
  Map<String, String> _fieldErrors = const {};
  String? _error;

  @override
  void dispose() {
    for (final c in [_firstName, _lastName, _birthDateText, _password, _email, _phone]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _pickBirthDate() async {
    final now = DateTime.now();
    final picked = await showDatePicker(
      context: context,
      initialDate: _birthDate ?? DateTime(now.year - 18),
      firstDate: DateTime(1920),
      lastDate: now,
      helpText: 'Date de naissance',
    );
    if (picked != null) {
      setState(() {
        _birthDate = picked;
        _birthDateText.text =
            '${picked.day.toString().padLeft(2, '0')} / ${picked.month.toString().padLeft(2, '0')} / ${picked.year}';
      });
    }
  }

  Future<void> _submit() async {
    setState(() {
      _fieldErrors = const {};
      _error = null;
    });
    if (!_formKey.currentState!.validate()) return;
    if (!_acceptTerms) {
      setState(() => _error = "Tu dois accepter les conditions d'utilisation.");
      return;
    }

    setState(() => _loading = true);
    try {
      await ref.read(sessionProvider.notifier).register(
            RegistrationForm(
              firstName: _firstName.text,
              lastName: _lastName.text,
              birthDate: _birthDate!,
              gender: _gender,
              password: _password.text,
              acceptTerms: _acceptTerms,
              email: _email.text,
              phone: _phone.text,
              isPlayer: _isPlayer,
              playerSection: _playerSection,
            ),
          );
      // L'aiguillage de l'app affiche l'écran « Compte créé ».
    } on ApiException catch (error) {
      setState(() {
        _fieldErrors = error.fields;
        // Message général seulement si l'erreur ne concerne pas un champ visible
        _error = error.fields.isEmpty ? error.message : null;
      });
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  String? _required(String? value) => (value == null || value.trim().isEmpty) ? 'Champ obligatoire.' : null;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Créer mon compte', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
      body: Form(
        key: _formKey,
        child: EmmScreenBody(
          children: [
            const SocialSignInButtons(),
            const OrDivider(),
            const Text('Bienvenue dans la famille', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900)),
            const SizedBox(height: 16),
            EmmField(
              label: 'Prénom * · ton vrai prénom',
              controller: _firstName,
              hint: 'Ahmed',
              textInputAction: TextInputAction.next,
              validator: _required,
              serverError: _fieldErrors['first_name'],
            ),
            EmmField(
              label: 'Nom * · ton vrai nom',
              controller: _lastName,
              hint: 'Ben Salem',
              textInputAction: TextInputAction.next,
              validator: _required,
              serverError: _fieldErrors['last_name'],
              helper: 'Lettres uniquement · pas de chiffres ni de pseudo',
            ),
            EmmField(
              label: 'Date de naissance *',
              controller: _birthDateText,
              hint: 'JJ / MM / AAAA',
              readOnly: true,
              onTap: _pickBirthDate,
              validator: (_) => _birthDate == null ? 'Champ obligatoire.' : null,
              serverError: _fieldErrors['birth_date'],
              suffix: const Icon(Icons.calendar_month, color: EmmColors.ink400),
            ),
            const EmmLabel('Je suis…'),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(child: _GenderCard(label: 'MAKARIMISTE', sub: 'Un supporter', selected: _gender == 'M', female: false, onTap: () => setState(() => _gender = 'M'))),
                const SizedBox(width: 10),
                Expanded(child: _GenderCard(label: 'MAKARIMISTA', sub: 'Une supportrice', selected: _gender == 'F', female: true, onTap: () => setState(() => _gender = 'F'))),
              ],
            ),
            const SizedBox(height: 16),
            EmmField(
              label: 'Mot de passe *',
              controller: _password,
              obscure: !_showPassword,
              validator: _required,
              serverError: _fieldErrors['password'],
              autofillHints: const [AutofillHints.newPassword],
              suffix: IconButton(
                icon: Icon(_showPassword ? Icons.visibility_off : Icons.visibility, color: EmmColors.ink400),
                onPressed: () => setState(() => _showPassword = !_showPassword),
              ),
            ),
            const EmmNote(
              warning: true,
              icon: Icons.warning_amber_rounded,
              child: Text.rich(
                TextSpan(
                  children: [
                    TextSpan(
                      text: 'Facultatif, mais indispensable pour récupérer ton compte',
                      style: TextStyle(fontWeight: FontWeight.w800, color: Colors.white),
                    ),
                    TextSpan(text: " si tu oublies ton mot de passe. Ajoute au moins l'un des deux."),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            EmmField(
              label: 'E-mail (facultatif)',
              controller: _email,
              hint: 'ahmed.b@exemple.tn',
              keyboardType: TextInputType.emailAddress,
              serverError: _fieldErrors['email'],
            ),
            EmmField(
              label: 'Téléphone (facultatif)',
              controller: _phone,
              hint: '22 123 456',
              keyboardType: TextInputType.phone,
              serverError: _fieldErrors['phone'],
            ),
            const EmmLabel('Au club'),
            _SwitchRow(
              label: 'Je suis joueur du club',
              value: _isPlayer,
              onChanged: (v) => setState(() => _isPlayer = v),
            ),
            if (_isPlayer) ...[
              const SizedBox(height: 6),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'FB', label: Text('Football')),
                  ButtonSegment(value: 'HB', label: Text('Handball')),
                ],
                selected: {_playerSection},
                onSelectionChanged: (s) => setState(() => _playerSection = s.first),
              ),
              if (_fieldErrors['player_section'] != null)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(_fieldErrors['player_section']!, style: const TextStyle(color: EmmColors.danger, fontSize: 12)),
                ),
              const SizedBox(height: 6),
            ],
            const _SwitchRow(
              label: 'Mon enfant est joueur du club',
              subtitle: "Bientôt : tu pourras ajouter ton enfant depuis ton compte",
              value: false,
              onChanged: null,
            ),
            _SwitchRow(
              label: "J'accepte les conditions d'utilisation",
              value: _acceptTerms,
              onChanged: (v) => setState(() => _acceptTerms = v),
            ),
            if (_fieldErrors['accept_terms'] != null)
              Text(_fieldErrors['accept_terms']!, style: const TextStyle(color: EmmColors.danger, fontSize: 12)),
            const SizedBox(height: 16),
            if (_error != null) ...[EmmErrorBanner(_error!), const SizedBox(height: 12)],
            EmmButton(label: 'Créer mon compte', style: EmmButtonStyle.gold, loading: _loading, onPressed: _submit),
          ],
        ),
      ),
    );
  }
}

class _GenderCard extends StatelessWidget {
  const _GenderCard({required this.label, required this.sub, required this.selected, required this.female, required this.onTap});

  final String label;
  final String sub;
  final bool selected;
  final bool female;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final cardGradient = female
        ? const LinearGradient(colors: [Color(0xFF9FDCF7), Color(0xFF5BB8E8)])
        : const LinearGradient(colors: [EmmColors.navy700, EmmColors.navy900]);
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(16),
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: selected ? EmmColors.gold500 : Colors.white.withValues(alpha: .08), width: selected ? 2 : 1),
          color: EmmColors.navy800,
        ),
        child: Column(
          children: [
            Container(
              height: 54,
              width: double.infinity,
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(gradient: cardGradient, borderRadius: BorderRadius.circular(10)),
              child: Text(label, style: TextStyle(fontWeight: FontWeight.w900, fontSize: 11, color: female ? EmmColors.navy900 : EmmColors.gold300)),
            ),
            const SizedBox(height: 8),
            Text(selected ? '$sub ✓' : sub, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
          ],
        ),
      ),
    );
  }
}

class _SwitchRow extends StatelessWidget {
  const _SwitchRow({required this.label, required this.value, required this.onChanged, this.subtitle});

  final String label;
  final String? subtitle;
  final bool value;
  final ValueChanged<bool>? onChanged;

  @override
  Widget build(BuildContext context) {
    return Opacity(
      opacity: onChanged == null ? .5 : 1,
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 6),
        decoration: BoxDecoration(border: Border(bottom: BorderSide(color: Colors.white.withValues(alpha: .07)))),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(label, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
                  if (subtitle != null) Text(subtitle!, style: const TextStyle(fontSize: 11, color: EmmColors.ink400)),
                ],
              ),
            ),
            Switch(value: value, onChanged: onChanged),
          ],
        ),
      ),
    );
  }
}
