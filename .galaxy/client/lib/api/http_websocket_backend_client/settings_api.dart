part of '../http_websocket_backend_client.dart';

mixin SettingsApiMethods {
  http.Client get _httpClient;
  BackendConfig get _config;
  bool get _isDisposed;
  void _emitError(AssistantError error);

  @override
  Future<Map<String, dynamic>?> startOllamaModelPull(String model) async {
    try {
      final response = await _httpClient
          .post(
            _config.ollamaPullUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'model': model}),
          )
          .timeout(const Duration(seconds: 15));
      final value = jsonDecode(response.body);
      return response.statusCode == 202 && value is Map<String, dynamic>
          ? value
          : null;
    } catch (_) {
      return null;
    }
  }

  @override
  Future<Map<String, dynamic>?> getOllamaModelPull(String jobId) async {
    try {
      final response = await _httpClient
          .get(_config.ollamaPullStatusUri(jobId))
          .timeout(const Duration(seconds: 10));
      final value = jsonDecode(response.body);
      return response.statusCode == 200 && value is Map<String, dynamic>
          ? value
          : null;
    } catch (_) {
      return null;
    }
  }

  @override
  Future<bool> changeAgentProvider(
    String providerName, {
    String? modelName,
  }) async {
    if (_isDisposed) return false;
    try {
      final response = await _httpClient
          .patch(
            _config.changeProviderUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({
              'provider': providerName,
              if (modelName != null) 'model': modelName,
            }),
          )
          .timeout(_config.requestTimeout);

      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body);
        if (decoded is Map<String, dynamic>) {
          return (decoded['Success'] as bool?) ?? true;
        }
        return true;
      } else {
        final decoded = jsonDecode(response.body);
        final message = (decoded is Map<String, dynamic>)
            ? (decoded['Error'] as String? ??
                  'Provider change rejected by backend.')
            : 'Provider change rejected by backend.';
        _emitError(
          AssistantError(
            type: AssistantErrorType.requestFailure,
            userMessage: message,
          ),
        );
      }
    } catch (_) {
      _emitError(
        const AssistantError(
          type: AssistantErrorType.requestFailure,
          userMessage: 'Unable to update LLM provider.',
        ),
      );
    }
    return false;
  }

  @override
  Future<bool> changeAgentTemperature(double temperature) async {
    if (_isDisposed) return false;
    try {
      final response = await _httpClient
          .patch(
            _config.changeTemperatureUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'temperature': temperature}),
          )
          .timeout(_config.requestTimeout);

      if (response.statusCode == 201 || response.statusCode == 200) {
        return true;
      }
    } catch (_) {
      _emitError(
        const AssistantError(
          type: AssistantErrorType.requestFailure,
          userMessage: 'Unable to update agent temperature.',
        ),
      );
    }
    return false;
  }
}
