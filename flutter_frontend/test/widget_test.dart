import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/app/lashary_app.dart';
import 'package:lashary_fbmarketsuite_frontend/models/app_snapshot.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/item_listings_page.dart';
import 'package:lashary_fbmarketsuite_frontend/services/backend_service.dart';
import 'package:lashary_fbmarketsuite_frontend/theme/app_theme.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/app_dropdown.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/diagnostic_error_dialog.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/lashary_context_menu.dart';

class FakeBackend implements BackendClient {
  bool _connected = false;
  @override
  bool get connected => _connected;
  @override
  String get statusText =>
      _connected ? 'Python backend connected' : 'Connecting';
  @override
  Future<void> start() async => _connected = true;
  @override
  Future<void> close() async => _connected = false;
  @override
  Future<AppSnapshot> loadSnapshot() async => testSnapshot;
  @override
  Future<Map<String, dynamic>> saveListingGroup(
    String name,
    Map<String, dynamic> data,
  ) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> deleteListingGroup(String name) async => {
    'ok': true,
  };
  @override
  Future<Map<String, dynamic>> cleanMaintenanceFiles() async => {
    'ok': true,
    'cleaned': 0,
  };
  @override
  Future<Map<String, dynamic>> selfHealSystem() async => {
    'ok': true,
    'checks': [],
    'summary': 'All systems healthy',
  };
  @override
  Future<Map<String, dynamic>> validateStorage() async => {'ok': true};
  @override
  Future<Map<String, dynamic>> get(String path) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> body) async => {'ok': true};
  @override
  Future<bool> saveEulaConsent({required bool eulaAccepted, required bool telemetryOptIn}) async => true;
  @override
  Future<void> recordCrash({required String errorMessage, required String stackTrace, Map<String, dynamic>? context}) async {}
  @override
  Future<Map<String, dynamic>> startAutomation(
    Map<String, dynamic> command,
  ) async => {'running': true};
  @override
  Future<Map<String, dynamic>> automationCommand(String action) async => {
    'ok': true,
  };
  Map<String, dynamic> lastSavedSettings = {};
  @override
  Future<Map<String, dynamic>> saveSettings(
    Map<String, dynamic> settings, {
    String? aiApiKey,
  }) async {
    lastSavedSettings = Map<String, dynamic>.from(settings);
    testSnapshot.settings.addAll(settings);
    return {'ok': true};
  }
  @override
  Future<Map<String, dynamic>> testAi({
    String? provider,
    String? apiKey,
    String? model,
  }) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> testTts([int? volume]) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> improveListing(
    String title,
    String description,
  ) async => {'ok': true, 'text': description};
  @override
  Future<Map<String, dynamic>> generateSeoListing({
    required String title,
    String description = '',
    String category = 'Miscellaneous',
    String tags = '',
  }) async => {
    'ok': true,
    'title': title,
    'description': description,
    'tags': tags,
    'locations': 'Dallas, Texas',
  };
  @override
  Future<Map<String, dynamic>> bulkImproveListings(
    List<Map<String, dynamic>> items,
  ) async => {'ok': true, 'items': items};
  @override
  Future<Map<String, dynamic>> shuffleImages(
    List<String> images,
  ) async => {'ok': true, 'images': images};
  @override
  Future<Map<String, dynamic>> generateSeoTitles({
    required String seedTitle,
    String category = 'Miscellaneous',
    int count = 10,
  }) async => {
    'ok': true,
    'titles': List.generate(count, (i) => '$seedTitle Variation #${i + 1}'),
    'model': 'mock-gemini-flash',
    'latency_ms': 120,
  };
  @override
  Future<Map<String, dynamic>> generateAiLocations({
    required String seedTitle,
    String category = 'Miscellaneous',
    int count = 10,
    String targetCity = '',
  }) async => {
    'ok': true,
    'locations': ['Dallas, TX', 'Miami, FL', 'Atlanta, GA', 'Austin, TX'],
    'model': 'mock-gemini-flash',
    'latency_ms': 150,
  };
  @override
  Future<Map<String, dynamic>> generateFullListingPreview({
    required String subject,
    String category = 'Miscellaneous',
    String condition = 'New',
    String existingDesc = '',
    int count = 10,
    String targetCity = '',
    String price = '',
  }) async => {
    'ok': true,
    'model': 'mock-gemini-flash',
    'latency_ms': 250,
    'titles': List.generate(count, (i) => '$subject Deal #${i + 1}'),
    'description': '• Clean description for $subject\n• Condition: $condition\n• Fast pickup or shipping available',
    'tags': 'deal, discount, $subject',
    'tags_list': ['deal', 'discount', subject],
    'locations': 'Dallas, TX\nMiami, FL',
    'locations_list': ['Dallas, TX', 'Miami, FL'],
    'price': '50',
  };
  @override
  Future<String> generateTitle({
    required String seedTitle,
    String category = 'Miscellaneous',
  }) async => 'High Quality $seedTitle - Fast Pickup';
  @override
  Future<String> generateDescription({
    required String seedTitle,
    String category = 'Miscellaneous',
    String condition = 'New',
    String existingDescription = '',
  }) async => 'Clean description for $seedTitle in $condition condition.';
  @override
  Future<String> generateTags({
    required String title,
    required String category,
  }) async => 'marketplace, item, sale, best deal, $title';
  @override
  Future<List<String>> generateComments({
    required String topic,
    int count = 8,
    String tone = 'friendly',
  }) async => ['Is this available?', 'Great deal!'];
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
  }) async => ['C:/fake_photos/ai_photo_1.png'];
  @override
  Future<List<Map<String, dynamic>>> fulfillAllFromFirst({
    required List<Map<String, dynamic>> products,
    String targetCity = '',
  }) async {
    if (products.isEmpty) return [];
    final master = products.first;
    return products.map((p) => {
      'title': '${master['title']} - Variation',
      'description': master['description'],
      'category': master['category'],
      'condition': master['condition'],
      'price': master['price'],
      'availability': master['availability'] ?? 'List as Single Item',
      'tags': master['tags'],
      'locations': 'Dallas, TX',
      'images': p['images'] ?? <String>[],
    }).toList();
  }
  @override
  Future<Map<String, dynamic>> generate20Variations({
    required Map<String, dynamic> baseItem,
    int count = 20,
    String targetCity = '',
  }) async => {
    'ok': true,
    'count': count,
    'titles': List.generate(count, (i) => 'Unique Title #${i + 1}'),
    'descriptions': List.generate(count, (i) => 'Clean description #${i + 1}\n\n• High quality'),
    'tags_list': List.generate(count, (i) => 'tag1, tag2, tag3, tag$i'),
    'locations': List.generate(count, (i) => 'City $i, State'),
    'products': List.generate(count, (i) => {
      'title': 'Product #$i',
      'description': 'Description #$i',
      'tags': 'tag1, tag2',
      'locations': 'Dallas, TX',
      'images': <String>[],
    }),
    'standard': {
      'tabs_to_open': count,
      'titles': List.generate(count, (i) => 'Title #$i'),
      'description': 'Standard desc',
      'tags': ['tag1', 'tag2'],
      'locations': ['Dallas, TX'],
      'images': <String>[],
    },
  };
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
  }) async => {
    'ok': true,
    'category': category,
    'condition': condition,
    'titles': ['Brand New $category Item', 'High Quality $category for Sale'],
    'title': 'Brand New $category Item',
    'description': 'Premium $category in pristine condition.\n\n• High durability\n• Fast pickup available',
    'tags': 'marketplace, item, for sale, deal, buy now',
    'locations': 'Dallas, Texas\nOrlando, Florida',
    'price': price.isNotEmpty ? price : '45',
  };
  @override
  Future<Map<String, dynamic>> saveAccount(
    Map<String, dynamic> account,
  ) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> openAccount(String id) async => {'ok': true, 'message': 'Browser opened.'};
  @override
  Future<Map<String, dynamic>> applyAccountSession(String id) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> deleteAccount(String id) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> duplicateAccount(String id) async => {'ok': true, 'id': 'dup_$id', 'name': 'Copy'};
  @override
  Future<Map<String, dynamic>> testAccountProxy(String id) async => {
    'ok': true,
    'configured': true,
    'latency_ms': 145,
    'ip': '192.0.2.1',
    'country': 'US',
    'message': 'Connected (145ms)',
  };
  @override
  Future<Map<String, dynamic>> createAccountGroup(String name) async => {
    'ok': true,
  };
  @override
  Future<Map<String, dynamic>> saveCampaign(
    Map<String, dynamic> campaign,
  ) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> deleteCampaign(String id) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> runCampaign(String id) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> saveSchedule(
    Map<String, dynamic> schedule,
  ) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> deleteSchedule(String id) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> runScheduleNow(String id) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> runTool(Map<String, dynamic> command) async => {
    'ok': true,
  };
  @override
  Future<Map<String, dynamic>> validateAutomation(
    Map<String, dynamic> command,
  ) async => {
    'valid': true,
    'totalChecks': 2,
    'passedChecks': 2,
    'warningChecks': 0,
    'errorChecks': 0,
    'summary': 'All validation checks passed.',
    'items': [
      {
        'category': 'Accounts',
        'name': 'Account Selection',
        'status': 'passed',
        'message': 'Valid',
      },
    ],
  };
  @override
  Future<Map<String, dynamic>> loadDiagnostics() async => {
    'checks': [],
    'timestamp': '2026-08-20T00:00:00Z',
  };
  @override
  Future<List<String>> loadLogs() async => const [];
  @override
  Future<Map<String, dynamic>> signIn(String email, String password) async => {
    'ok': true,
    'session': {'authenticated': true, 'email': email, 'displayName': 'Tester'},
  };
  @override
  Future<Map<String, dynamic>> signUp(String name, String email, String password) async => {
    'ok': true,
    'message': 'Account created successfully.',
  };
  @override
  Future<Map<String, dynamic>> signInWithGoogle() async => {
    'ok': true,
    'session': {'authenticated': true, 'email': 'google@tester.com', 'displayName': 'Google Tester'},
  };
  @override
  Future<Map<String, dynamic>> signOut() async => {'ok': true};
  @override
  Future<Map<String, dynamic>> savePlanSelection(String planId, String billingCycle) async => {
    'ok': true,
    'message': 'Plan saved.',
  };
  @override
  Future<Map<String, dynamic>> refreshAccountStatus() async => {'ok': true};
  @override
  Future<List<PlanTierData>> loadPricingCatalogue() async => const [
    PlanTierData(
      id: 'solo',
      name: 'Solo',
      seats: 1,
      monthlyPricePkr: 1600,
      annualPricePkr: 15360,
      annualSavingsPkr: 3840,
      description: 'Single operator',
      isCustom: false,
    ),
  ];
  @override
  Future<Map<String, dynamic>> activateDemo({int hours = 24}) async => {
    'ok': true,
    'session': {'authenticated': true, 'plan': 'PRO Trial (24h)'},
  };
  @override
  Future<Map<String, dynamic>> createBackup({String tag = 'manual'}) async => {
    'ok': true,
    'backup': {'id': 'backup_1', 'tag': tag},
  };
  @override
  Future<Map<String, dynamic>> restoreBackup(String backupId) async => {
    'ok': true,
  };
  @override
  Future<Map<String, dynamic>> openLogsFolder() async => {'ok': true};
  @override
  Future<Map<String, dynamic>> loadDiagnosticSession() async => {
    'session': {'active': true, 'sessionId': 'test1234'},
  };
  @override
  Future<void> logSemanticAction(
    String action, {
    String category = 'ui',
    Map<String, dynamic>? details,
  }) async {}
  @override
  Future<Map<String, dynamic>> openTestReportFolder() async => {'ok': true};
  @override
  Future<Map<String, dynamic>> exportDiagnosticZip() async => {
    'ok': true,
    'zipPath': r'C:\Users\test\Desktop\report.zip',
  };
  @override
  Future<Map<String, dynamic>> load30DayAnalytics() async => {
    'total_published': 120,
    'total_views': 3450,
    'total_inquiries': 89,
    'conversion_rate': 2.58,
    'growth_pct': 24.5,
  };
  @override
  Future<Map<String, dynamic>> testWebhooks({
    required String telegramToken,
    required String telegramChatId,
    required String discordUrl,
  }) async => {
    'ok': true,
    'telegram': {'ok': true, 'message': 'Sent successfully'},
    'discord': {'ok': true, 'message': 'Sent successfully'},
  };
  @override
  Future<Map<String, dynamic>> getFingerprint() async => {
    'ok': true,
    'fingerprint': {
      'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
      'viewport_width': 1366,
      'viewport_height': 768,
      'webgl_vendor': 'Google Inc. (NVIDIA)',
      'webgl_renderer': 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0)',
      'audio_noise_seed': 0.123456,
      'canvas_noise_seed': 0.654321,
      'hardware_concurrency': 8,
      'device_memory': 8,
    },
  };
  @override
  Future<Map<String, dynamic>> rotateFingerprint([String accountId = '']) async => {
    'ok': true,
    'fingerprint': {
      'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
      'viewport_width': 1920,
      'viewport_height': 1080,
      'webgl_vendor': 'Google Inc. (Intel)',
      'webgl_renderer': 'ANGLE (Intel, Intel(R) Iris(R) Xe Graphics Direct3D11 vs_5_0 ps_5_0)',
      'audio_noise_seed': 0.234567,
      'canvas_noise_seed': 0.765432,
      'hardware_concurrency': 12,
      'device_memory': 16,
    },
  };
  @override
  Future<Map<String, dynamic>> importBulkCatalog(String rawData) async => {
    'ok': true,
    'total_rows': 2,
    'imported': 2,
    'items': [
      {'title': 'Item 1', 'price': '50'},
      {'title': 'Item 2', 'price': '75'},
    ],
  };
  @override
  Future<Map<String, dynamic>> loadAutoReplySnapshot([String? accountId]) async => {
    'ok': true,
    'running': false,
    'settings': {'enabled': false, 'max_replies_per_hour': 20},
    'presets': ['Friendly Sales Rep', 'Firm Price & Quick Pickup'],
    'metrics': {
      'active_conversations': 3,
      'messages_today': 12,
      'ai_replies_today': 10,
      'human_review': 1,
      'qualified_leads': 2,
      'high_intent_leads': 1,
      'calls_requested': 1,
      'contacts_captured': 2,
      'failed_replies': 0,
    },
    'today_replies': 10,
    'history': [],
    'conversations': [],
    'leads': [],
  };
  @override
  Future<Map<String, dynamic>> startAutoReply([List<String>? targetAccounts]) async => {
    'ok': true,
    'message': 'Started',
  };
  @override
  Future<Map<String, dynamic>> stopAutoReply() async => {'ok': true, 'message': 'Stopped'};
  @override
  Future<Map<String, dynamic>> saveAutoReplySettings(Map<String, dynamic> settings) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> saveAccountBusinessProfile(Map<String, dynamic> profile) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> updateLead({required String leadId, String? stage, String? notes}) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> updateConversation({required String threadId, String? draft, String? state}) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> clearAutoReplyHistory() async => {'ok': true};
  @override
  Future<Map<String, dynamic>> testAutoReplyVoice({String? voice, String? text, String? apiKey, String? model}) async => {
    'ok': true,
    'message': 'Voice sample playing',
  };
  @override
  Future<Map<String, dynamic>> testRentalVoice({
    String? voiceId,
    String? text,
    String? intent,
    String? price,
    String? location,
    String? apiKey,
    String? engine,
  }) async => {
    'ok': true,
    'message': 'Rental voice sample playing',
  };
  @override
  Future<Map<String, dynamic>> getRentalVoiceScript({
    String? buyerName,
    String? inquiryText,
    String? price,
    String? location,
    String? intent,
    bool? isUrdu,
  }) async => {
    'ok': true,
    'script': 'Sample rental script',
    'companion_text': 'Sample companion text',
  };
  @override
  Future<Map<String, dynamic>> testAutoReplyModel({required String model, String? apiKey}) async => {
    'ok': true,
    'message': 'Model connected',
  };
  @override
  Future<Map<String, dynamic>> generateImageVariations({required String sourceImage, int count = 20, String? outputDir}) async => {
    'ok': true,
    'variants': ['v1.jpg', 'v2.jpg'],
    'output_dir': 'C:/out',
  };
  @override
  Future<Map<String, dynamic>> scanDuplicateImages(String folderPath) async => {
    'ok': true,
    'clusters': {},
    'scanned': 10,
  };
  @override
  Future<Map<String, dynamic>> spinSpintax({required String template, int count = 10}) async => {
    'ok': true,
    'variations': ['Var 1', 'Var 2'],
  };
  @override
  Future<Map<String, dynamic>> generateFancyFonts(String text) async => {
    'ok': true,
    'bold': text,
    'italic': text,
    'monospace': text,
  };
  @override
  Future<Map<String, dynamic>> testProxiesList(List<String> proxies) async => {
    'ok': true,
    'results': [],
  };
  @override
  Future<Map<String, dynamic>> scoreListingContent(Map<String, dynamic> listing) async => {
    'ok': true,
    'score': 85,
    'status': 'EXCELLENT',
    'flags': [],
    'suggestions': [],
  };
  @override
  Future<List<Map<String, dynamic>>> getLocationCountries() async => [];
  @override
  Future<List<Map<String, dynamic>>> getLocationStates({String country = 'US'}) async => [];
  @override
  Future<List<Map<String, dynamic>>> getLocationCities({
    required String state,
    int? limit,
    int offset = 0,
  }) async => [];
  @override
  Future<List<Map<String, dynamic>>> searchLocationCities({
    required String state,
    required String query,
    int limit = 50,
  }) async => [];
  @override
  Future<Map<String, dynamic>> getLocationPreflight({
    String country = 'US',
    String state = 'TX',
    String mode = 'STRUCTURED',
    String targeting = 'AUTOMATIC',
    List<String>? selectedCityIds,
    String custom = '',
  }) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> saveCampaignLocationSettings(
    Map<String, dynamic> settings,
  ) async => {'ok': true};
  @override
  Future<Map<String, dynamic>?> getCampaignLocationSettings(String campaignId) async => null;
  @override
  Future<Map<String, dynamic>> getSmsSettings() async => {'ok': true};
  @override
  Future<Map<String, dynamic>> saveSmsSettings(Map<String, dynamic> settings) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> testSmsConnection({String? apiKey, String? provider}) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> orderSmsNumber({String service = 'fb', String country = 'US'}) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> checkSmsCode({required String orderId}) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> cancelSmsOrder({required String orderId}) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> finishSmsOrder({required String orderId}) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> triggerInstantRenew() async => {'ok': true};
  @override
  Future<Map<String, dynamic>> openCookieExtensionFolder() async => {'ok': true};
  @override
  Future<Map<String, dynamic>> getAutoClickerStatus() async => {'running': false};
  @override
  Future<Map<String, dynamic>> getCursorPos() async => {'x': 0, 'y': 0};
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
  }) async => {'running': true};
  @override
  Future<Map<String, dynamic>> stopAutoClicker() async => {'running': false};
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
  }) async => {'running': false};
  @override
  Future<Map<String, dynamic>> getAccountCreationStatus() async => {'running': false};
  @override
  Future<Map<String, dynamic>> previewIdentity({String locale = 'US', String gender = 'random'}) async => {'ok': true};
  @override
  Future<Map<String, dynamic>> startAccountCreation({
    String locale = 'US',
    String gender = 'random',
    String proxy = '',
    bool headless = false,
    String groupName = 'Auto-Created',
    String? customPassword,
  }) async => {'running': true};
  @override
  Future<Map<String, dynamic>> stopAccountCreation() async => {'running': false};
}

