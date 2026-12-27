import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import '../models/app_snapshot.dart';

abstract class BackendClient {
  bool get connected;
  String get statusText;
  Future<void> start();
  Future<AppSnapshot> loadSnapshot();
  Future<Map<String, dynamic>> saveListingGroup(
    String name,
    Map<String, dynamic> data,
  );
  Future<Map<String, dynamic>> deleteListingGroup(String name);
  Future<Map<String, dynamic>> cleanMaintenanceFiles();
  Future<Map<String, dynamic>> selfHealSystem();
  Future<Map<String, dynamic>> validateStorage();
  Future<Map<String, dynamic>> startAutomation(Map<String, dynamic> command);
  Future<Map<String, dynamic>> automationCommand(String action);
  Future<Map<String, dynamic>> saveSettings(
    Map<String, dynamic> settings, {
    String? aiApiKey,
  });
  Future<Map<String, dynamic>> testAi({
    String? provider,
    String? apiKey,
    String? model,
  });
  Future<Map<String, dynamic>> improveListing(String title, String description);
  Future<Map<String, dynamic>> generateSeoListing({
    required String title,
    String description = '',
    String category = 'Miscellaneous',
    String tags = '',
  });
  Future<Map<String, dynamic>> bulkImproveListings(
    List<Map<String, dynamic>> items,
  );
  Future<Map<String, dynamic>> shuffleImages(List<String> images);
  Future<Map<String, dynamic>> generateSeoTitles({
    required String seedTitle,
    String category = 'Miscellaneous',
    int count = 10,
  });
  Future<Map<String, dynamic>> generateAiLocations({
    required String seedTitle,
    String category = 'Miscellaneous',
    int count = 10,
    String targetCity = '',
  });
  Future<Map<String, dynamic>> generateFullListingPreview({
    required String subject,
    String category = 'Miscellaneous',
    String condition = 'New',
    String existingDesc = '',
    int count = 10,
    String targetCity = '',
    String price = '',
  });
  Future<String> generateTitle({
    required String seedTitle,
    String category = 'Miscellaneous',
  });
  Future<String> generateDescription({
    required String seedTitle,
    String category = 'Miscellaneous',
    String condition = 'New',
    String existingDescription = '',
  });
  Future<String> generateTags({
    required String title,
    required String category,
  });
  Future<List<String>> generateComments({
    required String topic,
    int count = 8,
    String tone = 'friendly',
  });
  Future<List<String>> generateListingImages({
    required String title,
    String category = 'Miscellaneous',
    String description = '',
    String location = 'USA',
    String customPrompt = '',
    int count = 1,
    String model = 'nanobanana',
    String condition = 'New',
    String availability = 'In Stock',
    String price = '',
    String visualStyle = 'default',
  });
  Future<List<Map<String, dynamic>>> fulfillAllFromFirst({
    required List<Map<String, dynamic>> products,
    String targetCity = '',
  });
  Future<Map<String, dynamic>> generate20Variations({
    required Map<String, dynamic> baseItem,
    int count = 20,
    String targetCity = '',
  });
  Future<Map<String, dynamic>> generateListingFromScratch({
    required String category,
    String keyword = '',
    String seedTitle = '',
    String seedDescription = '',
    String condition = 'New',
    String price = '',
    int titleCount = 15,
    int locationCount = 10,
    int count = 20,
    String imageFolder = '',
    String targetCity = '',
  });
  Future<Map<String, dynamic>> saveAccount(Map<String, dynamic> account);
  Future<Map<String, dynamic>> openAccount(String id);
  Future<Map<String, dynamic>> applyAccountSession(String id);
  Future<Map<String, dynamic>> deleteAccount(String id);
  Future<Map<String, dynamic>> duplicateAccount(String id);
  Future<Map<String, dynamic>> testAccountProxy(String id);
  Future<Map<String, dynamic>> createAccountGroup(String name);
  Future<Map<String, dynamic>> saveCampaign(Map<String, dynamic> campaign);
  Future<Map<String, dynamic>> deleteCampaign(String id);
  Future<Map<String, dynamic>> runCampaign(String id);
  Future<Map<String, dynamic>> saveSchedule(Map<String, dynamic> schedule);
  Future<Map<String, dynamic>> deleteSchedule(String id);
  Future<Map<String, dynamic>> runScheduleNow(String id);
  Future<Map<String, dynamic>> runTool(Map<String, dynamic> command);
  Future<Map<String, dynamic>> validateAutomation(Map<String, dynamic> command);
  Future<Map<String, dynamic>> loadDiagnostics();
  Future<List<String>> loadLogs();
  Future<Map<String, dynamic>> signIn(String email, String password);
  Future<Map<String, dynamic>> signUp(String name, String email, String password);
  Future<Map<String, dynamic>> signInWithGoogle();
  Future<Map<String, dynamic>> signOut();
  Future<Map<String, dynamic>> savePlanSelection(String planId, String billingCycle);
  Future<Map<String, dynamic>> refreshAccountStatus();
  Future<List<PlanTierData>> loadPricingCatalogue();
  Future<Map<String, dynamic>> activateDemo({int hours = 24});
  Future<Map<String, dynamic>> createBackup({String tag = 'manual'});
  Future<Map<String, dynamic>> restoreBackup(String backupId);
  Future<Map<String, dynamic>> openLogsFolder();
  Future<Map<String, dynamic>> loadDiagnosticSession();
  Future<void> logSemanticAction(
    String action, {
    String category,
    Map<String, dynamic>? details,
  });
  Future<Map<String, dynamic>> openTestReportFolder();
  Future<Map<String, dynamic>> exportDiagnosticZip();
  Future<Map<String, dynamic>> load30DayAnalytics();
  Future<Map<String, dynamic>> testWebhooks({
    required String telegramToken,
    required String telegramChatId,
    required String discordUrl,
  });
  Future<Map<String, dynamic>> getFingerprint();
  Future<Map<String, dynamic>> rotateFingerprint([String accountId = '']);
  Future<Map<String, dynamic>> importBulkCatalog(String rawData);
  Future<Map<String, dynamic>> testTts([int? volume]);
  Future<Map<String, dynamic>> loadAutoReplySnapshot([String? accountId]);
  Future<Map<String, dynamic>> startAutoReply([List<String>? targetAccounts]);
  Future<Map<String, dynamic>> stopAutoReply();
  Future<Map<String, dynamic>> saveAutoReplySettings(Map<String, dynamic> settings);
  Future<Map<String, dynamic>> saveAccountBusinessProfile(Map<String, dynamic> profile);
  Future<Map<String, dynamic>> updateLead({required String leadId, String? stage, String? notes});
  Future<Map<String, dynamic>> updateConversation({required String threadId, String? draft, String? state});
  Future<Map<String, dynamic>> clearAutoReplyHistory();
  Future<Map<String, dynamic>> testAutoReplyVoice({String? voice, String? text, String? apiKey, String? model});
  Future<Map<String, dynamic>> testRentalVoice({
    String? voiceId,
    String? text,
    String? intent,
    String? price,
    String? location,
    String? apiKey,
    String? engine,
  });
  Future<Map<String, dynamic>> getRentalVoiceScript({
    String? buyerName,
    String? inquiryText,
    String? price,
    String? location,
    String? intent,
    bool? isUrdu,
  });
  Future<Map<String, dynamic>> testAutoReplyModel({required String model, String? apiKey});
  Future<Map<String, dynamic>> generateImageVariations({required String sourceImage, int count = 20, String? outputDir});
  Future<Map<String, dynamic>> scanDuplicateImages(String folderPath);
  Future<Map<String, dynamic>> spinSpintax({required String template, int count = 10});
  Future<Map<String, dynamic>> generateFancyFonts(String text);
  Future<Map<String, dynamic>> testProxiesList(List<String> proxies);
  Future<Map<String, dynamic>> scoreListingContent(Map<String, dynamic> listing);
  Future<List<Map<String, dynamic>>> getLocationCountries();
  Future<List<Map<String, dynamic>>> getLocationStates({String country = 'US'});
  Future<List<Map<String, dynamic>>> getLocationCities({
    required String state,
    int? limit,
    int offset = 0,
  });
  Future<List<Map<String, dynamic>>> searchLocationCities({
    required String state,
    required String query,
    int limit = 50,
  });
  Future<Map<String, dynamic>> getLocationPreflight({
    String country = 'US',
    String state = 'TX',
    String mode = 'STRUCTURED',
    String targeting = 'AUTOMATIC',
    List<String>? selectedCityIds,
    String custom = '',
  });
  Future<Map<String, dynamic>> saveCampaignLocationSettings(
    Map<String, dynamic> settings,
  );
  Future<Map<String, dynamic>?> getCampaignLocationSettings(String campaignId);
  Future<Map<String, dynamic>> getSmsSettings();
  Future<Map<String, dynamic>> saveSmsSettings(Map<String, dynamic> settings);
  Future<Map<String, dynamic>> testSmsConnection({String? apiKey, String? provider});
  Future<Map<String, dynamic>> orderSmsNumber({String service = 'fb', String country = 'US'});
  Future<Map<String, dynamic>> checkSmsCode({required String orderId});
  Future<Map<String, dynamic>> cancelSmsOrder({required String orderId});
  Future<Map<String, dynamic>> finishSmsOrder({required String orderId});
  Future<Map<String, dynamic>> triggerInstantRenew();
  Future<Map<String, dynamic>> openCookieExtensionFolder();

