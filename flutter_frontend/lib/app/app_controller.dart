part of 'lashary_app.dart';

class AppController extends ChangeNotifier {
  AppController(
    this.backend, {
    this.refreshInterval = const Duration(seconds: 5),
  });
  final BackendClient backend;
  final Duration? refreshInterval;
  static const AutomationSummary _emptyAutomation = AutomationSummary(
    running: false,
    stage: '',
    action: '',
    current: 0,
    total: 0,
    draftsSaved: 0,
    published: 0,
    waiting: 0,
    paused: false,
    failed: 0,
    needsAttention: 0,
    runId: '',
    currentAccount: '',
  );
  final ValueNotifier<AutomationSummary> automationNotifier =
      ValueNotifier<AutomationSummary>(_emptyAutomation);
  AppSnapshot? snapshot;
  String error = '';
  bool loading = true;
  bool commandBusy = false;
  String commandMessage = '';
  Timer? _timer;
  bool _refreshing = false;
  StreamSubscription<AutomationEvent>? _automationSubscription;
  Completer<void>? _streamWaiter;
  bool _sseConnected = false;
  DateTime? _lastSnapshotAt;
  bool _disposed = false;
  DateTime? _lastThemeChangeAt;
  bool get isAuthenticated =>
      snapshot?.auth != null && (snapshot?.auth?.uid.isNotEmpty ?? false);
  bool get isLight =>
      themeMode == AppThemeMode.light ||
      (themeMode == AppThemeMode.system &&
          '${snapshot?.settings['theme'] ?? 'DARK'}'.toUpperCase() == 'LIGHT');
  Future<void> initialize() async {
    await refresh();
    _subscribeAutomationStream();
    final interval = refreshInterval;
    if (interval != null) {
      _timer = Timer.periodic(interval, (_) => refresh(silent: true));
    }
  }

  /// Subscribe to the SSE automation stream and apply live progress in-place.
  ///
  /// Live progress ticks, status lines, and heartbeats patch `automation`
  /// directly without forcing a heavy `/v1/snapshot` reload on every event.
  /// Full snapshots still run on terminal transitions and on [refreshInterval].
  void _subscribeAutomationStream() {
    final backend = this.backend;
    if (backend is! BackendService) return;
    _stopAutomationStream();
    unawaited(_automationSubscriptionTask(backend));
  }

  void _stopAutomationStream() {
    _sseConnected = false;
    unawaited(_automationSubscription?.cancel());
    _automationSubscription = null;
    if (_streamWaiter != null && !_streamWaiter!.isCompleted) {
      _streamWaiter!.complete();
    }
    _streamWaiter = null;
  }

  static bool _sameAutomation(AutomationSummary a, AutomationSummary b) =>
      a.running == b.running &&
      a.paused == b.paused &&
      a.stage == b.stage &&
      a.action == b.action &&
      a.current == b.current &&
      a.total == b.total &&
      a.draftsSaved == b.draftsSaved &&
      a.published == b.published &&
      a.waiting == b.waiting &&
      a.failed == b.failed &&
      a.needsAttention == b.needsAttention &&
      a.runId == b.runId &&
      a.currentAccount == b.currentAccount;

  @visibleForTesting
  void applyAutomationEvent(AutomationEvent evt) =>
      _handleAutomationEvent(evt);

  void _handleAutomationEvent(AutomationEvent evt) {
    if (_disposed) return;
    final currentSnapshot = snapshot;
    if (currentSnapshot == null) {
      unawaited(refresh(silent: true));
      return;
    }
    if (evt.event == 'ready') return;

    const structuralEvents = {
      'finished',
      'stopped',
      'error',
      'failed',
      'snapshot_changed',
    };
    if (structuralEvents.contains(evt.event)) {
      if (evt.data.isNotEmpty) {
        final nextAuto = AutomationSummary.fromJson(evt.data);
        snapshot = currentSnapshot.copyWith(
          dashboard: currentSnapshot.dashboard.copyWith(automation: nextAuto),
        );
        automationNotifier.value = nextAuto;
        notifyListeners();
      }
      unawaited(refresh(silent: true));
      return;
    }

    if (evt.data.isNotEmpty) {
      final prevAuto = currentSnapshot.dashboard.automation;
      final nextAuto = AutomationSummary.fromJson(evt.data);
      final runningChanged = prevAuto.running != nextAuto.running;
      final pausedChanged = prevAuto.paused != nextAuto.paused;
      final transitionedToStopped = prevAuto.running && !nextAuto.running;
      if (!_sameAutomation(prevAuto, nextAuto)) {
        snapshot = currentSnapshot.copyWith(
          dashboard: currentSnapshot.dashboard.copyWith(automation: nextAuto),
        );
        automationNotifier.value = nextAuto;
        if (runningChanged || pausedChanged) {
          notifyListeners();
        }
      }
      if (transitionedToStopped) {
        unawaited(refresh(silent: true));
      }
    }
  }