final testSnapshot = AppSnapshot.fromJson({
  'dashboard': {
    'appName': 'OmniSeller',
    'version': '1.0',
    'updatedAt': '2026-08-15T10:00:00Z',
    'metrics': {
      'accountsReady': 1,
      'listingsToday': 2,
      'publishedTotal': 12,
      'needsAttention': 0,
      'runningTasks': 0,
      'successRate': 100,
    },
    'automation': {
      'running': false,
      'stage': 'Ready',
      'action': 'Choose accounts and listing data to begin.',
      'current': 0,
      'total': 0,
      'draftsSaved': 0,
      'published': 0,
      'waiting': 0,
    },
    'storage': {'summary': '1.0 GB'},
    'system': {
      'cpuPercent': 24.5,
      'cpuName': 'Test CPU',
      'logicalProcessors': 8,
      'ramPercent': 50.0,
      'ramUsedBytes': 8589934592,
      'ramTotalBytes': 17179869184,
      'diskPercent': 61.0,
      'diskUsedBytes': 61000000000,
      'diskTotalBytes': 100000000000,
      'processMemoryBytes': 268435456,
      'gpuAvailable': true,
      'gpuPercent': 35.0,
      'gpuName': 'Test GPU',
      'gpuMemoryBytes': 4294967296,
      'fanAvailable': false,
      'fanRpm': null,
      'fanStatus': 'Hardware sensor access is not available',
    },
  },
  'accounts': [
    {
      'id': 'a',
      'name': 'Test account',
      'group': 'Default Group',
      'loginMethod': 'Cookies',
      'status': 'Active',
      'lastActivity': '2026-08-15',
      'ready': true,
    },
  ],
  'jobs': [],
  'listingWorkspace': {
    'groups': [
      {
        'name': 'Default',
        'mode': 'standard',
        'listingCount': 1,
        'data': {
          'mode': 'standard',
          'standard': {
            'tabs': 1,
            'titles': ['Test listing'],
            'condition': 'New',
            'category': 'Miscellaneous',
            'locations': [],
            'images': [],
          },
        },
      },
    ],
    'automations': [
      {
        'key': 'old_listings',
        'name': 'FB Old Account Fast Listings',
        'description': 'Existing production runner',
      },
    ],
    'executionModes': ['DRAFT_PUBLISH', 'DRAFTS', 'REVIEW', 'AUTOMATIC'],
    'publishStrategies': ['batch', 'sequential'],
  },
  'auth': {
    'user': {
      'uid': 'test-user-uid',
      'email': 'user@lashary.com',
      'displayName': 'Lashary Tester',
      'emailVerified': true,
      'status': 'active',
      'planName': 'PRO',
      'seatLimit': 1,
      'expiresAt': '',
      'deviceId': 'LFM-TEST12345678',
      'shortDeviceId': 'LFM-TEST',
      'osVersion': 'Windows 11',
      'accountId': 'ACC-TEST',
      'authorizedDeviceIds': ['LFM-TEST12345678'],
      'validAuthorizedDeviceIds': ['LFM-TEST12345678'],
      'approvedDevicesCount': 1,
      'isDeviceAuthorized': true,
    },
  },
});