  // Auto Clicker Studio
  Future<Map<String, dynamic>> getAutoClickerStatus();
  Future<Map<String, dynamic>> getCursorPos();
  Future<Map<String, dynamic>> startAutoClicker({
    String mode = 'cursor',
    String action = 'left',
    int intervalMs = 100,
    bool jitterEnabled = true,
    int jitterPercent = 15,
    int pixelJitterPx = 2,
    int repeatCount = 0,
    List<Map<String, dynamic>>? targets,
  });
  Future<Map<String, dynamic>> stopAutoClicker();
  Future<Map<String, dynamic>> toggleAutoClicker({
    String mode = 'cursor',
    String action = 'left',
    int intervalMs = 100,
    bool jitterEnabled = true,
    int jitterPercent = 15,
    int pixelJitterPx = 2,
    int repeatCount = 0,
    List<Map<String, dynamic>>? targets,
  });

  // Automated Facebook Account Creator
  Future<Map<String, dynamic>> getAccountCreationStatus();
  Future<Map<String, dynamic>> previewIdentity({String locale = 'US', String gender = 'random'});
  Future<Map<String, dynamic>> startAccountCreation({
    String locale = 'US',
    String gender = 'random',
    String proxy = '',
    bool headless = false,
    String groupName = 'Auto-Created',
    String? customPassword,
  });
  Future<Map<String, dynamic>> stopAccountCreation();

  Future<Map<String, dynamic>> get(String path);
  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> body);
  Future<bool> saveEulaConsent({required bool eulaAccepted, required bool telemetryOptIn});
  Future<void> recordCrash({required String errorMessage, required String stackTrace, Map<String, dynamic>? context});

  Future<void> close();
}

extension BackendTaskExtension on BackendClient {
  Future<Map<String, dynamic>> postTask(
    String path,
    Map<String, dynamic> body, {
    Duration pollInterval = const Duration(milliseconds: 700),
    Duration timeout = const Duration(minutes: 4),
    void Function(double? progress, String? stage)? onProgress,
  }) async {
    final initial = await post(path, body);
    if (initial['pending'] != true || initial['taskId'] == null) {
      return initial;
    }
    final taskId = initial['taskId'].toString();
    final deadline = DateTime.now().add(timeout);
    while (DateTime.now().isBefore(deadline)) {
      await Future<void>.delayed(pollInterval);
      final statusRes = await get(
        '/v1/tasks/status?id=${Uri.encodeQueryComponent(taskId)}',
      );
      if (onProgress != null) {
        onProgress(
          (statusRes['progress'] as num?)?.toDouble(),
          statusRes['stage']?.toString(),
        );
      }
      final status = statusRes['status']?.toString() ?? '';
      if (status != 'running' && statusRes['pending'] != true) {
        final inner = statusRes['result'];
        if (inner is Map) {
          return Map<String, dynamic>.from(inner);
        }
        return statusRes;
      }
    }
    throw TimeoutException('Background task $taskId timed out');
  }
}

const bool kDiagnosticTester = bool.fromEnvironment(
  'DIAGNOSTIC_TESTER',
  defaultValue: false,
);

class BackendService implements BackendClient {
  BackendService({
    String? baseUrl,
    String? token,
    Duration getTimeout = const Duration(seconds: 8),
  }) : _baseUri = baseUrl != null ? Uri.parse(baseUrl) : null,
       _getTimeout = getTimeout,
       _getBodyTimeout = getTimeout == const Duration(seconds: 8)
           ? const Duration(seconds: 12)
           : getTimeout {
    _token = token;
  }

  static BackendClient? activeInstance;

  Process? _process;
  Uri? _baseUri;
  String? _token;
  final Duration _getTimeout;
  final Duration _getBodyTimeout;
  String _statusText = 'Starting Python service…';
  String _lastError = '';

  @override
  bool get connected => _baseUri != null;
  @override
  String get statusText => _lastError.isNotEmpty ? _lastError : _statusText;

