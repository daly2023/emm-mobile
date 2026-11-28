import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class Tokens {
  const Tokens({required this.access, required this.refresh});

  final String access;
  final String refresh;
}

/// Les tokens sont rangés dans le coffre-fort du téléphone
/// (Keychain sur iPhone, Keystore sur Android) — §6.5.
class TokenStorage {
  TokenStorage([FlutterSecureStorage? storage]) : _storage = storage ?? const FlutterSecureStorage();

  static const _accessKey = 'emm_access';
  static const _refreshKey = 'emm_refresh';

  final FlutterSecureStorage _storage;
  Tokens? _cache;
  bool _loaded = false;

  Future<Tokens?> read() async {
    if (_loaded) return _cache;
    final access = await _storage.read(key: _accessKey);
    final refresh = await _storage.read(key: _refreshKey);
    _cache = (access != null && refresh != null) ? Tokens(access: access, refresh: refresh) : null;
    _loaded = true;
    return _cache;
  }

  Future<void> save(Tokens tokens) async {
    _cache = tokens;
    _loaded = true;
    await _storage.write(key: _accessKey, value: tokens.access);
    await _storage.write(key: _refreshKey, value: tokens.refresh);
  }

  Future<void> clear() async {
    _cache = null;
    _loaded = true;
    await _storage.delete(key: _accessKey);
    await _storage.delete(key: _refreshKey);
  }
}
