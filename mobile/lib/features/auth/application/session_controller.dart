import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/config.dart';
import '../../../core/api/api_client.dart';
import '../../../core/api/api_exception.dart';
import '../../../core/auth/token_storage.dart';
import '../data/auth_api.dart';
import '../domain/registration_form.dart';
import '../domain/user_profile.dart';

enum SessionStatus { unknown, signedOut, signedIn }

class SessionState {
  const SessionState({required this.status, this.user, this.justRegistered = false, this.notice});

  const SessionState.unknown() : this(status: SessionStatus.unknown);

  final SessionStatus status;
  final UserProfile? user;

  /// Vrai juste après l'inscription : on montre l'écran « Compte créé ».
  final bool justRegistered;

  /// Message à afficher une fois (ex. « Session expirée »).
  final String? notice;
}

// --- Fournisseurs (Riverpod) ----------------------------------------------------

final tokenStorageProvider = Provider<TokenStorage>((ref) => TokenStorage());

final apiClientProvider = Provider<ApiClient>(
  (ref) => ApiClient(
    baseUrl: AppConfig.apiUrl,
    storage: ref.read(tokenStorageProvider),
    onSessionExpired: () => ref.read(sessionProvider.notifier).expire(),
  ),
);

final authApiProvider = Provider<AuthApi>((ref) => AuthApi(ref.read(apiClientProvider)));

final sessionProvider = NotifierProvider<SessionController, SessionState>(SessionController.new);

/// État de connexion de l'app : qui est connecté, et les actions qui le changent.
class SessionController extends Notifier<SessionState> {
  AuthApi get _api => ref.read(authApiProvider);
  TokenStorage get _storage => ref.read(tokenStorageProvider);

  @override
  SessionState build() {
    Future.microtask(_restore);
    return const SessionState.unknown();
  }

  /// Au démarrage : si des tokens sont rangés, on récupère le profil.
  Future<void> _restore() async {
    final tokens = await _storage.read();
    if (tokens == null) {
      state = const SessionState(status: SessionStatus.signedOut);
      return;
    }
    try {
      final user = await _api.me();
      state = SessionState(status: SessionStatus.signedIn, user: user);
    } on ApiException catch (error) {
      if (!error.isNetworkError) await _storage.clear();
      state = SessionState(
        status: SessionStatus.signedOut,
        notice: error.isNetworkError ? error.message : null,
      );
    }
  }

  Future<void> register(RegistrationForm form) async {
    final session = await _api.register(form);
    await _storage.save(session.tokens);
    state = SessionState(status: SessionStatus.signedIn, user: session.user, justRegistered: true);
  }

  Future<void> login(String identifier, String password) async {
    final session = await _api.login(identifier, password);
    await _storage.save(session.tokens);
    state = SessionState(status: SessionStatus.signedIn, user: session.user);
  }

  Future<void> refreshProfile() async {
    final user = await _api.me();
    state = SessionState(status: SessionStatus.signedIn, user: user);
  }

  /// Met à jour le profil affiché après une modification (e-mail, téléphone…).
  void updateUser(UserProfile user) {
    state = SessionState(status: SessionStatus.signedIn, user: user, justRegistered: state.justRegistered);
  }

  /// Supprime définitivement le compte, puis revient à l'accueil.
  Future<void> deleteAccount(String password) async {
    await _api.deleteAccount(password);
    await _storage.clear();
    state = const SessionState(status: SessionStatus.signedOut, notice: 'Ton compte a été supprimé.');
  }

  void acknowledgeWelcome() {
    state = SessionState(status: SessionStatus.signedIn, user: state.user);
  }

  Future<void> logout() async {
    final tokens = await _storage.read();
    if (tokens != null) {
      try {
        await _api.logout(tokens.refresh);
      } on ApiException {
        // Même hors ligne, on se déconnecte localement.
      }
    }
    await _storage.clear();
    state = const SessionState(status: SessionStatus.signedOut);
  }

  /// Appelé par le client API quand les tokens ne sont plus valables
  /// (refresh expiré, ou appareil déconnecté à distance).
  void expire() {
    if (state.status == SessionStatus.signedOut) return;
    state = const SessionState(
      status: SessionStatus.signedOut,
      notice: 'Ta session a expiré ou cet appareil a été déconnecté. Reconnecte-toi.',
    );
  }
}
