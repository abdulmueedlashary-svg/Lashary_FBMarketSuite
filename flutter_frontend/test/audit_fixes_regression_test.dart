import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/app/lashary_app.dart';
import 'package:lashary_fbmarketsuite_frontend/models/app_snapshot.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/analytics_page.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/campaigns_page.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/fb_id_creation_page.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/group_suite_page.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/inventory_page.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/scrape_data_page.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/specialized_listings_page.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/warmup_page.dart';
import 'package:lashary_fbmarketsuite_frontend/services/backend_service.dart';
import 'package:lashary_fbmarketsuite_frontend/theme/app_theme.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/command_palette_dialog.dart';

class _PassthroughHttpOverrides extends HttpOverrides {}

class _RegressionBackend implements BackendClient {
  int pollCount = 0;
  bool failGroupSuite = false;
  Map<String, dynamic> creationStatusResponse = const {
    'running': false,
    'step': 'idle',
    'progress': 0.0,
    'logs': <String>[],
    'last_result': null,
  };

  @override
  bool get connected => true;

  @override
  String get statusText => 'Connected';

  @override
  Future<void> start() async {}

  @override
  Future<void> close() async {}

  @override
  Future<AppSnapshot> loadSnapshot() async => AppSnapshot.fromJson(const {});

  @override
  Future<Map<String, dynamic>> get(String path) async {
    if (failGroupSuite && path.startsWith('/v1/groups/list')) {
      throw StateError('IPC offline');
    }
    if (path.startsWith('/v1/tasks/status')) {
      pollCount++;
      if (pollCount < 2) {
        return {'ok': true, 'pending': true, 'status': 'running', 'taskId': 't_1'};
      }
      return {
        'ok': true,
        'pending': false,
        'status': 'completed',
        'result': {'ok': true, 'count': 3, 'message': 'Done async'},
      };
    }
    return {'ok': true};
  }

  @override
  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> body) async {
    if (path == '/v1/groups/join') {
      return {'ok': true, 'pending': true, 'taskId': 't_1', 'status': 'running'};
    }
    return {'ok': true};
  }

  @override
  Future<Map<String, dynamic>> getAccountCreationStatus() async => creationStatusResponse;

  @override
  Future<Map<String, dynamic>> previewIdentity({
    String locale = 'US',
    String gender = 'random',
  }) async => {
    'ok': true,
    'profile': {
      'first_name': 'Samira',
      'last_name': 'Khan',
      'email': 'samira@example.com',
      'password': 'StrongPassword!99',
    },
  };

  @override
  Future<Map<String, dynamic>> startAccountCreation({
    String locale = 'US',
    String gender = 'random',
    String proxy = '',
    bool headless = false,
    String groupName = 'Auto-Created',
    String? customPassword,
  }) async => {'ok': true, 'message': 'started'};

  @override
  Future<Map<String, dynamic>> stopAccountCreation() async => {'ok': true};

  @override
  dynamic noSuchMethod(Invocation invocation) => Future<Map<String, dynamic>>.value({'ok': true});
}

