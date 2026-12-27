import 'package:flutter/foundation.dart';
import 'backend_service.dart';

/// Client-side telemetry reporting engine for OmniSeller.
class TelemetryClient {
  TelemetryClient._();
  static final TelemetryClient instance = TelemetryClient._();

  BackendClient? _backend;
  bool _initialized = false;

  void initialize(BackendClient backend) {
    _backend = backend;
    if (_initialized) return;
    _initialized = true;

    // Flutter framework uncaught error hook
    final originalFlutterError = FlutterError.onError;
    FlutterError.onError = (FlutterErrorDetails details) {
      recordClientCrash(
        error: details.exceptionAsString(),
        stackTrace: details.stack?.toString() ?? '',
        context: {'library': details.library ?? 'flutter_framework'},
      );
      originalFlutterError?.call(details);
    };

    // Platform engine uncaught error hook
    PlatformDispatcher.instance.onError = (Object error, StackTrace stack) {
      recordClientCrash(
        error: error.toString(),
        stackTrace: stack.toString(),
        context: {'source': 'PlatformDispatcher.onError'},
      );
      return false;
    };
  }

  Future<void> recordClientCrash({
    required String error,
    required String stackTrace,
    Map<String, dynamic>? context,
  }) async {
    if (_backend == null) return;
    try {
      await _backend!.post('/v1/telemetry/crash', {
        'errorMessage': error,
        'stackTrace': stackTrace,
        'context': context ?? const {},
      });
    } catch (_) {
      // Never crash during error reporting
    }
  }

  Future<bool> saveEulaConsent({
    required bool eulaAccepted,
    required bool telemetryOptIn,
  }) async {
    if (_backend == null) return false;
    try {
      final res = await _backend!.post('/v1/telemetry/eula-consent', {
        'eulaAccepted': eulaAccepted,
        'telemetryOptIn': telemetryOptIn,
      });
      return res['ok'] == true;
    } catch (_) {
      return false;
    }
  }
}