  @override
  Future<void> start() async {
    if (_baseUri != null && _token != null) {
      await _healthCheck();
      _statusText = 'Python backend connected';
      _lastError = '';
      activeInstance = this;
      return;
    }
    final configured = Platform.environment['LASHARY_BACKEND_URL'];
    final configuredToken = Platform.environment['LASHARY_BACKEND_TOKEN'];
    if (configured != null && configuredToken != null) {
      _baseUri = Uri.parse(configured);
      _token = configuredToken;
      await _healthCheck();
      _statusText = 'Python backend connected';
      _lastError = '';
      activeInstance = this;
      return;
    }
    final bundledBackend = _findBundledBackend();
    final root = bundledBackend == null ? _findProjectRoot() : null;
    if (bundledBackend == null && root == null) {
      throw StateError(
        'Bundled Python backend was not found. Reinstall OmniSeller.',
      );
    }
    _token = _secureToken();
    final environment = Map<String, String>.from(Platform.environment)
      ..['LASHARY_FLUTTER_IPC_TOKEN'] = _token!
      ..['LASHARY_FLUTTER_PARENT_PID'] = pid.toString();
    if (kDiagnosticTester) {
      environment['LASHARY_DIAGNOSTIC_TESTER'] = '1';
    }
    final readyFile = bundledBackend == null
        ? null
        : File(
            '${Directory.systemTemp.path}${Platform.pathSeparator}'
            'lashary_backend_${pid}_${DateTime.now().microsecondsSinceEpoch}.json',
          );
    late final String executable;
    late final List<String> arguments;
    if (bundledBackend != null) {
      executable = bundledBackend.path;
      arguments = [
        '--port',
        '0',
        '--parent-pid',
        pid.toString(),
        '--ready-file',
        readyFile!.path,
      ];
    } else {
      final existingPythonPath = Platform.environment['PYTHONPATH'];
      final sourcePath = '${root!.path}${Platform.pathSeparator}src';
      environment['PYTHONPATH'] = [
        sourcePath,
        if (existingPythonPath?.isNotEmpty == true) existingPythonPath!,
      ].join(';');
      executable = Platform.environment['LASHARY_PYTHON_EXE'] ?? 'python';
      arguments = [
        '-m',
        'fbmarketsuite.ipc.flutter_host',
        '--port',
        '0',
        '--parent-pid',
        pid.toString(),
      ];
    }
    _process = await Process.start(
      executable,
      arguments,
      workingDirectory: bundledBackend?.parent.path ?? root!.path,
      environment: environment,
      runInShell: false,
    );
    final ready = Completer<Map<String, dynamic>>();
    _process!.stdout
        .transform(utf8.decoder)
        .transform(const LineSplitter())
        .listen((line) {
          if (ready.isCompleted) return;
          try {
            final payload = jsonDecode(line);
            if (payload is Map && payload['event'] == 'ready') {
              ready.complete(Map<String, dynamic>.from(payload));
            }
          } catch (_) {
            // Non-protocol startup output is intentionally ignored.
          }
        });
    _process!.stderr
        .transform(utf8.decoder)
        .transform(const LineSplitter())
        .listen((line) {
          if (line.trim().isNotEmpty) _lastError = _safeError(line);
        });
    _process!.exitCode.then((code) {
      if (_baseUri != null) {
        _lastError = 'Python service stopped unexpectedly (code $code).';
        _baseUri = null;
      }
      if (readyFile == null && !ready.isCompleted) {
        ready.completeError(
          StateError('Python service exited with code $code.'),
        );
      }
    });
    final payload = readyFile == null
        ? await ready.future.timeout(
            const Duration(seconds: 20),
            onTimeout: () =>
                throw TimeoutException('Python service did not become ready.'),
          )
        : await _waitForReadyFile(readyFile);
    _baseUri = Uri(
      scheme: 'http',
      host: '127.0.0.1',
      port: payload['port'] as int,
    );
    await _healthCheck();
    _statusText = 'Python backend connected';
    _lastError = '';
    activeInstance = this;
  }

  Future<Map<String, dynamic>> _waitForReadyFile(File file) async {
    try {
      final deadline = DateTime.now().add(const Duration(seconds: 25));
      while (DateTime.now().isBefore(deadline)) {
        if (await file.exists()) {
          final decoded = jsonDecode(await file.readAsString());
          if (decoded is Map && decoded['event'] == 'ready') {
            return Map<String, dynamic>.from(decoded);
          }
        }
        if (_process == null) break;
        await Future<void>.delayed(const Duration(milliseconds: 100));
      }
      throw TimeoutException('Bundled Python service did not become ready.');
    } finally {
      try {
        if (await file.exists()) await file.delete();
      } catch (_) {
        // A stale readiness file contains no credentials and is safe to ignore.
      }
    }
  }

  @override
  Future<AppSnapshot> loadSnapshot() async {
    if (!connected) {
      await start();
    }
    return AppSnapshot.fromJson(await _get('/v1/snapshot'));
  }

  @override
  Future<Map<String, dynamic>> saveListingGroup(
    String name,
    Map<String, dynamic> data,
  ) => _post('/v1/listing-groups/save', {'name': name, 'data': data});

  @override
  Future<Map<String, dynamic>> deleteListingGroup(String name) =>
      _post('/v1/listing-groups/delete', {'name': name});

  @override
  Future<Map<String, dynamic>> cleanMaintenanceFiles() =>
      _post('/v1/maintenance/cleanup', const {});

  @override
  Future<Map<String, dynamic>> selfHealSystem() =>
      _post('/v1/maintenance/self-heal', const {});

  @override
  Future<Map<String, dynamic>> validateStorage() =>
      _post('/v1/maintenance/validate-storage', const {});

  @override
  Future<Map<String, dynamic>> startAutomation(Map<String, dynamic> command) =>
      _post('/v1/automation/start', command);

  @override
  Future<Map<String, dynamic>> automationCommand(String action) {
    if (!const {'pause', 'resume', 'stop'}.contains(action)) {
      throw ArgumentError.value(action, 'action', 'Unsupported command');
    }
    return _post('/v1/automation/$action', const {'source': 'flutter'});
  }

  @override
  Future<Map<String, dynamic>> saveSettings(
    Map<String, dynamic> settings, {
    String? aiApiKey,
  }) =>
      _post('/v1/settings/save', {'settings': settings, 'aiApiKey': ?aiApiKey});

  @override
  Future<Map<String, dynamic>> testAi({
    String? provider,
    String? apiKey,
    String? model,
  }) => _post('/v1/ai/test', {
    'provider': ?provider,
    'apiKey': ?apiKey,
    'model': ?model,
  });

  @override
  Future<Map<String, dynamic>> testTts([int? volume]) =>
      _post('/v1/settings/test-tts', {'voice_volume': ?volume});

  @override
  Future<Map<String, dynamic>> improveListing(
    String title,
    String description,
  ) => _post('/v1/ai/improve-listing', {
    'title': title,
    'description': description,
  });

  @override
  Future<Map<String, dynamic>> generateSeoListing({
    required String title,
    String description = '',
    String category = 'Miscellaneous',
    String tags = '',
  }) => _post('/v1/ai/seo-generate', {
    'title': title,
    'description': description,
    'category': category,
    'tags': tags,
  });

  @override
  Future<Map<String, dynamic>> bulkImproveListings(
    List<Map<String, dynamic>> items,
  ) => postTask('/v1/ai/bulk-improve', {'items': items, 'async': true});

  @override
  Future<Map<String, dynamic>> shuffleImages(List<String> images) =>
      _post('/v1/ai/shuffle-images', {'images': images});