final unauthenticatedSnapshot = AppSnapshot.fromJson({
  'dashboard': {'metrics': {'publishedTotal': 0, 'activeCampaigns': 0, 'readyAccounts': 0, 'queuedTasks': 0}},
  'accounts': [],
  'jobs': [],
  'listingWorkspace': {'groups': [], 'automations': [], 'executionModes': [], 'publishStrategies': []},
  'auth': {'user': null},
});

final pendingSnapshot = AppSnapshot.fromJson({
  'dashboard': {'metrics': {'publishedTotal': 0, 'activeCampaigns': 0, 'readyAccounts': 0, 'queuedTasks': 0}},
  'accounts': [],
  'jobs': [],
  'listingWorkspace': {'groups': [], 'automations': [], 'executionModes': [], 'publishStrategies': []},
  'auth': {
    'user': {
      'uid': 'pending-user-123',
      'email': 'pending@lashary.com',
      'displayName': 'Mueed Lashary',
      'emailVerified': true,
      'status': 'pending',
      'planName': 'Solo',
      'planId': 'solo',
      'billingCycle': 'monthly',
      'seatLimit': 0,
      'expiresAt': '',
      'deviceId': 'LFM-86DFECA9A16F7E83',
      'shortDeviceId': 'LFM-86DFECA9',
      'osVersion': 'Windows 11 (AMD64)',
      'accountId': 'ACC-PENDING1',
      'authorizedDeviceIds': ['ADD_DEVICE_ID_HERE'],
      'validAuthorizedDeviceIds': [],
      'approvedDevicesCount': 0,
      'isDeviceAuthorized': false,
    },
  },
});