  Future<void> _automationSubscriptionTask(BackendService backend) async {
    var reconnectDelayMs = 2000;
    while (!_disposed) {
      try {
        final stream = await backend.automationEventStream();
        if (_disposed) break;
        if (stream == null) {
          _sseConnected = false;
          await Future<void>.delayed(Duration(milliseconds: reconnectDelayMs));
          reconnectDelayMs = (reconnectDelayMs * 2).clamp(2000, 10000);
          continue;
        }
        reconnectDelayMs = 2000;
        _sseConnected = true;
        final waiter = Completer<void>();
        _streamWaiter = waiter;
        _automationSubscription = stream.listen(
          _handleAutomationEvent,
          onError: (_) {
            _sseConnected = false;
            if (!waiter.isCompleted) waiter.complete();
          },
          onDone: () {
            _sseConnected = false;
            if (!waiter.isCompleted) waiter.complete();
          },
          cancelOnError: true,
        );
        await waiter.future;
      } catch (e) {
        _sseConnected = false;
        debugPrint('Automation SSE stream error: $e');
      }
      if (_disposed) break;
      await Future<void>.delayed(Duration(milliseconds: reconnectDelayMs));
    }
  }

  Future<void> refresh({bool silent = false, bool forceAuth = false}) async {
    if (_refreshing) return;
    if (silent &&
        !forceAuth &&
        _sseConnected &&
        snapshot != null &&
        _lastSnapshotAt != null &&
        DateTime.now().difference(_lastSnapshotAt!) <
            const Duration(seconds: 15)) {
      return;
    }
    _refreshing = true;
    if (!silent) {
      loading = true;
      notifyListeners();
    }
    try {
      if (!backend.connected) {
        await backend.start();
      }
      final shouldRefreshAuth = forceAuth;
      if (shouldRefreshAuth) {
        try {
          await backend.refreshAccountStatus();
        } catch (e) {
          debugPrint('Auth status refresh failed: $e');
          if (!silent) {
            commandMessage = e.toString().replaceFirst('Exception: ', '');
          }
        }
      }
      try {
        snapshot = await backend.loadSnapshot();
      } catch (e) {
        // Re-verify backend lifecycle once if an active connection dropped.
        await backend.start();
        snapshot = await backend.loadSnapshot();
      }
      _lastSnapshotAt = DateTime.now();
      if (snapshot != null) {
        automationNotifier.value = snapshot!.dashboard.automation;
        final recentlyChangedTheme =
            _lastThemeChangeAt != null &&
            DateTime.now().difference(_lastThemeChangeAt!) <
                const Duration(seconds: 8);
        if (recentlyChangedTheme) {
          snapshot!.settings['theme_mode'] = themeMode.key;
          snapshot!.settings['theme'] = themeMode.key.toUpperCase();
        } else {
          final savedTheme =
              (snapshot!.settings['theme_mode'] ?? snapshot!.settings['theme'])
                  ?.toString();
          if (savedTheme != null && savedTheme.isNotEmpty) {
            final mode = AppThemeMode.fromKey(savedTheme);
            if (themeMode != mode) {
              themeMode = mode;
            }
          }
        }
      }
      error = '';
    } catch (exception) {
      error = exception.toString().replaceFirst('Exception: ', '');
      if (snapshot == null && !_disposed) {
        Future<void>.delayed(const Duration(milliseconds: 500), () {
          if (snapshot == null && !_disposed) {
            refresh(silent: true);
          }
        });
      }
    } finally {
      loading = false;
      _refreshing = false;
      notifyListeners();
    }
  }

