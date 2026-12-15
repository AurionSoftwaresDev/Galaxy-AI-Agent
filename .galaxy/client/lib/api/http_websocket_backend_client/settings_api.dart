part of '../http_websocket_backend_client.dart';

mixin SettingsApiMethods {
    http.Client get _httpClient;
    BackendConfig get _config;
    bool get _isDisposed;
    void _emitError(AssistantError error);

    @override
    Future<bool> changeAgentProvider(String providerName) async {
        if (_isDisposed) return false;
        try {
            final response = await _httpClient
                .patch(
                    _config.changeProviderUri,
                    headers: const {'Content-Type': 'application/json'},
                    body: jsonEncode({'provider': providerName}),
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