  @override
  Future<Map<String, dynamic>> generateSeoTitles({
    required String seedTitle,
    String category = 'Miscellaneous',
    int count = 10,
  }) => _post('/v1/ai/generate-titles', {
    'title': seedTitle,
    'category': category,
    'count': count,
  });

  @override
  Future<Map<String, dynamic>> generateAiLocations({
    required String seedTitle,
    String category = 'Miscellaneous',
    int count = 10,
    String targetCity = '',
  }) => _post('/v1/ai/generate-locations', {
    'title': seedTitle,
    'category': category,
    'count': count,
    'target_city': targetCity,
  });

  @override
  Future<Map<String, dynamic>> generateFullListingPreview({
    required String subject,
    String category = 'Miscellaneous',
    String condition = 'New',
    String existingDesc = '',
    int count = 10,
    String targetCity = '',
    String price = '',
  }) => postTask('/v1/ai/generate-full-preview', {
    'title': subject,
    'category': category,
    'condition': condition,
    'description': existingDesc,
    'count': count,
    'target_city': targetCity,
    'price': price,
    'async': true,
  });

  @override
  Future<String> generateTitle({
    required String seedTitle,
    String category = 'Miscellaneous',
  }) async {
    final res = await _post('/v1/ai/generate-title', {
      'title': seedTitle,
      'category': category,
    });
    return (res['title'] as String?) ?? '';
  }

  @override
  Future<String> generateDescription({
    required String seedTitle,
    String category = 'Miscellaneous',
    String condition = 'New',
    String existingDescription = '',
  }) async {
    final res = await _post('/v1/ai/generate-description', {
      'title': seedTitle,
      'category': category,
      'condition': condition,
      'description': existingDescription,
    });
    return (res['description'] as String?) ?? '';
  }

  @override
  Future<String> generateTags({
    required String title,
    required String category,
  }) async {
    final res = await _post('/v1/ai/generate-tags', {
      'title': title,
      'category': category,
    });
    return (res['tags'] as String?) ?? '';
  }

  @override
  Future<List<String>> generateComments({
    required String topic,
    int count = 8,
    String tone = 'friendly',
  }) async {
    final res = await _post('/v1/ai/generate-comments', {
      'topic': topic,
      'count': count,
      'tone': tone,
    });
    final list = res['comments'];
    if (list is List) {
      return list.map((e) => e.toString()).toList();
    }
    return [];
  }

  @override
  Future<List<String>> generateListingImages({
    required String title,
    String category = 'Miscellaneous',
    String description = '',
    String location = 'USA',
    String customPrompt = '',
    int count = 1,
    String model = 'nanobanana',
    String condition = 'New',
    String availability = 'In Stock',
    String price = '',
    String visualStyle = 'default',
  }) async {
    final res = await postTask('/v1/ai/generate-images', {
      'title': title,
      'category': category,
      'description': description,
      'location': location,
      'custom_prompt': customPrompt,
      'count': count,
      'model': model,
      'condition': condition,
      'availability': availability,
      'price': price,
      'visual_style': visualStyle,
      'async': true,
    });
    final list = res['images'];
    if (list is List) {
      return list.map((e) => e.toString()).toList();
    }
    return [];
  }

  @override
  Future<List<Map<String, dynamic>>> fulfillAllFromFirst({
    required List<Map<String, dynamic>> products,
    String targetCity = '',
  }) async {
    final res = await postTask('/v1/ai/fulfill-all-from-first', {
      'products': products,
      'target_city': targetCity,
      'async': true,
    });
    final list = res['products'];
    if (list is List && list.isNotEmpty) {
      return list.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList();
    }
    return products;
  }

  @override
  Future<Map<String, dynamic>> generate20Variations({
    required Map<String, dynamic> baseItem,
    int count = 20,
    String targetCity = '',
  }) => postTask('/v1/ai/generate-20-variations', {
    'base_item': baseItem,
    'count': count,
    'target_city': targetCity,
    'async': true,
  });

  @override
  Future<Map<String, dynamic>> generateListingFromScratch({
    required String category,
    String keyword = '',
    String seedTitle = '',
    String seedDescription = '',
    String condition = 'New',
    String price = '',
    int titleCount = 15,
    int locationCount = 10,
    int count = 20,
    String imageFolder = '',
    String targetCity = '',
  }) => postTask('/v1/ai/generate-from-scratch', {
    'category': category,
    'keyword': keyword,
    'seed_title': seedTitle,
    'seed_description': seedDescription,
    'condition': condition,
    'price': price,
    'title_count': titleCount,
    'location_count': locationCount,
    'count': count,
    'image_folder': imageFolder,
    'target_city': targetCity,
    'async': true,
  });

  @override
  Future<Map<String, dynamic>> saveAccount(Map<String, dynamic> account) =>
      _post('/v1/accounts/save', account);

  @override
  Future<Map<String, dynamic>> openAccount(String id) =>
      _post('/v1/accounts/open', {'id': id});

  @override
  Future<Map<String, dynamic>> applyAccountSession(String id) =>
      _post('/v1/accounts/apply-session', {'id': id});

  @override
  Future<Map<String, dynamic>> deleteAccount(String id) =>
      _post('/v1/accounts/delete', {'id': id});

  @override
  Future<Map<String, dynamic>> duplicateAccount(String id) =>
      _post('/v1/accounts/duplicate', {'id': id});

  @override
  Future<Map<String, dynamic>> testAccountProxy(String id) =>
      _post('/v1/accounts/test-proxy', {'id': id});

  @override
  Future<Map<String, dynamic>> createAccountGroup(String name) =>
      _post('/v1/account-groups/create', {'name': name});

  @override
  Future<Map<String, dynamic>> saveCampaign(Map<String, dynamic> campaign) =>
      _post('/v1/campaigns/save', campaign);

  @override
  Future<Map<String, dynamic>> deleteCampaign(String id) =>
      _post('/v1/campaigns/delete', {'id': id});

  @override
  Future<Map<String, dynamic>> runCampaign(String id) =>
      _post('/v1/campaigns/run', {'id': id});

  @override
  Future<Map<String, dynamic>> saveSchedule(Map<String, dynamic> schedule) =>
      _post('/v1/schedules/save', schedule);

  @override
  Future<Map<String, dynamic>> deleteSchedule(String id) =>
      _post('/v1/schedules/delete', {'id': id});

  @override
  Future<Map<String, dynamic>> runScheduleNow(String id) =>
      _post('/v1/schedules/run-now', {'id': id});

  @override
  Future<Map<String, dynamic>> runTool(Map<String, dynamic> command) =>
      _post('/v1/tools/run', command);

  @override
  Future<Map<String, dynamic>> validateAutomation(
    Map<String, dynamic> command,
  ) => _post('/v1/automation/validate', command);

  @override
  Future<Map<String, dynamic>> loadDiagnostics() => _get('/v1/diagnostics');

  @override
  Future<List<String>> loadLogs() async {
    final payload = await _get('/v1/logs');
    return payload['lines'] is List
        ? List<String>.from(payload['lines'] as List)
        : const [];
  }