  Future<void> refreshAccountStatus({bool silent = false}) async =>
      refresh(silent: silent, forceAuth: true);
  Future<bool> saveListingGroup(String name, Map<String, dynamic> data) async =>
      _runCommand(() => backend.saveListingGroup(name, data));
  Future<bool> deleteListingGroup(String name) async =>
      _runCommand(() => backend.deleteListingGroup(name));
  Future<bool> cleanMaintenanceFiles() async =>
      _runCommand(() => backend.cleanMaintenanceFiles());
  Future<Map<String, dynamic>?> selfHealSystem() async {
    if (commandBusy) return null;
    commandBusy = true;
    commandMessage = 'Running system self-healing routine...';
    notifyListeners();
    try {
      final res = await backend.selfHealSystem();
      commandMessage =
          res['summary'] as String? ?? 'System self-healing completed.';
      return res;
    } catch (e) {
      commandMessage = 'Self-healing encountered an error: $e';
      return null;
    } finally {
      commandBusy = false;
      notifyListeners();
    }
  }

  Future<bool> validateStorage() async =>
      _runCommand(() => backend.validateStorage());
  Future<bool> startAutomation([
    Map<String, dynamic> command = const {},
  ]) async => _runCommand(() => backend.startAutomation(command));
  Future<Map<String, dynamic>?> validateAutomation(
    Map<String, dynamic> command,
  ) async {
    if (commandBusy) return null;
    commandBusy = true;
    commandMessage = '';
    notifyListeners();
    try {
      final report = await backend.validateAutomation(command);
      return report;
    } catch (exc) {
      commandMessage = exc.toString().replaceFirst('Exception: ', '');
      return {
        'valid': false,
        'totalChecks': 1,
        'passedChecks': 0,
        'warningChecks': 0,
        'errorChecks': 1,
        'summary': commandMessage,
        'items': [
          {
            'category': 'System',
            'name': 'Validation Error',
            'status': 'error',
            'message': commandMessage,
          },
        ],
      };
    } finally {
      commandBusy = false;
      notifyListeners();
    }
  }

  Future<bool> automationCommand(String action) async =>
      _runCommand(() => backend.automationCommand(action));
  Future<bool> stopAutomation() => automationCommand('stop');
  void toggleTheme([Brightness? currentBrightness]) {
    final currentlyLight = currentBrightness != null
        ? currentBrightness == Brightness.light
        : themeMode == AppThemeMode.light;
    setThemeMode(currentlyLight ? AppThemeMode.dark : AppThemeMode.light);
  }

  Future<bool> saveSettings(
    Map<String, dynamic> settings, {
    String? aiApiKey,
  }) async {
    final savedTheme = (settings['theme_mode'] ?? settings['theme'])
        ?.toString();
    if (savedTheme != null && savedTheme.isNotEmpty) {
      final mode = AppThemeMode.fromKey(savedTheme);
      themeMode = mode;
      _lastThemeChangeAt = DateTime.now();
      if (snapshot != null) {
        snapshot!.settings['theme_mode'] = mode.key;
        snapshot!.settings['theme'] = mode.key.toUpperCase();
      }
      notifyListeners();
    }
    return _runCommand(
      () => backend.saveSettings(settings, aiApiKey: aiApiKey),
    );
  }

  Future<bool> testAi({String? provider, String? apiKey, String? model}) =>
      _runCommand(
        () => backend.testAi(provider: provider, apiKey: apiKey, model: model),
      );
  Future<List<Map<String, dynamic>>?> bulkImproveListings(
    List<Map<String, dynamic>> items,
  ) async {
    if (commandBusy) return null;
    commandBusy = true;
    commandMessage = '';
    notifyListeners();
    try {
      final res = await backend.bulkImproveListings(items);
      final list = res['items'] as List? ?? [];
      return list
          .whereType<Map>()
          .map((e) => Map<String, dynamic>.from(e))
          .toList();
    } catch (e) {
      commandMessage = e.toString().replaceFirst('Bad state: ', '');
      return null;
    } finally {
      commandBusy = false;
      notifyListeners();
    }
  }

  Future<List<String>?> shuffleImages(List<String> images) async {
    try {
      final res = await backend.shuffleImages(images);
      final list = res['images'] as List? ?? [];
      return list.whereType<String>().toList();
    } catch (_) {
      final copy = List<String>.from(images);
      copy.shuffle();
      return copy;
    }
  }