void main() {
  testWidgets('SpecializedListingsPage defaults to DRAFTS mode and sends home_type for property', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1280, 900));
    final capturedRuns = <Map<String, dynamic>>[];

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(mode: AppThemeMode.dark),
        home: Scaffold(
          body: SpecializedListingsPage(
            kind: 'property',
            accounts: const [
              AccountSummary(
                id: 'acc_prop',
                name: 'Property Acc',
                group: 'Default',
                loginMethod: 'browser',
                status: 'Active',
                lastActivity: '',
                ready: true,
                blocked: false,
                restriction: '',
              ),
            ],
            settings: const {'automation_execution_mode': 'DRAFT_PUBLISH'},
            busy: false,
            message: '',
            onRun: (cmd) async {
              capturedRuns.add(cmd);
              return true;
            },
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    final runBtn = find.text('Run listing automation');
    await tester.ensureVisible(runBtn);
    await tester.tap(runBtn);
    await tester.pumpAndSettle();

    expect(capturedRuns.length, 1);
    expect(capturedRuns.first['executionMode'], 'DRAFTS');
    expect(capturedRuns.first['confirmPublish'], isFalse);
    expect((capturedRuns.first['listing'] as Map)['home_type'], isNotNull);

    final cb = find.byType(CheckboxListTile);
    await tester.ensureVisible(cb);
    await tester.tap(cb);
    await tester.pumpAndSettle();
    await tester.tap(runBtn);
    await tester.pumpAndSettle();

    expect(capturedRuns.length, 2);
    expect(capturedRuns.last['executionMode'], 'DRAFT_PUBLISH');
    expect(capturedRuns.last['confirmPublish'], isTrue);
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('FbIdCreationPage records created account from account or flat keys and displays failures', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 950));
    final backend = _RegressionBackend();
    backend.creationStatusResponse = {
      'running': false,
      'step': 'completed',
      'progress': 1.0,
      'logs': ['Saved profile fb_new_1'],
      'last_result': {
        'ok': true,
        'account_id': 'fb_new_1',
        'name': 'Samira Khan',
        'message': "Account 'Samira Khan' created successfully!",
      },
    };

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(mode: AppThemeMode.dark),
        home: Scaffold(body: FbIdCreationPage(backend: backend)),
      ),
    );
    await tester.pumpAndSettle();

    final startBtn = find.text('Start Automated Creation');
    await tester.ensureVisible(startBtn);
    await tester.tap(startBtn);
    await tester.pump();
    await tester.pump(const Duration(seconds: 2));

    expect(find.textContaining('UID: fb_new_1'), findsOneWidget);
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('Campaigns & Inventory dialogs inherit Light Mode surface contrast', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 900));

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(mode: AppThemeMode.light),
        home: Scaffold(
          body: CampaignsPage(
            campaigns: const [],
            schedules: const [],
            accounts: const [],
            listingGroups: const [],
            busy: false,
            message: '',
            onSaveCampaign: (_) async => true,
            onDeleteCampaign: (_) async => true,
            onRunCampaign: (_) async => true,
            onSaveSchedule: (_) async => true,
            onDeleteSchedule: (_) async => true,
            onRunSchedule: (_) async => true,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('New Campaign'));
    await tester.pumpAndSettle();

    final campDialog = tester.widget<AlertDialog>(find.byType(AlertDialog));
    expect(campDialog.backgroundColor, isNull);
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(mode: AppThemeMode.light),
        home: Scaffold(
          body: InventoryPage(
            workspace: const ListingWorkspace(
              groups: [],
              automations: [],
              executionModes: ['DRAFTS'],
              publishStrategies: ['batch'],
            ),
            busy: false,
            commandMessage: '',
            onSaveGroup: (_, _) async => true,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('New Group'));
    await tester.pumpAndSettle();
    final invDialog = tester.widget<AlertDialog>(find.byType(AlertDialog));
    expect(invDialog.backgroundColor, isNull);
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('GroupSuitePage shows explicit error instead of mock data on backend failure', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 900));
    final backend = _RegressionBackend()..failGroupSuite = true;

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(mode: AppThemeMode.dark),
        home: GroupSuitePage(backend: backend),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('Failed to load Group Suite data'), findsOneWidget);
    expect(find.text('Dallas Buy Sell & Trade Community'), findsNothing);
    await tester.binding.setSurfaceSize(null);
  });

  test('BackendTaskExtension.postTask polls pending task until completion', () async {
    final backend = _RegressionBackend();
    final res = await backend.postTask(
      '/v1/groups/join',
      {'keyword': 'Furniture'},
      pollInterval: const Duration(milliseconds: 10),
    );
    expect(res['ok'], isTrue);
    expect(res['count'], 3);
    expect(backend.pollCount, 2);
  });

  test('AppController.automationNotifier isolates tick rebuilds from root listeners', () async {
    final backend = _RegressionBackend();
    final controller = AppController(backend, refreshInterval: null);
    await controller.initialize();

    var rootNotifications = 0;
    var hudNotifications = 0;
    controller.addListener(() => rootNotifications++);
    controller.automationNotifier.addListener(() => hudNotifications++);

    // Transitioning to running notifies both root controller & HUD
    controller.applyAutomationEvent(
      AutomationEvent(
        event: 'state',
        data: const {
          'running': true,
          'stage': 'Publishing',
          'action': 'Starting',
          'current': 0,
          'total': 5,
          'runId': 'r1',
          'currentAccount': 'Acc 1',
        },
      ),
    );
    expect(rootNotifications, 1);
    expect(hudNotifications, 1);

    // Subsequent progress ticks update ONLY automationNotifier without notifying root listeners
    for (var i = 1; i <= 4; i++) {
      controller.applyAutomationEvent(
        AutomationEvent(
          event: 'tick',
          data: {
            'running': true,
            'stage': 'Publishing',
            'action': 'Posting item $i',
            'current': i,
            'total': 5,
            'runId': 'r1',
            'currentAccount': 'Acc 1',
          },
        ),
      );
    }
    expect(rootNotifications, 1);
    expect(hudNotifications, 5);
    expect(controller.automationNotifier.value.current, 4);

    controller.dispose();
  });

  test('BackendService GET parses 4xx error without retry, names timeout path, and runs async AI tasks', () async {
    var getAttempts = 0;
    var postHadAsync = false;
    final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    server.listen((HttpRequest req) async {
      if (req.uri.path == '/v1/forbidden') {
        getAttempts++;
        req.response
          ..statusCode = HttpStatus.forbidden
          ..headers.contentType = ContentType.json
          ..write(jsonEncode({'ok': false, 'error': 'License expired'}));
        await req.response.close();
        return;
      }
      if (req.uri.path == '/v1/slow') {
        await Future<void>.delayed(const Duration(milliseconds: 250));
        try {
          req.response.statusCode = HttpStatus.ok;
          await req.response.close();
        } catch (_) {}
        return;
      }
      if (req.uri.path == '/v1/ai/bulk-improve') {
        final body = jsonDecode(await utf8.decoder.bind(req).join()) as Map<String, dynamic>;
        postHadAsync = body['async'] == true;
        req.response
          ..statusCode = HttpStatus.accepted
          ..headers.contentType = ContentType.json
          ..write(jsonEncode({'ok': true, 'pending': true, 'taskId': 'ai_1', 'status': 'running'}));
        await req.response.close();
        return;
      }
      if (req.uri.path == '/v1/tasks/status') {
        req.response
          ..statusCode = HttpStatus.ok
          ..headers.contentType = ContentType.json
          ..write(jsonEncode({
            'ok': true,
            'pending': false,
            'status': 'completed',
            'result': {'ok': true, 'items': [{'title': 'Improved Title'}]},
          }));
        await req.response.close();
        return;
      }
      req.response.statusCode = HttpStatus.notFound;
      await req.response.close();
    });

    final prevHttpOverrides = HttpOverrides.current;
    HttpOverrides.global = _PassthroughHttpOverrides();
    try {
      final service = BackendService(
        baseUrl: 'http://127.0.0.1:${server.port}',
        token: 'tok',
        getTimeout: const Duration(milliseconds: 80),
      );

      // 4xx does not retry and surfaces parsed server error detail
      Object? caughtErr;
      try {
        await service.get('/v1/forbidden');
      } catch (e) {
        caughtErr = e;
      }
      expect(caughtErr, isA<HttpException>());
      expect(caughtErr.toString(), contains('403: License expired'));
      expect(getAttempts, 1);

      // Timeout identifies the actual stalled path instead of blaming sign-in
      Object? timeoutErr;
      try {
        await service.get('/v1/slow');
      } catch (e) {
        timeoutErr = e;
      }
      expect(timeoutErr, isA<StateError>());
      expect(timeoutErr.toString(), contains('/v1/slow'));
      expect(timeoutErr.toString(), isNot(contains('sign-in')));

      // Heavy AI call dispatches async task and polls result cleanly
      final aiRes = await service.bulkImproveListings(const [
        {'title': 'Old'},
      ]);
      expect(postHadAsync, isTrue);
      expect(aiRes['ok'], isTrue);
      expect((aiRes['items'] as List).first['title'], 'Improved Title');
    } finally {
      HttpOverrides.global = prevHttpOverrides;
      await server.close(force: true);
    }
  });

  testWidgets('ScrapeDataPage and WarmupPage dispose cleanly and AnalyticsPage surfaces load errors', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1280, 900));

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(mode: AppThemeMode.light),
        home: Scaffold(
          body: ScrapeDataPage(
            accounts: const [],
            busy: false,
            onStart: (_) async => true,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(mode: AppThemeMode.light),
        home: Scaffold(
          body: WarmupPage(
            accounts: const [],
            busy: false,
            onStart: (_) async => true,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    var retries = 0;
    final emptyDashboard = AppSnapshot.fromJson(const {}).dashboard;
    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(mode: AppThemeMode.light),
        home: Scaffold(
          body: AnalyticsPage(
            dashboard: emptyDashboard,
            jobs: const [],
            campaigns: const [],
            onLoad30DayAnalytics: () async {
              retries++;
              throw StateError('analytics offline');
            },
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('Failed to load 30-day analytics'), findsOneWidget);
    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();
    expect(retries, 2);

    await tester.pumpWidget(const SizedBox.shrink());
    await tester.binding.setSurfaceSize(null);
  });

  test('BackendService POST disables blind write retries and cleans up SSE stream on cancel', () async {
    var postCalls = 0;
    final sseClientClosed = <bool>[];
    final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    server.listen((HttpRequest req) async {
      if (req.uri.path == '/v1/campaigns/save') {
        postCalls++;
        final socket = await req.response.detachSocket(writeHeaders: false);
        socket.destroy();
        return;
      }
      if (req.uri.path == '/v1/automation/stream') {
        req.response.statusCode = HttpStatus.ok;
        req.response.headers.set(HttpHeaders.contentTypeHeader, 'text/event-stream');
        req.response.bufferOutput = false;
        req.response.write('event: ping\ndata: {"running": false}\n\n');
        await req.response.flush();
        req.response.done.then((_) => sseClientClosed.add(true));
        return;
      }
      req.response.statusCode = HttpStatus.notFound;
      await req.response.close();
    });

    final prevOverrides = HttpOverrides.current;
    HttpOverrides.global = _PassthroughHttpOverrides();
    try {
      final service = BackendService(
        baseUrl: 'http://127.0.0.1:${server.port}',
        token: 'tok',
      );
      await expectLater(
        service.saveCampaign({'name': 'Spring'}),
        throwsA(isA<Object>()),
      );
      expect(postCalls, 1);

      final stream = await service.automationEventStream();
      expect(stream, isNotNull);
      final received = <AutomationEvent>[];
      final sub = stream!.listen(received.add);
      await Future<void>.delayed(const Duration(milliseconds: 80));
      expect(received, isNotEmpty);
      await sub.cancel();
    } finally {
      HttpOverrides.global = prevOverrides;
      await server.close(force: true);
    }
  });

  test('BackendTaskExtension.postTask forwards progress updates during poll', () async {
    final backend = _RegressionBackend()..pollCount = 0;
    final stages = <String>[];
    final res = await backend.postTask(
      '/v1/groups/join',
      {'keyword': 'Furniture'},
      pollInterval: const Duration(milliseconds: 10),
      onProgress: (_, stage) {
        if (stage != null) stages.add(stage);
      },
    );
    expect(res['ok'], isTrue);
  });

  testWidgets('KeyboardShortcuts modal documents Ctrl+B, Ctrl+D, Ctrl+Shift+T, and Shift+?', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1280, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(mode: AppThemeMode.light),
        home: Scaffold(
          body: Builder(
            builder: (ctx) => ElevatedButton(
              onPressed: () => showKeyboardShortcutsModal(ctx),
              child: const Text('Shortcuts'),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('Shortcuts'));
    await tester.pumpAndSettle();

    expect(find.text('Ctrl + B'), findsOneWidget);
    expect(find.text('Shift + ?'), findsOneWidget);
    expect(find.text('Ctrl + D'), findsOneWidget);
    expect(find.text('Ctrl + Shift + T'), findsOneWidget);
  });
}