  @override
  Future<Map<String, dynamic>> signIn(String email, String password) =>
      _post('/v1/auth/sign-in', {'email': email, 'password': password});

  @override
  Future<Map<String, dynamic>> signUp(String name, String email, String password) =>
      _post('/v1/auth/sign-up', {'name': name, 'email': email, 'password': password});

  @override
  Future<Map<String, dynamic>> signInWithGoogle() => _post(
    '/v1/auth/sign-in-google',
    {},
    timeout: const Duration(seconds: 140),
  );

  @override
  Future<Map<String, dynamic>> signOut() => _post('/v1/auth/sign-out', {});

  @override
  Future<Map<String, dynamic>> savePlanSelection(
    String planId,
    String billingCycle,
  ) => _post('/v1/auth/select-plan', {
    'planId': planId,
    'billingCycle': billingCycle,
  });

  @override
  Future<Map<String, dynamic>> refreshAccountStatus() =>
      _post('/v1/auth/refresh-status', {});

  @override
  Future<List<PlanTierData>> loadPricingCatalogue() async {
    try {
      final payload = await _get('/v1/pricing/catalogue');
      final list = payload['plans'] as List? ?? const [];
      return list
          .whereType<Map>()
          .map((e) => PlanTierData.fromJson(Map<String, dynamic>.from(e)))
          .toList();
    } catch (_) {
      return const [];
    }
  }

  @override
  Future<Map<String, dynamic>> activateDemo({int hours = 24}) =>
      _post('/v1/auth/demo-activate', {'hours': hours});

  @override
  Future<Map<String, dynamic>> createBackup({String tag = 'manual'}) =>
      _post('/v1/backups/create', {'tag': tag});

  @override
  Future<Map<String, dynamic>> restoreBackup(String backupId) =>
      _post('/v1/backups/restore', {'backupId': backupId});

  @override
  Future<Map<String, dynamic>> openLogsFolder() =>
      _post('/v1/system/open-logs', {});

  @override
  Future<Map<String, dynamic>> loadDiagnosticSession() async {
    if (!kDiagnosticTester) {
      return {'session': {'active': false, 'enabled': false}};
    }
    return _get('/v1/diagnostics/session');
  }

  @override
  Future<void> logSemanticAction(
    String action, {
    String category = 'ui',
    Map<String, dynamic>? details,
  }) async {
    if (!kDiagnosticTester) return;
    try {
      await _post('/v1/diagnostics/log-event', {
        'category': category,
        'action': action,
        'details': details ?? {},
        'level': 'INFO',
      });
    } catch (_) {}
  }

  @override
  Future<Map<String, dynamic>> openTestReportFolder() async {
    if (!kDiagnosticTester) {
      return {'ok': false, 'disabled': true};
    }
    return _post('/v1/diagnostics/open-folder', {});
  }

  @override
  Future<Map<String, dynamic>> exportDiagnosticZip() async {
    if (!kDiagnosticTester) {
      return {'ok': false, 'disabled': true};
    }
    return _post('/v1/diagnostics/export-zip', {});
  }

  @override
  Future<Map<String, dynamic>> load30DayAnalytics() => _get('/v1/analytics/30days');

  @override
  Future<Map<String, dynamic>> testWebhooks({
    required String telegramToken,
    required String telegramChatId,
    required String discordUrl,
  }) => _post('/v1/settings/webhooks/test', {
    'telegram_bot_token': telegramToken,
    'telegram_chat_id': telegramChatId,
    'discord_webhook_url': discordUrl,
  });

  @override
  Future<Map<String, dynamic>> getFingerprint() => _get('/v1/antidetect/fingerprint');

  @override
  Future<Map<String, dynamic>> rotateFingerprint([String accountId = '']) =>
      _post('/v1/antidetect/rotate', {'account_id': accountId});

  @override
  Future<Map<String, dynamic>> importBulkCatalog(String rawData) =>
      _post('/v1/catalog/import', {'raw_data': rawData});

  @override
  Future<Map<String, dynamic>> loadAutoReplySnapshot([String? accountId]) {
    final query = accountId != null && accountId.isNotEmpty ? '?account_id=$accountId' : '';
    return _get('/v1/auto-reply/snapshot$query');
  }

  @override
  Future<Map<String, dynamic>> startAutoReply([List<String>? targetAccounts]) =>
      _post('/v1/auto-reply/start', {'target_accounts': targetAccounts});

  @override
  Future<Map<String, dynamic>> stopAutoReply() =>
      _post('/v1/auto-reply/stop', {});

  @override
  Future<Map<String, dynamic>> saveAutoReplySettings(Map<String, dynamic> settings) =>
      _post('/v1/auto-reply/settings/save', settings);

  @override
  Future<Map<String, dynamic>> saveAccountBusinessProfile(Map<String, dynamic> profile) =>
      _post('/v1/auto-reply/profile/save', profile);

  @override
  Future<Map<String, dynamic>> updateLead({required String leadId, String? stage, String? notes}) =>
      _post('/v1/auto-reply/lead/update', {'lead_id': leadId, 'stage': stage, 'notes': notes});

  @override
  Future<Map<String, dynamic>> updateConversation({required String threadId, String? draft, String? state}) =>
      _post('/v1/auto-reply/conversation/action', {'thread_id': threadId, 'draft': draft, 'state': state});

  @override
  Future<Map<String, dynamic>> clearAutoReplyHistory() =>
      _post('/v1/auto-reply/history/clear', {});

  @override
  Future<Map<String, dynamic>> testAutoReplyVoice({String? voice, String? text, String? apiKey, String? model}) {
    final body = <String, dynamic>{};
    if (voice != null) body['voice'] = voice;
    if (text != null) body['text'] = text;
    if (apiKey != null) body['apiKey'] = apiKey;
    if (model != null) body['model'] = model;
    return _post('/v1/auto-reply/test-voice', body);
  }

  @override
  Future<Map<String, dynamic>> testRentalVoice({
    String? voiceId,
    String? text,
    String? intent,
    String? price,
    String? location,
    String? apiKey,
    String? engine,
  }) {
    final body = <String, dynamic>{};
    if (voiceId != null) body['voice_id'] = voiceId;
    if (text != null) body['text'] = text;
    if (intent != null) body['intent'] = intent;
    if (price != null) body['price'] = price;
    if (location != null) body['location'] = location;
    if (apiKey != null) body['apiKey'] = apiKey;
    if (engine != null) body['engine'] = engine;
    return _post('/v1/auto-reply/rental-voice/test', body);
  }

  @override
  Future<Map<String, dynamic>> getRentalVoiceScript({
    String? buyerName,
    String? inquiryText,
    String? price,
    String? location,
    String? intent,
    bool? isUrdu,
  }) {
    final body = <String, dynamic>{};
    if (buyerName != null) body['buyer_name'] = buyerName;
    if (inquiryText != null) body['inquiry_text'] = inquiryText;
    if (price != null) body['price'] = price;
    if (location != null) body['location'] = location;
    if (intent != null) body['intent'] = intent;
    if (isUrdu != null) body['is_urdu'] = isUrdu;
    return _post('/v1/auto-reply/rental-voice/script', body);
  }

