import 'package:dio/dio.dart';
import 'package:emm/core/api/api_exception.dart';
import 'package:flutter_test/flutter_test.dart';

DioException _error({int? status, Object? data}) {
  final request = RequestOptions(path: '/api/v1/auth/register/');
  return DioException(
    requestOptions: request,
    response: status == null ? null : Response(requestOptions: request, statusCode: status, data: data),
  );
}

void main() {
  test('lit le format d\'erreur unique du back-end avec les erreurs par champ', () {
    final error = ApiException.fromDio(_error(status: 400, data: {
      'code': 'invalid',
      'message': 'Écris ton vrai nom.',
      'fields': {
        'first_name': ['Écris ton vrai nom.'],
        'device': {
          'platform': ['Choix invalide.'],
        },
      },
    }));

    expect(error.code, 'invalid');
    expect(error.message, 'Écris ton vrai nom.');
    expect(error.fields['first_name'], 'Écris ton vrai nom.');
    expect(error.fields['device'], 'Choix invalide.');
    expect(error.statusCode, 400);
  });

  test('sans réponse du serveur : erreur réseau lisible', () {
    final error = ApiException.fromDio(_error());
    expect(error.isNetworkError, isTrue);
    expect(error.message, contains('serveur'));
  });

  test('réponse inattendue : message générique', () {
    final error = ApiException.fromDio(_error(status: 500, data: '<html>'));
    expect(error.code, 'server_error');
  });
}