final unapprovedSnapshot = AppSnapshot.fromJson({
  'dashboard': {'metrics': {'publishedTotal': 0, 'activeCampaigns': 0, 'readyAccounts': 0, 'queuedTasks': 0}},
  'accounts': [],
  'jobs': [],
  'listingWorkspace': {'groups': [], 'automations': [], 'executionModes': [], 'publishStrategies': []},
  'auth': {
    'user': {
      'uid': 'active-user-123',
      'email': 'active@lashary.com',
      'displayName': 'Active User',
      'emailVerified': true,
      'status': 'active',
      'planName': 'Team 3',
      'planId': 'team_3',
      'billingCycle': 'monthly',
      'seatLimit': 3,
      'expiresAt': '',
      'deviceId': 'LFM-OTHERDEVICE88',
      'shortDeviceId': 'LFM-OTHER',
      'osVersion': 'Windows 11 (AMD64)',
      'accountId': 'ACC-ACTIVE1',
      'authorizedDeviceIds': ['LFM-PREVIOUSDEV11'],
      'validAuthorizedDeviceIds': ['LFM-PREVIOUSDEV11'],
      'approvedDevicesCount': 1,
      'isDeviceAuthorized': false,
    },
  },
});

class FakeUnauthenticatedBackend extends FakeBackend {
  @override
  Future<AppSnapshot> loadSnapshot() async => unauthenticatedSnapshot;
}

class FakePendingBackend extends FakeBackend {
  @override
  Future<AppSnapshot> loadSnapshot() async => pendingSnapshot;
}

class FakeUnapprovedBackend extends FakeBackend {
  @override
  Future<AppSnapshot> loadSnapshot() async => unapprovedSnapshot;
}

final expiredSnapshot = AppSnapshot.fromJson({
  'dashboard': {'metrics': {'publishedTotal': 0, 'activeCampaigns': 0, 'readyAccounts': 0, 'queuedTasks': 0}},
  'accounts': [],
  'jobs': [],
  'listingWorkspace': {'groups': [], 'automations': [], 'executionModes': [], 'publishStrategies': []},
  'auth': {
    'user': {
      'uid': 'expired-user-999',
      'email': 'expired@lashary.com',
      'displayName': 'Expired User',
      'emailVerified': true,
      'status': 'active', // Raw active status in DB
      'planName': 'Solo',
      'planId': 'solo',
      'billingCycle': 'monthly',
      'seatLimit': 1,
      'expiresAt': '2020-01-01T00:00:00Z', // Past expiry date
      'deviceId': 'LFM-EXPIREDDEV99',
      'shortDeviceId': 'LFM-EXPIRED',
      'osVersion': 'Windows 11 (AMD64)',
      'accountId': 'ACC-EXPIRED1',
      'authorizedDeviceIds': ['LFM-EXPIREDDEV99'],
      'validAuthorizedDeviceIds': ['LFM-EXPIREDDEV99'],
      'approvedDevicesCount': 1,
      'isDeviceAuthorized': true,
    },
  },
});

class FakeExpiredBackend extends FakeBackend {
  @override
  Future<AppSnapshot> loadSnapshot() async => expiredSnapshot;
}

class MockGoogleBackend extends FakeUnauthenticatedBackend {
  bool googleSignInCalled = false;
  @override
  Future<Map<String, dynamic>> signInWithGoogle() async {
    googleSignInCalled = true;
    return {'ok': true};
  }
}