  @override
  Future<Map<String, dynamic>> testAutoReplyModel({required String model, String? apiKey}) {
    final body = <String, dynamic>{'model': model};
    if (apiKey != null) body['apiKey'] = apiKey;
    return _post('/v1/auto-reply/test-model', body);
  }

  @override
  Future<Map<String, dynamic>> generateImageVariations({
    required String sourceImage,
    int count = 20,
    String? outputDir,
  }) => postTask('/v1/tools/image-variations', {
    'source_image': sourceImage,
    'count': count,
    'output_dir': outputDir,
    'async': true,
  });

  @override
  Future<Map<String, dynamic>> scanDuplicateImages(String folderPath) =>
      postTask('/v1/tools/duplicate-scan', {'folder': folderPath, 'async': true});

  @override
  Future<Map<String, dynamic>> spinSpintax({required String template, int count = 10}) =>
      _post('/v1/tools/spintax-spin', {'template': template, 'count': count});

  @override
  Future<Map<String, dynamic>> generateFancyFonts(String text) =>
      _post('/v1/tools/fancy-fonts', {'text': text});

  @override
  Future<Map<String, dynamic>> testProxiesList(List<String> proxies) =>
      postTask('/v1/tools/proxy-test', {'proxies': proxies, 'async': true});

  @override
  Future<Map<String, dynamic>> scoreListingContent(Map<String, dynamic> listing) =>
      _post('/v1/tools/score-listing', listing);

  @override
  Future<List<Map<String, dynamic>>> getLocationCountries() async {
    final res = await _get('/v1/location/countries');
    final list = res['countries'];
    if (list is List) {
      return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
    }
    return [];
  }

  @override
  Future<List<Map<String, dynamic>>> getLocationStates({String country = 'US'}) async {
    final res = await _get('/v1/location/states?country=$country');
    final list = res['states'];
    if (list is List) {
      return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
    }
    return [];
  }

  @override
  Future<List<Map<String, dynamic>>> getLocationCities({
    required String state,
    int? limit,
    int offset = 0,
  }) async {
    final limitParam = limit != null ? '&limit=$limit' : '';
    final res = await _get('/v1/location/cities?state=$state$limitParam&offset=$offset');
    final list = res['cities'];
    if (list is List) {
      return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
    }
    return [];
  }

  @override
  Future<List<Map<String, dynamic>>> searchLocationCities({
    required String state,
    required String query,
    int limit = 50,
  }) async {
    final encodedQ = Uri.encodeComponent(query);
    final res = await _get('/v1/location/search?state=$state&query=$encodedQ&limit=$limit');
    final list = res['cities'];
    if (list is List) {
      return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
    }
    return [];
  }

  @override
  Future<Map<String, dynamic>> getLocationPreflight({
    String country = 'US',
    String state = 'TX',
    String mode = 'STRUCTURED',
    String targeting = 'AUTOMATIC',
    List<String>? selectedCityIds,
    String custom = '',
  }) async {
    final selParam = selectedCityIds != null && selectedCityIds.isNotEmpty
        ? selectedCityIds.map((id) => '&selected_city_ids=${Uri.encodeComponent(id)}').join()
        : '';
    final customParam = custom.isNotEmpty ? '&custom=${Uri.encodeComponent(custom)}' : '';
    final res = await _get(
      '/v1/location/preflight?country=$country&state=$state&mode=$mode&targeting=$targeting$selParam$customParam',
    );
    return (res['summary'] as Map<String, dynamic>?) ?? {};
  }

  @override
  Future<Map<String, dynamic>> saveCampaignLocationSettings(
    Map<String, dynamic> settings,
  ) => _post('/v1/campaigns/location-settings', settings);

  @override
  Future<Map<String, dynamic>?> getCampaignLocationSettings(String campaignId) async {
    final res = await _get('/v1/campaigns/location-settings?campaign_id=$campaignId');
    return res['settings'] as Map<String, dynamic>?;
  }

  @override
  Future<Map<String, dynamic>> getSmsSettings() => _get('/v1/sms/settings');

  @override
  Future<Map<String, dynamic>> saveSmsSettings(Map<String, dynamic> settings) =>
      _post('/v1/sms/settings', settings);

  @override
  Future<Map<String, dynamic>> testSmsConnection({String? apiKey, String? provider}) =>
      _post('/v1/sms/test', {
        'apiKey': ?apiKey,
        'provider': ?provider,
      });

  @override
  Future<Map<String, dynamic>> orderSmsNumber({String service = 'fb', String country = 'US'}) =>
      _post('/v1/sms/order', {
        'service': service,
        'country': country,
      });

  @override
  Future<Map<String, dynamic>> checkSmsCode({required String orderId}) =>
      _post('/v1/sms/check', {
        'order_id': orderId,
      });

  @override
  Future<Map<String, dynamic>> cancelSmsOrder({required String orderId}) =>
      _post('/v1/sms/cancel', {
        'order_id': orderId,
      });

  @override
  Future<Map<String, dynamic>> finishSmsOrder({required String orderId}) =>
      _post('/v1/sms/finish', {
        'order_id': orderId,
      });

  @override
  Future<Map<String, dynamic>> triggerInstantRenew() =>
      _post('/v1/automation/instant-renew', const {});

  @override
  Future<Map<String, dynamic>> openCookieExtensionFolder() =>
      _post('/v1/utils/open-cookie-extension-folder', const {});

  @override
  Future<Map<String, dynamic>> getAutoClickerStatus() => _get('/v1/tools/autoclicker/status');

  @override
  Future<Map<String, dynamic>> getCursorPos() => _get('/v1/tools/autoclicker/cursor');

  @override
  Future<Map<String, dynamic>> startAutoClicker({
    String mode = 'cursor',
    String action = 'left',
    int intervalMs = 100,
    bool jitterEnabled = true,
    int jitterPercent = 15,
    int pixelJitterPx = 2,
    int repeatCount = 0,
    List<Map<String, dynamic>>? targets,
  }) =>
      _post('/v1/tools/autoclicker/start', {
        'mode': mode,
        'action': action,
        'interval_ms': intervalMs,
        'jitter_enabled': jitterEnabled,
        'jitter_percent': jitterPercent,
        'pixel_jitter_px': pixelJitterPx,
        'repeat_count': repeatCount,
        'targets': targets ?? [],
      });

  @override
  Future<Map<String, dynamic>> stopAutoClicker() =>
      _post('/v1/tools/autoclicker/stop', const {});

  @override
  Future<Map<String, dynamic>> toggleAutoClicker({
    String mode = 'cursor',
    String action = 'left',
    int intervalMs = 100,
    bool jitterEnabled = true,
    int jitterPercent = 15,
    int pixelJitterPx = 2,
    int repeatCount = 0,
    List<Map<String, dynamic>>? targets,
  }) =>
      _post('/v1/tools/autoclicker/toggle', {
        'mode': mode,
        'action': action,
        'interval_ms': intervalMs,
        'jitter_enabled': jitterEnabled,
        'jitter_percent': jitterPercent,
        'pixel_jitter_px': pixelJitterPx,
        'repeat_count': repeatCount,
        'targets': targets ?? [],
      });

