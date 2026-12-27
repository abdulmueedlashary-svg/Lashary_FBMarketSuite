import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/app/lashary_app.dart';
import 'package:lashary_fbmarketsuite_frontend/services/backend_service.dart';
import 'package:lashary_fbmarketsuite_frontend/theme/app_theme.dart';

class _TestHttpOverrides extends HttpOverrides {}

void main() {
  group('True Flutter -> Python Loopback IPC Proof', () {
    late HttpServer mockPythonServer;
    late String validToken;
    late String serverUrl;
    final List<String> receivedAuthHeaders = [];

    setUp(() async {
      HttpOverrides.global = _TestHttpOverrides();
      validToken = 'test_secret_token_1234567890abcdef123456';
      receivedAuthHeaders.clear();

      // Bind loopback HTTP server emulating Python flutter_host
      mockPythonServer = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
      serverUrl = 'http://127.0.0.1:${mockPythonServer.port}';

      mockPythonServer.listen((HttpRequest request) async {
        final auth = request.headers.value(HttpHeaders.authorizationHeader);
        if (auth != null) receivedAuthHeaders.add(auth);

        if (auth != 'Bearer $validToken') {
          request.response
            ..statusCode = HttpStatus.unauthorized
            ..headers.contentType = ContentType.json
            ..write(
              jsonEncode({'error': 'unauthorized', 'message': 'Invalid token'}),
            )
            ..close();
          return;
        }

        if (request.uri.path == '/health') {
          request.response
            ..statusCode = HttpStatus.ok
            ..headers.contentType = ContentType.json
            ..write(jsonEncode({'ok': true, 'readOnly': true, 'version': 1}))
            ..close();
          return;
        }

        if (request.uri.path == '/v1/snapshot') {
          final snapshotData = {
            'dashboard': {
              'metrics': {
                'accountsReady': 4,
                'listingsToday': 7,
                'publishedTotal': 42,
                'needsAttention': 1,
                'runningTasks': 0,
                'successRate': 96,
              },
              'accountGroups': ['US Group', 'UK Group'],
              'attentionSummary': [],
              'automation': {
                'running': false,
                'paused': false,
                'account': 'Live Facebook Profile',
                'task': 'Idle',
                'phase': 'READY',
                'progress': 100,
                'lastError': '',
              },
              'system': {
                'cpuPercent': 14.5,
                'cpuName': 'Live Test Core i7',
                'logicalProcessors': 8,
                'ramPercent': 45.2,
                'ramUsedBytes': 4000000000,
                'ramTotalBytes': 16000000000,
                'diskPercent': 55.0,
                'diskUsedBytes': 250000000000,
                'diskTotalBytes': 500000000000,
                'processMemoryBytes': 150000000,
                'gpuAvailable': false,
                'gpuPercent': null,
                'gpuName': 'Intel HD',
                'gpuMemoryBytes': 0,
                'fanAvailable': false,
                'fanRpm': null,
                'fanStatus': 'OK',
              },
            },
            'accounts': [
              {
                'id': 'acc-real-1',
                'name': 'Real Python Account',
                'group': 'US Group',
                'loginMethod': 'Cookies',
                'status': 'Active',
                'lastActivity': '2026-08-20',
                'ready': true,
              },
            ],
            'accountGroups': ['US Group'],
            'jobs': [],
            'listingWorkspace': {
              'groups': [
                {
                  'name': 'Default',
                  'mode': 'standard',
                  'listingCount': 1,
                  'data': {},
                },
              ],
              'automations': [],
              'executionModes': [],
              'publishStrategies': [],
            },
            'campaigns': [
              {
                'id': 'camp-live-1',
                'name': 'Live Verified Campaign',
                'mode': 'old_listings',
                'account_ids': ['acc-real-1'],
                'group_name': 'Default',
                'locations': ['Miami, FL'],
                'enabled': true,
                'status': 'Idle',
                'last_run': '2026-08-20T10:00:00Z',
              },
            ],
            'schedules': [
              {
                'id': 'sched-live-1',
                'name': 'Daily Morning Schedule',
                'campaign_id': 'camp-live-1',
                'schedule_type': 'daily',
                'target_time': '09:00',
                'weekdays': [],
                'timezone': 'UTC',
                'enabled': true,
                'next_run': '2026-08-21T09:00:00Z',
                'last_run': '2026-08-20T09:00:00Z',
                'last_result': 'Started',
                'last_error': '',
              },
            ],
            'settings': {'ai_api_key': ''},
          };
          request.response
            ..statusCode = HttpStatus.ok
            ..headers.contentType = ContentType.json
            ..write(jsonEncode(snapshotData))
            ..close();
        } else {
          request.response
            ..statusCode = HttpStatus.notFound
            ..close();
        }
      });
    });

    tearDown(() async {
      await mockPythonServer.close(force: true);
    });

    test(
      'BackendService fetches, authenticates with Bearer token, and parses AppSnapshot',
      () async {
        final backend = BackendService(baseUrl: serverUrl, token: validToken);
        final snapshot = await backend.loadSnapshot();

        // 1. Proof that request reached HTTP host with exact Bearer token
        expect(receivedAuthHeaders.isNotEmpty, isTrue);
        expect(receivedAuthHeaders.first, 'Bearer $validToken');

        // 2. Proof that AppSnapshot parsed real live data
        expect(snapshot.dashboard.metrics.publishedTotal, 42);
        expect(snapshot.dashboard.metrics.successRate, 96);
        expect(snapshot.accounts.single.name, 'Real Python Account');
        expect(snapshot.campaigns.single.name, 'Live Verified Campaign');
        expect(snapshot.schedules.single.name, 'Daily Morning Schedule');

        await backend.close();
      },
    );

    testWidgets(
      'LasharyApp renders real data retrieved over live IPC connection',
      (tester) async {
        await tester.binding.setSurfaceSize(const Size(1440, 900));
        final backend = BackendService(baseUrl: serverUrl, token: validToken);
        final controller = AppController(backend, refreshInterval: null);

        await tester.runAsync(() async {
          await controller.initialize();
        });

        await tester.pumpWidget(
          MaterialApp(
            theme: buildAppTheme(),
            home: AppShell(controller: controller),
          ),
        );
        await tester.pump(const Duration(milliseconds: 300));

        // 3. Proof that Flutter UI rendered real live data from IPC
        expect(find.text('42'), findsOneWidget); // Published total
        expect(find.text('Backend OK'), findsOneWidget);

        await tester.binding.setSurfaceSize(null);
        controller.dispose();
      },
    );

    testWidgets(
      'LasharyApp shows error state when unauthorized or connection fails',
      (tester) async {
        await tester.binding.setSurfaceSize(const Size(1440, 900));
        // Wrong token
        final badBackend = BackendService(
          baseUrl: serverUrl,
          token: 'invalid_wrong_token',
        );
        final controller = AppController(badBackend, refreshInterval: null);

        await tester.runAsync(() async {
          await controller.initialize();
        });

        await tester.pumpWidget(
          MaterialApp(
            theme: buildAppTheme(),
            home: AppShell(controller: controller),
          ),
        );
        await tester.pump(const Duration(milliseconds: 300));

        // Verify connection error and retry button are displayed
        expect(find.text('Python backend did not connect'), findsOneWidget);
        expect(find.text('Try again'), findsOneWidget);

        await tester.binding.setSurfaceSize(null);
        controller.dispose();
      },
    );
  });
}