  Future<Map<String, dynamic>?> generateSeoTitles(
    String seedTitle,
    String category, [
    int count = 10,
    String targetCity = '',
  ]) async {
    try {
      return await backend.generateSeoTitles(
        seedTitle: seedTitle,
        category: category,
        count: count,
      );
    } catch (e) {
      commandMessage = 'SEO title generation failed: $e';
      notifyListeners();
      return null;
    }
  }

  Future<Map<String, dynamic>?> generateAiLocations(
    String seedTitle,
    String category, [
    int count = 10,
    String targetCity = '',
  ]) async {
    try {
      return await backend.generateAiLocations(
        seedTitle: seedTitle,
        category: category,
        count: count,
        targetCity: targetCity,
      );
    } catch (_) {
      return null;
    }
  }

  Future<Map<String, dynamic>?> generateFullListingPreview({
    required String subject,
    String category = 'Miscellaneous',
    String condition = 'New',
    String existingDesc = '',
    int count = 10,
    String targetCity = '',
    String price = '',
  }) async {
    try {
      return await backend.generateFullListingPreview(
        subject: subject,
        category: category,
        condition: condition,
        existingDesc: existingDesc,
        count: count,
        targetCity: targetCity,
        price: price,
      );
    } catch (_) {
      return null;
    }
  }

  Future<String?> generateTitle(String seedTitle, String category) async {
    try {
      return await backend.generateTitle(
        seedTitle: seedTitle,
        category: category,
      );
    } catch (_) {
      return null;
    }
  }

  Future<String?> generateDescription(
    String seedTitle,
    String category,
    String condition, [
    String existingDesc = '',
  ]) async {
    try {
      return await backend.generateDescription(
        seedTitle: seedTitle,
        category: category,
        condition: condition,
        existingDescription: existingDesc,
      );
    } catch (_) {
      return null;
    }
  }

  Future<String?> generateTags(String title, String category) async {
    try {
      return await backend.generateTags(title: title, category: category);
    } catch (_) {
      return null;
    }
  }

  Future<List<String>?> generateComments(
    String topic,
    int count,
    String tone,
  ) async {
    try {
      return await backend.generateComments(
        topic: topic,
        count: count,
        tone: tone,
      );
    } catch (_) {
      return null;
    }
  }

  AppThemeMode themeMode = AppThemeMode.dark;
  void setThemeMode(AppThemeMode mode) {
    themeMode = mode;
    _lastThemeChangeAt = DateTime.now();
    if (snapshot != null) {
      snapshot!.settings['theme_mode'] = mode.key;
      snapshot!.settings['theme'] = mode.key.toUpperCase();
    }
    notifyListeners();
    final current = Map<String, dynamic>.from(snapshot?.settings ?? {});
    current['theme_mode'] = mode.key;
    current['theme'] = mode.key.toUpperCase();
    unawaited(backend.saveSettings(current));
  }

  Future<List<Map<String, dynamic>>?> fulfillAllFromFirst({
    required List<Map<String, dynamic>> products,
    String targetCity = '',
  }) async {
    try {
      return await backend.fulfillAllFromFirst(
        products: products,
        targetCity: targetCity,
      );
    } catch (_) {
      return null;
    }
  }