  @override
  Future<Map<String, dynamic>> getAccountCreationStatus() =>
      _get('/v1/accounts/auto-create/status');

  @override
  Future<Map<String, dynamic>> previewIdentity({
    String locale = 'US',
    String gender = 'random',
  }) =>
      _get('/v1/accounts/auto-create/preview-identity?locale=$locale&gender=$gender');

  @override
  Future<Map<String, dynamic>> startAccountCreation({
    String locale = 'US',
    String gender = 'random',
    String proxy = '',
    bool headless = false,
    String groupName = 'Auto-Created',
    String? customPassword,
  }) =>
      _post('/v1/accounts/auto-create/start', {
        'locale': locale,
        'gender': gender,
        'proxy': proxy,
        'headless': headless,
        'group_name': groupName,
        'custom_password': ?customPassword,
      });

  @override
  Future<Map<String, dynamic>> stopAccountCreation() =>
      _post('/v1/accounts/auto-create/stop', const {});

  Future<void> _healthCheck() async {
    final health = await _get('/health');
    if (health['ok'] != true || health['readOnly'] != true) {
      throw StateError('Invalid Python bridge health response.');
    }
  }

  Future<Map<String, dynamic>> _get(String path) async {
    final base = _baseUri, token = _token;
    if (base == null || token == null) {
      throw StateError('Python backend is not connected.');
    }
    var nonRetryable = false;
    for (var attempt = 0; attempt < 2; attempt++) {
      final client = HttpClient()..connectionTimeout = const Duration(seconds: 5);
      try {
        final request = await client.getUrl(base.resolve(path));
        request.persistentConnection = false;
        request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $token');
        request.headers.set(HttpHeaders.acceptHeader, 'application/json');
        request.headers.set(HttpHeaders.connectionHeader, 'close');
        final response = await request.close().timeout(_getTimeout);
        // The Python sidecar's `BaseHTTPRequestHandler` buffers the body in
        // `wfile`; if the handler hangs in upstream Firebase / Google calls
        // the response stream never flushes and the body read would block
        // forever. Bound the read so the spinner cannot get stuck.
        final body = await utf8.decoder.bind(response).join().timeout(_getBodyTimeout);
        if (response.statusCode != HttpStatus.ok) {
          String? detail;
          try {
            final decodedErr = jsonDecode(body);
            if (decodedErr is Map) {
              final raw = decodedErr['message'] ?? decodedErr['error'];
              if (raw != null && raw.toString().trim().isNotEmpty) {
                detail = raw.toString().trim();
              }
            }
          } catch (_) {}
          if (response.statusCode >= 400 && response.statusCode < 500) {
            nonRetryable = true;
          }
          final errMsg = detail != null
              ? 'Backend returned ${response.statusCode}: $detail'
              : 'Backend returned ${response.statusCode}.';
          throw HttpException(errMsg, uri: base.resolve(path));
        }
        final decoded = jsonDecode(body);
        if (decoded is! Map) {
          throw const FormatException('Backend response was not an object.');
        }
        return Map<String, dynamic>.from(decoded);
      } on SocketException catch (_) {
        if (attempt == 1) rethrow;
        await Future<void>.delayed(const Duration(milliseconds: 150));
      } on HttpException catch (_) {
        if (attempt == 1 || nonRetryable) rethrow;
        await Future<void>.delayed(const Duration(milliseconds: 150));
      } on TimeoutException catch (_) {
        throw StateError('Python backend request to $path timed out.');
      } finally {
        client.close(force: true);
      }
    }
    throw StateError('Failed to communicate with Python backend.');
  }

  @override
  Future<Map<String, dynamic>> get(String path) => _get(path);