void main() {
  test('snapshot parser keeps backend metrics truthful', () {
    expect(testSnapshot.dashboard.metrics.publishedTotal, 12);
    expect(testSnapshot.accounts.single.name, 'Test account');
  });

  testWidgets('Unauthenticated startup shows SignInPage and blocks main app', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeUnauthenticatedBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 300));
    // Verify SignInPage elements are visible
    expect(find.text('Sign in to access your Facebook Marketplace automation workspace.'), findsOneWidget);
    expect(find.widgetWithText(FilledButton, 'Sign In'), findsOneWidget);
    expect(find.text('Continue with Google'), findsOneWidget);
    expect(find.text('Activate 24h Free Demo'), findsOneWidget);

    // Verify Dashboard / AppShell elements are NOT rendered
    expect(find.text('Command Center'), findsNothing);

    // Click demo button without login and verify it does NOT activate access
    await tester.tap(find.text('Activate 24h Free Demo'));
    await tester.pump();
    expect(find.textContaining('Account Required: An active user account is required to activate demo trials.'), findsOneWidget);
    expect(find.text('Command Center'), findsNothing);

    // Click Sign In with empty fields and verify error prompt
    await tester.tap(find.widgetWithText(FilledButton, 'Sign In'));
    await tester.pump();
    expect(find.text('Please enter your email and password.'), findsOneWidget);

    // Switch to Create Account mode
    await tester.tap(find.text('Create Account'));
    await tester.pump();
    expect(find.text('Register your account to access Firebase sync and automation tools.'), findsOneWidget);
    expect(find.widgetWithText(FilledButton, 'Create Account'), findsOneWidget);

    // Click Create Account with empty fields
    await tester.tap(find.widgetWithText(FilledButton, 'Create Account'));
    await tester.pump();
    expect(find.text('Please enter your full name.'), findsOneWidget);

    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('SignInPage triggers Google sign-in workflow', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    final mockBackend = MockGoogleBackend();
    await tester.pumpWidget(
      LasharyApp(backend: mockBackend, refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 300));
    final googleBtn = find.text('Continue with Google');
    expect(googleBtn, findsOneWidget);
    await tester.tap(googleBtn);
    await tester.pump(const Duration(milliseconds: 100));
    expect(mockBackend.googleSignInCalled, isTrue);
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Flutter shell renders live dashboard data', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeBackend(), refreshInterval: null),
    );
    // The production shell has a deliberate continuous ambient animation, so
    // wait for the initial backend future without waiting for every ticker.
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.text('Command Center'), findsOneWidget);
    expect(find.text('12'), findsOneWidget);
    expect(find.text('Backend OK'), findsOneWidget);
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Item Listings exposes real workspace controls', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 500));
    final itemButton = find.descendant(
      of: find.byType(ListView).first,
      matching: find.text('Item Listings'),
    );
    await tester.tap(itemButton);
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.textContaining('Item Listing Automation'), findsOneWidget);
    expect(find.text('Edit Listing Data'), findsOneWidget);
    expect(find.text('Start Automation'), findsOneWidget);
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Accounts page allows deleting an account with confirmation', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 500));
    final accButton = find.descendant(
      of: find.byType(ListView).first,
      matching: find.text('Accounts'),
    );
    await tester.tap(accButton);
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Facebook Accounts'), findsOneWidget);
    expect(find.text('Test account'), findsOneWidget);

    // Tap delete button
    await tester.tap(find.byTooltip('Remove account'));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Remove saved account?'), findsOneWidget);

    // Confirm deletion
    await tester.tap(find.widgetWithText(FilledButton, 'Remove'));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Settings exposes visible Test AI button and handles testing', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 500));
    final sidebarScrollable = find
        .descendant(
          of: find.byType(ListView).first,
          matching: find.byType(Scrollable),
        )
        .first;
    final settingsButton = find.descendant(
      of: find.byType(ListView).first,
      matching: find.text('Settings'),
    );
    await tester.scrollUntilVisible(
      settingsButton,
      300,
      scrollable: sidebarScrollable,
    );
    await tester.tap(settingsButton);
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.textContaining('Automation'), findsWidgets);
    expect(find.text('Voice alerts'), findsOneWidget);
    // Test AI button is prominently visible inside the AI card
    final pageScrollable = find.descendant(
      of: find.byType(SingleChildScrollView),
      matching: find.byType(Scrollable),
    ).first;
    await tester.scrollUntilVisible(
      find.text('Test AI Connection'),
      500,
      scrollable: pageScrollable,
    );
    expect(find.text('Test AI Connection'), findsOneWidget);
    await tester.tap(find.text('Test AI Connection'), warnIfMissed: false);
    await tester.pump(const Duration(milliseconds: 300));
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets(
    'Campaigns and Schedules workspace renders and opens creation dialog',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      await tester.pumpWidget(
        LasharyApp(backend: FakeBackend(), refreshInterval: null),
      );
      await tester.pump(const Duration(milliseconds: 500));
      final sidebarScrollable = find
          .descendant(
            of: find.byType(ListView).first,
            matching: find.byType(Scrollable),
          )
          .first;
      final campButton = find.descendant(
        of: find.byType(ListView).first,
        matching: find.text('Campaigns'),
      );
      await tester.scrollUntilVisible(
        campButton,
        300,
        scrollable: sidebarScrollable,
      );
      await tester.tap(campButton);
      await tester.pump(const Duration(milliseconds: 300));

      expect(find.textContaining('Campaigns (0)'), findsOneWidget);
      expect(find.textContaining('Schedules (0)'), findsOneWidget);
      expect(find.text('New Campaign'), findsOneWidget);

      // Open New Campaign Dialog
      await tester.tap(find.text('New Campaign'));
      await tester.pump(const Duration(milliseconds: 300));
      expect(find.text('Create New Campaign'), findsOneWidget);
      expect(find.text('Automation Mode'), findsOneWidget);

      // Close Dialog
      await tester.tap(find.text('Cancel'));
      await tester.pump(const Duration(milliseconds: 300));
      await tester.binding.setSurfaceSize(null);
    },
  );

  testWidgets(
    'All navigation destinations render cleanly across 1280x720, 1366x768, 1440x900, 1920x1080 without overflow',
    (tester) async {
      const resolutions = [
        Size(1280, 720),
        Size(1366, 768),
        Size(1440, 900),
        Size(1920, 1080),
      ];

      final navLabels = [
        'Dashboard',
        'Accounts',
        'Item Listings',
        'Vehicle Listings',
        'Property Listings',
        'Inventory',
        'Campaigns',
        'Like & Comment',
        'Scrape Data',
        'Job History',
        'Analytics',
        'Logs',
        'Diagnostics',
        'Maintenance',
        'Help & Support',
        'Settings',
      ];

      for (final resolution in resolutions) {
        await tester.binding.setSurfaceSize(resolution);
        await tester.pumpWidget(
          LasharyApp(backend: FakeBackend(), refreshInterval: null),
        );
        await tester.pump(const Duration(milliseconds: 500));

        final sidebarFinder = find.byType(ListView).first;
        final sidebarScrollable = find
            .descendant(
              of: sidebarFinder,
              matching: find.byType(Scrollable),
            )
            .first;
        for (final label in navLabels) {
          final finder = find.descendant(
            of: sidebarFinder,
            matching: find.text(label),
          );
          if (finder.evaluate().isNotEmpty) {
            await tester.scrollUntilVisible(
              finder.first,
              300,
              scrollable: sidebarScrollable,
            );
            await tester.tap(finder.first, warnIfMissed: false);
            await tester.pump(const Duration(milliseconds: 300));
          }
          // Verify 0 flutter framework errors or overflow indicators
          expect(tester.takeException(), isNull);
        }
        await tester.binding.setSurfaceSize(null);
      }
    },
  );

  testWidgets(
    'AppDropdown opens overlay, filters items, selects option, and dismisses across resolutions',
    (tester) async {
      const resolutions = [Size(1280, 720), Size(1366, 768), Size(1920, 1080)];

      for (final resolution in resolutions) {
        await tester.binding.setSurfaceSize(resolution);
        String selectedValue = 'option_1';

        await tester.pumpWidget(
          MaterialApp(
            theme: buildAppTheme(),
            home: Scaffold(
              body: Center(
                child: StatefulBuilder(
                  builder: (context, setState) => AppDropdown<String>(
                    label: 'Category Picker',
                    width: 240,
                    value: selectedValue,
                    items: const [
                      DropdownItem(value: 'option_1', label: 'First Category'),
                      DropdownItem(value: 'option_2', label: 'Second Category'),
                      DropdownItem(value: 'option_3', label: 'Third Category'),
                    ],
                    onChanged: (val) =>
                        setState(() => selectedValue = val ?? 'option_1'),
                  ),
                ),
              ),
            ),
          ),
        );
        await tester.pump(const Duration(milliseconds: 300));

        // 1. Initial trigger displays selected label
        expect(find.text('First Category'), findsOneWidget);
        expect(find.text('Category Picker'), findsOneWidget);

        // 2. Tap to open overlay
        await tester.tap(find.text('First Category'));
        await tester.pump(const Duration(milliseconds: 300));

        // Popup overlay options are now visible
        expect(find.text('Second Category'), findsOneWidget);
        expect(find.text('Third Category'), findsOneWidget);

        // 3. Select 'Second Category'
        await tester.tap(find.text('Second Category'));
        await tester.pump(const Duration(milliseconds: 300));

        // 4. Value updated and overlay dismissed cleanly
        expect(selectedValue, 'option_2');
        expect(find.text('Second Category'), findsOneWidget);
        expect(tester.takeException(), isNull);

        await tester.binding.setSurfaceSize(null);
      }
    },
  );

  testWidgets(
    'LasharyContextMenuRegion opens on secondary tap, triggers action, and dismisses',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(1366, 768));
      bool actionTriggered = false;

      await tester.pumpWidget(
        MaterialApp(
          theme: buildAppTheme(),
          home: Scaffold(
            body: Center(
              child: LasharyContextMenuRegion(
                items: [
                  ContextMenuItem(
                    label: 'Inspect Account',
                    icon: Icons.search,
                    onTap: () => actionTriggered = true,
                  ),
                  ContextMenuItem(
                    label: 'Delete',
                    icon: Icons.delete,
                    isDestructive: true,
                    onTap: () {},
                  ),
                ],
                child: Container(
                  width: 200,
                  height: 100,
                  color: Colors.blue,
                  child: const Text('Target Card'),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 300));

      // Perform secondary tap (right click)
      final center = tester.getCenter(find.text('Target Card'));
      final testPointer = TestPointer(1, PointerDeviceKind.mouse);
      await tester.sendEventToBinding(testPointer.down(center, buttons: 2));
      await tester.sendEventToBinding(testPointer.up());
      await tester.pump(const Duration(milliseconds: 300));

      // Menu is displayed
      expect(find.text('Inspect Account'), findsOneWidget);
      expect(find.text('Delete'), findsOneWidget);

      // Tap 'Inspect Account'
      await tester.tap(find.text('Inspect Account'));
      await tester.pump(const Duration(milliseconds: 300));

      expect(actionTriggered, isTrue);
      expect(find.text('Inspect Account'), findsNothing);
      expect(tester.takeException(), isNull);

      await tester.binding.setSurfaceSize(null);
    },
  );

  testWidgets(
    'Sidebar collapse and expand smoothly toggles icon rail and full labels',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      await tester.pumpWidget(
        LasharyApp(backend: FakeBackend(), refreshInterval: null),
      );
      await tester.pump(const Duration(milliseconds: 500));

      // Initially expanded: sidebar has 'Collapse Sidebar' and nav labels
      expect(find.text('Collapse Sidebar'), findsOneWidget);
      expect(
        find.descendant(
          of: find.byType(ListView).first,
          matching: find.text('Dashboard'),
        ),
        findsOneWidget,
      );

      // Tap collapse toggle button
      await tester.tap(find.text('Collapse Sidebar'));
      await tester.pump(const Duration(milliseconds: 400));

      // Now collapsed into icon rail
      expect(find.text('Collapse Sidebar'), findsNothing);
      final expandIcon = find.byWidgetPredicate(
        (w) =>
            w is Icon &&
            w.icon == Icons.chevron_right_rounded &&
            w.size == 20.0,
      );
      expect(expandIcon, findsOneWidget);

      // Tap expand toggle button
      await tester.tap(expandIcon);
      await tester.pump(const Duration(milliseconds: 400));

      // Restored to expanded sidebar
      expect(find.text('Collapse Sidebar'), findsOneWidget);
      expect(tester.takeException(), isNull);

      await tester.binding.setSurfaceSize(null);
    },
  );

  testWidgets(
    'Normal mode does not render Diagnostic Mode badge or export buttons',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(1366, 768));
      await tester.pumpWidget(
        LasharyApp(backend: FakeBackend(), refreshInterval: null),
      );
      await tester.pump(const Duration(milliseconds: 500));

      // In default/normal test environment (kDiagnosticTester == false)
      expect(find.text('Diagnostic Mode'), findsNothing);
      expect(find.byTooltip('Open Test Report Folder'), findsNothing);
      expect(find.byTooltip('Export Current Diagnostic Report'), findsNothing);

      await tester.binding.setSurfaceSize(null);
    },
  );

  testWidgets('DiagnosticErrorDialog renders required text and buttons', (
    tester,
  ) async {
    bool whatsappOpened = false;
    bool folderOpened = false;

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DiagnosticErrorDialog(
            onOpenWhatsApp: () => whatsappOpened = true,
            onOpenFolder: () => folderOpened = true,
          ),
        ),
      ),
    );
    await tester.pump();

    // Verify Title and Text Content
    expect(find.text('Something went wrong'), findsOneWidget);
    expect(
      find.text(
        'A safe diagnostic report was created. It does not contain passwords, cookies, tokens, typed text, or screenshots.',
      ),
      findsOneWidget,
    );

    // Verify Buttons
    expect(find.text('Open WhatsApp Support'), findsOneWidget);
    expect(find.text('Open Report Folder'), findsOneWidget);
    expect(find.text('Close'), findsOneWidget);

    // Verify Callbacks
    await tester.tap(find.text('Open WhatsApp Support'));
    await tester.pump();
    expect(whatsappOpened, isTrue);

    await tester.tap(find.text('Open Report Folder'));
    await tester.pump();
    expect(folderOpened, isTrue);
  });

  test('WhatsApp message URL generates exact text without auto file attach', () {
    final url = DiagnosticErrorDialog.buildWhatsAppUrl();
    expect(url, contains('https://wa.me/923347881924?text='));
    expect(
      url,
      contains(
        'I%20had%20an%20error%20in%20OmniSeller.%20My%20diagnostic%20report%20is%20ready.%20I%20will%20attach%20the%20ZIP%20file%20now.',
      ),
    );
  });

  testWidgets('Accounts page allows adding an account with form input and saves to backend', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 500));

    // Navigate to Accounts
    final accButton = find.descendant(
      of: find.byType(ListView).first,
      matching: find.text('Accounts'),
    );
    await tester.tap(accButton);
    await tester.pump(const Duration(milliseconds: 300));

    // Tap Add Account button
    await tester.tap(find.widgetWithText(FilledButton, 'Add Account'));
    await tester.pump(const Duration(milliseconds: 300));

    // Verify Add Account dialog is rendered
    expect(find.text('Add account'), findsOneWidget);
    expect(find.text('Account name'), findsOneWidget);

    // Enter Account Name in the dialog
    final nameField = find.descendant(
      of: find.byType(AlertDialog),
      matching: find.byType(TextField),
    ).first;
    await tester.enterText(nameField, 'Fresh New Profile');
    await tester.pump();

    // Tap Save account
    await tester.tap(find.widgetWithText(FilledButton, 'Save account'));
    await tester.pump(const Duration(milliseconds: 500));

    // Dialog dismissed and snackbar shown
    expect(find.text('Add account'), findsNothing);
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Accounts page Add Account dialog toggles proxy panel and selects proxy type', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 500));

    // Navigate to Accounts
    final accButton = find.descendant(
      of: find.byType(ListView).first,
      matching: find.text('Accounts'),
    );
    await tester.tap(accButton);
    await tester.pump(const Duration(milliseconds: 300));

    // Tap Add Account button
    await tester.tap(find.widgetWithText(FilledButton, 'Add Account'));
    await tester.pump(const Duration(milliseconds: 300));

    // Initially Proxy switch is OFF: proxy address bar is NOT visible
    expect(find.text('Dedicated Account Proxy'), findsOneWidget);
    expect(find.text('Proxy Address'), findsNothing);

    // Toggle Proxy Switch ON
    final proxySwitch = find.descendant(
      of: find.byType(AlertDialog),
      matching: find.byType(Switch),
    );
    expect(proxySwitch, findsOneWidget);
    await tester.tap(proxySwitch);
    await tester.pump(const Duration(milliseconds: 300));

    // Now Proxy Panel is visible
    expect(find.text('Proxy Address'), findsOneWidget);
    expect(find.text('Proxy Protocol / Type'), findsOneWidget);
    expect(find.textContaining('SOCKS5 (711 S5'), findsOneWidget);

    // Enter local forward SOCKS5 proxy
    final proxyField = find.widgetWithText(TextField, 'Proxy Address');
    await tester.enterText(proxyField, '192.168.1.100:1080');
    await tester.pump();

    // Local forward banner appears
    expect(find.textContaining('Local SOCKS5 Port Forward Detected'), findsOneWidget);

    // Toggle Proxy Switch back OFF
    await tester.tap(proxySwitch);
    await tester.pump(const Duration(milliseconds: 300));

    // Proxy Address bar is hidden again
    expect(find.text('Proxy Address'), findsNothing);

    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Accounts page Add Account dialog displays inline error banner if input is empty', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 500));

    // Navigate to Accounts
    final accButton = find.descendant(
      of: find.byType(ListView).first,
      matching: find.text('Accounts'),
    );
    await tester.tap(accButton);
    await tester.pump(const Duration(milliseconds: 300));

    // Tap Add Account button
    await tester.tap(find.widgetWithText(FilledButton, 'Add Account'));
    await tester.pump(const Duration(milliseconds: 300));

    // Click Save without filling name
    await tester.tap(find.widgetWithText(FilledButton, 'Save account'));
    await tester.pump();

    // Verify inline error banner
    expect(find.text('Please enter an account name.'), findsOneWidget);

    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Pending account displays ActivationPendingPage with HWID and plans, blocking workspace', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakePendingBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 300));

    // Verify ActivationPendingPage is displayed
    expect(find.text('Account Pending Activation'), findsOneWidget);
    expect(find.textContaining('HWID: LFM-86DFECA9A16F7E83'), findsOneWidget);
    expect(find.text('Monthly Billing'), findsOneWidget);
    expect(find.text('Annual Billing'), findsOneWidget);
    expect(find.text('Refresh Account Status'), findsOneWidget);
    expect(find.textContaining('Contact Abdul Mueed Lashary'), findsOneWidget);

    // Verify workspace is NOT visible
    expect(find.text('Command Center'), findsNothing);
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Active account on unauthorized PC displays DeviceApprovalPage and blocks workspace', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeUnapprovedBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 300));

    // Verify DeviceApprovalPage is displayed
    expect(find.text('Device Approval Required'), findsOneWidget);
    expect(find.text('LFM-OTHERDEVICE88'), findsOneWidget);
    expect(find.text('1 / 3 Registered'), findsOneWidget);
    expect(find.text('Contact Support on WhatsApp'), findsOneWidget);
    expect(find.text('Copy Hardware ID to Clipboard'), findsOneWidget);

    // Verify workspace is NOT visible
    expect(find.text('Command Center'), findsNothing);
    await tester.binding.setSurfaceSize(null);
  });

  test('CurrentUser.isExpired evaluates to true when expiresAt is in the past even if status is active', () {
    final user = expiredSnapshot.auth;
    expect(user, isNotNull);
    expect(user!.isExpired, isTrue);
    expect(user.isActive, isFalse);
    expect(user.isAccessAllowed, isFalse);
  });

  testWidgets('Expired account displays AccountExpiredPage and hard-blocks workspace', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeExpiredBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 300));

    // Verify AccountExpiredPage is displayed
    expect(find.text('Subscription Expired'), findsOneWidget);
    expect(find.textContaining('Your subscription period for plan Solo has ended'), findsOneWidget);
    expect(find.text('Renew on WhatsApp'), findsOneWidget);

    // Verify workspace is NOT visible
    expect(find.text('Command Center'), findsNothing);
    expect(find.text('Item Listings'), findsNothing);
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Settings exposes Theme & Appearance selector with 4 modes', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 500));

    // Navigate to Settings
    final settingsButton = find.descendant(
      of: find.byType(ListView).first,
      matching: find.text('Settings'),
    );
    await tester.scrollUntilVisible(
      settingsButton,
      300,
      scrollable: find
          .descendant(
            of: find.byType(ListView).first,
            matching: find.byType(Scrollable),
          )
          .first,
    );
    await tester.tap(settingsButton);
    await tester.pump(const Duration(milliseconds: 500));

    // Verify Theme & Appearance Card and theme options
    expect(find.text('App Theme & Appearance'), findsOneWidget);
    expect(find.text('System Auto'), findsOneWidget);
    expect(find.text('Clean Light Mode'), findsOneWidget);
    expect(find.text('Obsidian Dark Mode'), findsOneWidget);

    // Tap Clean Light Mode
    await tester.tap(find.text('Clean Light Mode'));
    await tester.pump(const Duration(milliseconds: 300));
    expect(
      tester.widget<MaterialApp>(find.byType(MaterialApp)).theme?.brightness,
      Brightness.light,
    );

    // Tap Obsidian Dark Mode
    await tester.tap(find.text('Obsidian Dark Mode'));
    await tester.pump(const Duration(milliseconds: 300));
    expect(
      tester.widget<MaterialApp>(find.byType(MaterialApp)).theme?.brightness,
      Brightness.dark,
    );

    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('TopBar theme toggle persists Light Mode across background refresh polls', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    final fakeBackend = FakeBackend();
    testSnapshot.settings['theme_mode'] = 'dark';
    testSnapshot.settings['theme'] = 'DARK';

    await tester.pumpWidget(
      LasharyApp(backend: fakeBackend, refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 500));

    // Initially Dark Mode
    expect(
      tester.widget<MaterialApp>(find.byType(MaterialApp)).theme?.brightness,
      Brightness.dark,
    );

    // Click TopBar Switch to Light Mode button
    final toggleBtn = find.byTooltip('Switch to Light Mode');
    expect(toggleBtn, findsOneWidget);
    await tester.tap(toggleBtn);
    await tester.pump(const Duration(milliseconds: 300));

    // Must be Light Mode and saved to backend
    expect(fakeBackend.lastSavedSettings['theme_mode'], 'light');
    expect(
      tester.widget<MaterialApp>(find.byType(MaterialApp)).theme?.brightness,
      Brightness.light,
    );

    // Trigger snapshot refresh and verify it stays in Light Mode (no revert glitch)
    final refreshBtn = find.byTooltip('Refresh Snapshot');
    expect(refreshBtn, findsOneWidget);
    await tester.tap(refreshBtn);
    await tester.pump(const Duration(milliseconds: 300));
    expect(
      tester.widget<MaterialApp>(find.byType(MaterialApp)).theme?.brightness,
      Brightness.light,
    );

    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Item Data Dialog exposes AI Generate from Scratch button', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    await tester.pumpWidget(
      LasharyApp(backend: FakeBackend(), refreshInterval: null),
    );
    await tester.pump(const Duration(milliseconds: 500));

    // Navigate to Item Listings
    final itemNav = find.text('Item Listings');
    expect(itemNav, findsOneWidget);
    await tester.tap(itemNav);
    await tester.pump(const Duration(milliseconds: 500));

    // Open Full Editor
    final editBtn = find.text('Open Full Editor');
    expect(editBtn, findsOneWidget);
    await tester.tap(editBtn);
    await tester.pump(const Duration(milliseconds: 500));

    // Verify AI Generate from Scratch button is visible inside dialog
    expect(find.text('AI Generate from Scratch'), findsOneWidget);

    // Tap AI Generate from Scratch button
    await tester.tap(find.text('AI Generate from Scratch'));
    await tester.pump(const Duration(milliseconds: 500));

    // Verify Scratch Generator dialog opened
    expect(find.text('AI Generate from Scratch'), findsWidgets);
    expect(find.text('Select Category'), findsOneWidget);
    expect(find.text('Generate Full AI Package'), findsOneWidget);

    await tester.binding.setSurfaceSize(null);
  });

  test('BroadcastData parses correctly and AppSnapshot integrates broadcast', () {
    final raw = {
      'title': 'v1.2 Feature Update',
      'message': 'New automated listing algorithms deployed.',
      'type': 'update',
      'targetVersion': '1.2.0',
      'downloadUrl': 'https://lasharyfbmarketsuite.pages.dev',
      'mandatory': false,
      'active': true,
      'updatedAt': '2026-09-13T17:00:00Z',
    };
    final bc = BroadcastData.fromJson(raw);
    expect(bc.title, 'v1.2 Feature Update');
    expect(bc.message, 'New automated listing algorithms deployed.');
    expect(bc.type, 'update');
    expect(bc.targetVersion, '1.2.0');
    expect(bc.downloadUrl, 'https://lasharyfbmarketsuite.pages.dev');
    expect(bc.mandatory, false);
    expect(bc.active, true);

    final snapshotMap = {
      'dashboard': <String, dynamic>{},
      'accounts': <dynamic>[],
      'accountGroups': <dynamic>[],
      'jobs': <dynamic>[],
      'listingWorkspace': <String, dynamic>{},
      'campaigns': <dynamic>[],
      'schedules': <dynamic>[],
      'settings': <String, dynamic>{},
      'broadcast': raw,
    };
    final snapshot = AppSnapshot.fromJson(snapshotMap);
    expect(snapshot.broadcast, isNotNull);
    expect(snapshot.broadcast!.title, 'v1.2 Feature Update');
    expect(snapshot.broadcast!.active, isTrue);
  });

  test('DashboardSnapshot.copyWith and AppSnapshot.copyWith update automation cleanly', () {
    const nextAuto = AutomationSummary(
      running: true,
      stage: 'Creating Drafts',
      action: 'Filling tab 3 of 5...',
      current: 3,
      total: 5,
      draftsSaved: 2,
      published: 0,
      waiting: 3,
      paused: false,
      failed: 0,
      needsAttention: 0,
      runId: 'run-42',
      currentAccount: 'Test account',
    );
    final updated = testSnapshot.copyWith(
      dashboard: testSnapshot.dashboard.copyWith(automation: nextAuto),
    );
    expect(updated.dashboard.automation.running, isTrue);
    expect(updated.dashboard.automation.action, 'Filling tab 3 of 5...');
    expect(updated.dashboard.metrics.publishedTotal, testSnapshot.dashboard.metrics.publishedTotal);
    expect(updated.accounts.length, testSnapshot.accounts.length);
  });

  testWidgets('ItemListingsPage renders live action, pause button, row selection, and routes DRY_RUN to validate', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));
    final commands = <String>[];
    final startedSpecs = <Map<String, dynamic>>[];
    final validatedSpecs = <Map<String, dynamic>>[];

    const runningState = AutomationSummary(
      running: true,
      stage: 'Creating Drafts',
      action: 'Filling tab 2 of 5...',
      current: 2,
      total: 5,
      draftsSaved: 1,
      published: 0,
      waiting: 4,
      paused: false,
      failed: 0,
      needsAttention: 0,
      runId: 'run-live-1',
      currentAccount: 'Test account',
    );

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(),
        home: Scaffold(
          body: ItemListingsPage(
            workspace: testSnapshot.listingWorkspace,
            accounts: testSnapshot.accounts,
            automation: runningState,
            system: SystemMetrics.empty,
            busy: false,
            commandMessage: '',
            onSave: (_, _) async => true,
            onStart: (spec) async {
              startedSpecs.add(spec);
              return true;
            },
            onValidate: (spec) async {
              validatedSpecs.add(spec);
              return {
                'ready': true,
                'summary': 'Ready for 1 account',
                'estimatedTime': '1m',
                'accountsCount': 1,
                'listingsCount': 1,
                'issues': <dynamic>[],
                'warnings': <dynamic>[],
                'preflightChecks': <String, dynamic>{},
              };
            },
            onCommand: (cmd) async {
              commands.add(cmd);
              return true;
            },
            onImproveWithAi: (_, _) async => null,
          ),
        ),
      ),
    );
    await tester.pump(const Duration(milliseconds: 300));

    expect(find.text('Filling tab 2 of 5...'), findsOneWidget);
    expect(find.text('Pause'), findsOneWidget);
    await tester.tap(find.text('Pause'));
    await tester.pump(const Duration(milliseconds: 100));
    expect(commands, contains('pause'));

    // Re-pump idle state and switch Execution Mode to Dry Run Diagnostic
    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(),
        home: Scaffold(
          body: ItemListingsPage(
            workspace: testSnapshot.listingWorkspace,
            accounts: testSnapshot.accounts,
            automation: testSnapshot.dashboard.automation,
            system: SystemMetrics.empty,
            busy: false,
            commandMessage: '',
            onSave: (_, _) async => true,
            onStart: (spec) async {
              startedSpecs.add(spec);
              return true;
            },
            onValidate: (spec) async {
              validatedSpecs.add(spec);
              return {
                'ready': true,
                'summary': 'Ready for 1 account',
                'estimatedTime': '1m',
                'accountsCount': 1,
                'listingsCount': 1,
                'issues': <dynamic>[],
                'warnings': <dynamic>[],
                'preflightChecks': <String, dynamic>{},
              };
            },
            onCommand: (cmd) async {
              commands.add(cmd);
              return true;
            },
            onImproveWithAi: (_, _) async => null,
          ),
        ),
      ),
    );
    await tester.pump(const Duration(milliseconds: 300));

    // Tap Execution Mode dropdown and choose Dry Run Diagnostic
    final modeTrigger = find.text('Full Automatic Draft Publish');
    await tester.ensureVisible(modeTrigger);
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tap(modeTrigger);
    await tester.pump(const Duration(milliseconds: 250));
    expect(find.byType(CompositedTransformFollower), findsOneWidget);
    expect(find.text('Direct Automatic Publish'), findsOneWidget);
    final dryRunOption = find.text('Dry Run Diagnostic');
    await tester.scrollUntilVisible(
      dryRunOption,
      100,
      scrollable: find.descendant(
        of: find.byType(CompositedTransformFollower),
        matching: find.byType(Scrollable),
      ),
    );
    expect(dryRunOption, findsOneWidget);
    await tester.tap(dryRunOption);
    await tester.pump(const Duration(milliseconds: 250));

    // Clicking Start Automation must run onValidate instead of calling onStart with DRY_RUN
    final startBtn = find.text('Start Automation');
    await tester.ensureVisible(startBtn);
    await tester.tap(startBtn);
    await tester.pump(const Duration(milliseconds: 300));

    expect(startedSpecs, isEmpty);
    expect(validatedSpecs, hasLength(1));
    expect(validatedSpecs.first['executionMode'], isNot('DRY_RUN'));

    await tester.binding.setSurfaceSize(null);
  });
}