  Future<Map<String, dynamic>?> generate20Variations({
    required Map<String, dynamic> baseItem,
    int count = 20,
    String targetCity = '',
  }) async {
    if (commandBusy) return null;
    commandBusy = true;
    commandMessage = '';
    notifyListeners();
    try {
      final res = await backend.generate20Variations(
        baseItem: baseItem,
        count: count,
        targetCity: targetCity,
      );
      return res;
    } catch (e) {
      commandMessage = e.toString().replaceFirst('Bad state: ', '');
      return null;
    } finally {
      commandBusy = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>?> generateListingFromScratch({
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
  }) async {
    if (commandBusy) return null;
    commandBusy = true;
    commandMessage = '';
    notifyListeners();
    try {
      final res = await backend.generateListingFromScratch(
        category: category,
        keyword: keyword,
        seedTitle: seedTitle,
        seedDescription: seedDescription,
        condition: condition,
        price: price,
        titleCount: titleCount,
        locationCount: locationCount,
        count: count,
        imageFolder: imageFolder,
        targetCity: targetCity,
      );
      return res;
    } catch (e) {
      commandMessage = e.toString().replaceFirst('Bad state: ', '');
      return null;
    } finally {
      commandBusy = false;
      notifyListeners();
    }
  }

  Future<List<String>?> generateListingImages({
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
    try {
      return await backend.generateListingImages(
        title: title,
        category: category,
        description: description,
        location: location,
        customPrompt: customPrompt,
        count: count,
        model: model,
        condition: condition,
        availability: availability,
        price: price,
        visualStyle: visualStyle,
      );
    } catch (_) {
      return null;
    }
  }

  Future<bool> testTts([int? volume]) =>
      _runCommand(() => backend.testTts(volume));
  Future<Map<String, dynamic>> testWebhooks({
    required String telegramToken,
    required String telegramChatId,
    required String discordUrl,
  }) => backend.testWebhooks(
    telegramToken: telegramToken,
    telegramChatId: telegramChatId,
    discordUrl: discordUrl,
  );
  Future<Map<String, dynamic>> getFingerprint() => backend.getFingerprint();
  Future<Map<String, dynamic>> rotateFingerprint([String accountId = '']) =>
      backend.rotateFingerprint(accountId);
  Future<Map<String, dynamic>> importBulkCatalog(String rawData) =>
      backend.importBulkCatalog(rawData);
  Future<Map<String, dynamic>> load30DayAnalytics() =>
      backend.load30DayAnalytics();
  // Auto Reply & CRM Controller Methods
  Future<Map<String, dynamic>> loadAutoReplySnapshot([String? accountId]) =>
      backend.loadAutoReplySnapshot(accountId);
  Future<bool> startAutoReply([List<String>? targetAccounts]) =>
      _runCommand(() => backend.startAutoReply(targetAccounts));
  Future<bool> stopAutoReply() => _runCommand(() => backend.stopAutoReply());
  Future<bool> saveAutoReplySettings(Map<String, dynamic> settings) =>
      _runCommand(() => backend.saveAutoReplySettings(settings));
  Future<bool> saveAccountBusinessProfile(Map<String, dynamic> profile) =>
      _runCommand(() => backend.saveAccountBusinessProfile(profile));
  Future<bool> updateLead({
    required String leadId,
    String? stage,
    String? notes,
  }) => _runCommand(
    () => backend.updateLead(leadId: leadId, stage: stage, notes: notes),
  );
  Future<bool> updateConversation({
    required String threadId,
    String? draft,
    String? state,
  }) => _runCommand(
    () => backend.updateConversation(
      threadId: threadId,
      draft: draft,
      state: state,
    ),
  );
  Future<bool> clearAutoReplyHistory() =>
      _runCommand(() => backend.clearAutoReplyHistory());
  // Ultra AI Tools Controller Methods
  Future<Map<String, dynamic>> generateImageVariations({
    required String sourceImage,
    int count = 20,
    String? outputDir,
  }) => backend.generateImageVariations(
    sourceImage: sourceImage,
    count: count,
    outputDir: outputDir,
  );
  Future<Map<String, dynamic>> scanDuplicateImages(String folderPath) =>
      backend.scanDuplicateImages(folderPath);
  Future<Map<String, dynamic>> spinSpintax({
    required String template,
    int count = 10,
  }) => backend.spinSpintax(template: template, count: count);
  Future<Map<String, dynamic>> generateFancyFonts(String text) =>
      backend.generateFancyFonts(text);
  Future<Map<String, dynamic>> testProxiesList(List<String> proxies) =>
      backend.testProxiesList(proxies);
  Future<Map<String, dynamic>> scoreListingContent(
    Map<String, dynamic> listing,
  ) => backend.scoreListingContent(listing);
  Future<bool> saveAccount(Map<String, dynamic> account) =>
      _runCommand(() => backend.saveAccount(account));
  Future<bool> openAccount(String id) =>
      _runCommand(() => backend.openAccount(id));
  Future<bool> applyAccountSession(String id) =>
      _runCommand(() => backend.applyAccountSession(id));
  Future<bool> deleteAccount(String id) =>
      _runCommand(() => backend.deleteAccount(id));
  Future<bool> duplicateAccount(String id) =>
      _runCommand(() => backend.duplicateAccount(id));
  Future<bool> createAccountGroup(String name) =>
      _runCommand(() => backend.createAccountGroup(name));
  Future<bool> saveCampaign(Map<String, dynamic> campaign) =>
      _runCommand(() => backend.saveCampaign(campaign));
  Future<bool> deleteCampaign(String id) =>
      _runCommand(() => backend.deleteCampaign(id));
  Future<bool> runCampaign(String id) =>
      _runCommand(() => backend.runCampaign(id));
  Future<bool> saveSchedule(Map<String, dynamic> schedule) =>
      _runCommand(() => backend.saveSchedule(schedule));
  Future<bool> deleteSchedule(String id) =>
      _runCommand(() => backend.deleteSchedule(id));
  Future<bool> runSchedule(String id) =>
      _runCommand(() => backend.runScheduleNow(id));
  Future<bool> runTool(Map<String, dynamic> command) =>
      _runCommand(() => backend.runTool(command));
  Future<List<String>> loadLogs() => backend.loadLogs();
  Future<String?> signIn(String email, String password) async {
    commandMessage = '';
    final ok = await _runCommand(() => backend.signIn(email, password));
    final msg = commandMessage;
    return ok
        ? null
        : (msg.isNotEmpty
              ? msg
              : 'Invalid email or password. Please check your credentials.');
  }

  Future<String?> signUp(String name, String email, String password) async {
    commandMessage = '';
    final ok = await _runCommand(() => backend.signUp(name, email, password));
    final msg = commandMessage;
    return ok
        ? null
        : (msg.isNotEmpty ? msg : 'Account creation failed. Please try again.');
  }

  Future<String?> signInWithGoogle() async {
    commandMessage = '';
    final ok = await _runCommand(() => backend.signInWithGoogle());
    final msg = commandMessage;
    return ok
        ? null
        : (msg.isNotEmpty ? msg : 'Google authentication was not completed.');
  }

  Future<bool> signOut() async {
    if (snapshot != null) {
      snapshot = snapshot!.copyWithNoAuth();
      notifyListeners();
    }
    return _runCommand(() => backend.signOut());
  }

  Future<bool> activateDemo([int hours = 24]) =>
      _runCommand(() => backend.activateDemo(hours: hours));
  Future<Map<String, dynamic>> selectPlan(
    String planId,
    String billingCycle,
  ) async {
    final res = await backend.savePlanSelection(planId, billingCycle);
    await refresh(silent: true);
    return res;
  }

  Future<String?> improveListing(String title, String description) async {
    if (commandBusy) return null;
    commandBusy = true;
    commandMessage = '';
    notifyListeners();
    try {
      final result = await backend.improveListing(title, description);
      return '${result['text'] ?? ''}'.trim();
    } catch (exception) {
      commandMessage = exception.toString().replaceFirst('Bad state: ', '');
      return null;
    } finally {
      commandBusy = false;
      notifyListeners();
    }
  }

  bool get isDiagnosticMode => kDiagnosticTester;
  VoidCallback? onHandledDiagnosticError;
  Future<bool> openTestReportFolder() =>
      _runCommand(() => backend.openTestReportFolder());
  Future<String?> exportDiagnosticZip() async {
    if (commandBusy) return null;
    commandBusy = true;
    commandMessage = '';
    notifyListeners();
    try {
      final res = await backend.exportDiagnosticZip();
      return res['zipPath']?.toString();
    } catch (exception) {
      commandMessage = exception.toString().replaceFirst('Bad state: ', '');
      return null;
    } finally {
      commandBusy = false;
      notifyListeners();
    }
  }

  Future<bool> _runCommand(
    Future<Map<String, dynamic>> Function() operation,
  ) async {
    if (commandBusy) return false;
    commandBusy = true;
    commandMessage = '';
    notifyListeners();
    try {
      final res = await operation();
      if (res['ok'] == false || res['error'] != null) {
        final errText = res['message'] ?? res['error'] ?? 'Operation failed.';
        throw StateError(errText.toString());
      }
      await refresh(silent: true);
      return true;
    } catch (exception) {
      commandMessage = exception
          .toString()
          .replaceFirst('Bad state: ', '')
          .replaceFirst('StateError: ', '')
          .replaceFirst('Exception: ', '');
      if (isDiagnosticMode) {
        unawaited(backend.exportDiagnosticZip());
        onHandledDiagnosticError?.call();
      }
      return false;
    } finally {
      commandBusy = false;
      notifyListeners();
    }
  }

  @override
  void dispose() {
    _disposed = true;
    _timer?.cancel();
    _stopAutomationStream();
    automationNotifier.dispose();
    unawaited(backend.close());
    super.dispose();
  }
}