  @override
  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> body) =>
      path == '/v1/video/generate'
          ? _post(path, body, timeout: const Duration(minutes: 6), retry: false)
          : _post(path, body);

  @override
  Future<bool> saveEulaConsent({required bool eulaAccepted, required bool telemetryOptIn}) async {
    try {
      final res = await _post('/v1/telemetry/eula-consent', {
        'eulaAccepted': eulaAccepted,
        'telemetryOptIn': telemetryOptIn,
      });
      return res['ok'] == true;
    } catch (_) {
      return false;
    }
  }

  @override
  Future<void> recordCrash({required String errorMessage, required String stackTrace, Map<String, dynamic>? context}) async {
    try {
      await _post('/v1/telemetry/crash', {
        'errorMessage': errorMessage,
        'stackTrace': stackTrace,
        'context': context ?? const {},
      });
    } catch (_) {}
  }

  Future<Map<String, dynamic>> _post(
    String path,
    Map<String, dynamic> payload, {
    Duration timeout = const Duration(seconds: 25),
    bool retry = false,
  }) async {
    final base = _baseUri, token = _token;
    if (base == null || token == null) {
      throw StateError('Python backend is not connected.');
    }
    final maxAttempts = retry ? 2 : 1;
    final bodyTimeout = timeout > const Duration(seconds: 12)
        ? timeout
        : const Duration(seconds: 12);
    for (var attempt = 0; attempt < maxAttempts; attempt++) {
      final client = HttpClient()..connectionTimeout = const Duration(seconds: 5);
      try {
        final request = await client.postUrl(base.resolve(path));
        request.persistentConnection = false;
        request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $token');
        request.headers.set(HttpHeaders.connectionHeader, 'close');
        request.headers.contentType = ContentType.json;
        final bodyBytes = utf8.encode(jsonEncode(payload));
        request.headers.set(HttpHeaders.contentLengthHeader, bodyBytes.length.toString());
        request.add(bodyBytes);
        final response = await request.close().timeout(timeout);
        // Bound the body read proportionally so long-running POST calls do not
        // abort early at 12s while still failing cleanly on a stuck pipe.
        final body = await utf8.decoder.bind(response).join().timeout(bodyTimeout);
        dynamic decoded;
        try {
          decoded = jsonDecode(body);
        } on FormatException {
          if (response.statusCode >= 400) {
            throw HttpException(
              'Backend returned ${response.statusCode}.',
              uri: base.resolve(path),
            );
          }
          rethrow;
        }
        // Return decoded JSON regardless of HTTP status; Flutter inspects 'code' and 'message'.
        if (decoded is! Map) {
          throw const FormatException('Backend response was not an object.');
        }
        return Map<String, dynamic>.from(decoded);
      } on SocketException catch (_) {
        if (!retry || attempt == maxAttempts - 1) rethrow;
        await Future<void>.delayed(const Duration(milliseconds: 150));
      } on HttpException catch (_) {
        if (!retry || attempt == maxAttempts - 1) rethrow;
        await Future<void>.delayed(const Duration(milliseconds: 150));
      } on TimeoutException catch (_) {
        throw StateError(
          'Python backend request to $path timed out. Please retry.',
        );
      } finally {
        client.close(force: true);
      }
    }
    throw StateError('Failed to communicate with Python backend.');
  }

  /// Subscribes to the live automation SSE stream. The stream emits an
  /// `AutomationEvent` for every controller change; when the connection drops,
  /// callers can simply restart the subscription. The base HTTP polling path
  /// remains the source of truth for the rest of the snapshot.
  ///
  /// Returns null when the backend is not running (e.g. still starting up).
  Future<Stream<AutomationEvent>?> automationEventStream() async {
    if (!connected) {
      await start();
    }
    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 5)
      ..idleTimeout = const Duration(minutes: 1);
    try {
      final request = await client.getUrl(
        _baseUri!.replace(path: '/v1/automation/stream'),
      );
      request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $_token');
      request.headers.set(HttpHeaders.acceptHeader, 'text/event-stream');
      request.headers.set(HttpHeaders.cacheControlHeader, 'no-store');
      final response = await request.close().timeout(const Duration(seconds: 8));
      if (response.statusCode != HttpStatus.ok) {
        client.close(force: true);
        return null;
      }

      late final StreamController<AutomationEvent> outController;
      StreamSubscription<_SsePartialEvent>? upstreamSub;
      var closed = false;

      void cleanup() {
        if (!closed) {
          closed = true;
          client.close(force: true);
        }
      }

      outController = StreamController<AutomationEvent>(
        onListen: () {
          upstreamSub = response
              .transform(utf8.decoder)
              .transform(const LineSplitter())
              .transform(const _SseToEvent())
              .listen(
                (evt) {
                  if (evt.event == null || evt.data.trim().isEmpty) return;
                  try {
                    final parsed = jsonDecode(evt.data);
                    if (parsed is Map) {
                      outController.add(
                        AutomationEvent(
                          event: evt.event!,
                          data: Map<String, dynamic>.from(parsed),
                        ),
                      );
                    }
                  } catch (_) {
                    // Ignore malformed or partial keep-alive SSE payloads.
                  }
                },
                onError: (Object error, StackTrace stackTrace) {
                  if (!outController.isClosed) {
                    outController.addError(error, stackTrace);
                  }
                  cleanup();
                },
                onDone: () {
                  cleanup();
                  if (!outController.isClosed) {
                    outController.close();
                  }
                },
                cancelOnError: true,
              );
        },
        onCancel: () async {
          await upstreamSub?.cancel();
          cleanup();
        },
      );
      return outController.stream;
    } catch (_) {
      client.close(force: true);
      return null;
    }
  }

  @override
  Future<void> close() async {
    final base = _baseUri, token = _token;
    _baseUri = null;
    if (base != null && token != null && _process != null) {
      final client = HttpClient()
        ..connectionTimeout = const Duration(seconds: 1);
      try {
        final request = await client.postUrl(base.replace(path: '/shutdown'));
        request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $token');
        await request.close().timeout(const Duration(seconds: 2));
      } catch (_) {
        _process?.kill();
      } finally {
        client.close(force: true);
      }
    }
    _process = null;
  }

  Directory? _findProjectRoot() {
    final configured = Platform.environment['LASHARY_PROJECT_ROOT'];
    if (configured != null && configured.isNotEmpty) {
      final root = Directory(configured);
      if (_isProjectRoot(root)) return root;
    }
    final startingPoints = <Directory>[
      Directory.current.absolute,
      File(Platform.resolvedExecutable).parent.absolute,
    ];
    final visited = <String>{};
    for (final start in startingPoints) {
      var current = start;
      for (var depth = 0; depth < 12; depth++) {
        final normalized = current.path.toLowerCase();
        if (visited.add(normalized) && _isProjectRoot(current)) return current;
        final parent = current.parent;
        if (parent.path == current.path) break;
        current = parent;
      }
    }
    return null;
  }

  File? _findBundledBackend() {
    final executableDirectory = File(Platform.resolvedExecutable).parent;
    final configured = Platform.environment['LASHARY_BACKEND_EXE'];
    final candidates = <File>[
      if (configured?.isNotEmpty == true) File(configured!),
      File(
        '${executableDirectory.path}${Platform.pathSeparator}backend'
        '${Platform.pathSeparator}Lashary.Backend.exe',
      ),
      File(
        '${executableDirectory.path}${Platform.pathSeparator}Lashary.Backend.exe',
      ),
    ];
    for (final candidate in candidates) {
      if (candidate.existsSync()) return candidate.absolute;
    }
    return null;
  }

  bool _isProjectRoot(Directory directory) => File(
    '${directory.path}${Platform.pathSeparator}src${Platform.pathSeparator}fbmarketsuite${Platform.pathSeparator}main.py',
  ).existsSync();
  String _secureToken() => List<int>.generate(
    32,
    (_) => Random.secure().nextInt(256),
  ).map((value) => value.toRadixString(16).padLeft(2, '0')).join();
  String _safeError(String value) {
    var text = value.replaceAll(
      RegExp(
        r'(password|token|cookie|secret)\s*[:=]\s*\S+',
        caseSensitive: false,
      ),
      r'$1=[redacted]',
    );
    if (text.length > 180) text = text.substring(0, 180);
    return text;
  }
}

/// A single Server-Sent Event parsed from `/v1/automation/stream`.
class AutomationEvent {
  const AutomationEvent({required this.event, required this.data});
  final String event;
  final Map<String, dynamic> data;
}

/// Transforms a stream of raw text lines into discrete [AutomationEvent]s.
///
/// The Server-Sent Events protocol emits an `event:` line, an optional
/// `data:` line, and a blank-line terminator; this parser buffers the lines
/// until the terminator is observed and then yields a structured event.
class _SseToEvent
    extends StreamTransformerBase<String, _SsePartialEvent> {
  const _SseToEvent();

  @override
  Stream<_SsePartialEvent> bind(Stream<String> stream) {
    final controller = StreamController<_SsePartialEvent>();
    String pendingEvent = 'message';
    final buffer = StringBuffer();
    StreamSubscription<String>? sub;
    sub = stream.listen(
      (line) {
        if (line.startsWith('event:')) {
          pendingEvent = line.substring(6).trim();
        } else if (line.startsWith('data:')) {
          buffer
            ..write(line.substring(5).trimLeft())
            ..write('\n');
        } else if (line.isEmpty && buffer.isNotEmpty) {
          final data = buffer.toString().trimRight();
          controller.add(_SsePartialEvent(pendingEvent, data));
          buffer.clear();
          pendingEvent = 'message';
        }
      },
      onError: controller.addError,
      onDone: () {
        if (buffer.isNotEmpty) {
          controller.add(_SsePartialEvent(pendingEvent, buffer.toString().trimRight()));
        }
        controller.close();
      },
      cancelOnError: false,
    );
    controller.onCancel = () async {
      await sub?.cancel();
    };
    return controller.stream;
  }
}

class _SsePartialEvent {
  const _SsePartialEvent(this.event, this.data);
  final String? event;
  final String data;
}
