import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/models/app_snapshot.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/accounts_page.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/campaigns_page.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/command_palette_dialog.dart';

void main() {
  final dummySnapshot = AppSnapshot.fromJson({
    'dashboard': {
      'system': {'cpu_percent': 12.5, 'ram_percent': 44.0},
      'automation': {'running': false, 'status': 'Idle'},
      'metrics': {'total_accounts': 2, 'active_campaigns': 1},
      'accounts': [
        {
          'id': 'acc_1',
          'name': 'Alpha Store',
          'group': 'Retail',
          'proxy': '192.168.1.100:8080',
          'status': 'ready',
          'ready': true,
        },
        {
          'id': 'acc_2',
          'name': 'Beta Store',
          'group': 'Wholesale',
          'proxy': '10.0.0.5:1080',
          'status': 'ready',
          'ready': true,
        },
      ],
      'listing_groups': [
        {'name': 'Electronics', 'item_count': 10},
      ],
    },
    'accounts': [
      {
        'id': 'acc_1',
        'name': 'Alpha Store',
        'group': 'Retail',
        'proxy': '192.168.1.100:8080',
        'status': 'ready',
        'ready': true,
      },
      {
        'id': 'acc_2',
        'name': 'Beta Store',
        'group': 'Wholesale',
        'proxy': '10.0.0.5:1080',
        'status': 'ready',
        'ready': true,
      },
    ],
    'accountGroups': ['Retail', 'Wholesale'],
    'campaigns': [],
    'schedules': [],
    'settings': {},
  });

  group('Command Palette Tests', () {
    testWidgets('renders search box and filters accounts on query', (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      int navigatedTo = -1;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: CommandPaletteDialog(
              snapshot: dummySnapshot,
              onNavigate: (idx) => navigatedTo = idx,
              onExecuteAction: (_) {},
            ),
          ),
        ),
      );

      // Verify header and initial actions
      expect(find.byType(TextField), findsOneWidget);
      expect(find.text('Ping All Proxies'), findsOneWidget);
      expect(find.text('Start Marketplace Listing'), findsOneWidget);

      // Filter by 'Alpha'
      await tester.enterText(find.byType(TextField), 'Alpha');
      await tester.pumpAndSettle();

      // Account Alpha Store should appear
      expect(find.text('Alpha Store'), findsOneWidget);
      expect(find.text('Beta Store'), findsNothing);

      // Tap on Alpha Store item
      await tester.tap(find.text('Alpha Store'));
      await tester.pumpAndSettle();

      // Navigated to Accounts (index 1)
      expect(navigatedTo, 1);
    });

    testWidgets('filters actions and executes selected action', (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      String executedAction = '';

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: CommandPaletteDialog(
              snapshot: dummySnapshot,
              onNavigate: (_) {},
              onExecuteAction: (act) => executedAction = act,
            ),
          ),
        ),
      );

      // Verify actions filter and execute
      await tester.enterText(find.byType(TextField), 'Ping');
      await tester.pumpAndSettle();
      expect(find.text('Ping All Proxies'), findsOneWidget);

      await tester.tap(find.text('Ping All Proxies'));
      await tester.pumpAndSettle();
      expect(executedAction, 'ping_all_proxies');
    });

    testWidgets('keyboard shortcuts modal displays cheatsheet shortcuts', (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: Builder(
              builder: (ctx) => ElevatedButton(
                onPressed: () => showKeyboardShortcutsModal(ctx),
                child: const Text('Show Shortcuts'),
              ),
            ),
          ),
        ),
      );

      await tester.tap(find.text('Show Shortcuts'));
      await tester.pumpAndSettle();

      expect(find.text('Keyboard Shortcuts Cheatsheet'), findsOneWidget);
      expect(find.text('Ctrl + K / Cmd + K'), findsOneWidget);
      expect(find.text('Open Command Palette (Global Search)'), findsOneWidget);
      expect(find.text('Esc'), findsOneWidget);
      expect(find.text('Got it'), findsOneWidget);

      await tester.tap(find.text('Got it'));
      await tester.pumpAndSettle();
      expect(find.text('Keyboard Shortcuts Cheatsheet'), findsNothing);
    });
  });

  group('Bulk Import & Export in AccountsPage Tests', () {
    testWidgets('opens bulk import dialog and parses CSV input', (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      final savedPayloads = <Map<String, dynamic>>[];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AccountsPage(
              accounts: dummySnapshot.accounts,
              groups: const ['Retail', 'Wholesale'],
              busy: false,
              message: '',
              onSave: (acc) async {
                savedPayloads.add(acc);
                return true;
              },
              onDelete: (_) async => true,
              onCreateGroup: (_) async => true,
            ),
          ),
        ),
      );

      // Find Import and Export buttons in header
      expect(find.text('Import'), findsOneWidget);
      expect(find.text('Export'), findsOneWidget);

      // Tap Import button
      await tester.tap(find.text('Import'));
      await tester.pumpAndSettle();

      expect(find.text('Bulk Import Facebook Accounts'), findsOneWidget);

      // Find dialog textfield
      final dialogTextField = find.descendant(
        of: find.byType(AlertDialog),
        matching: find.byType(TextField),
      );
      expect(dialogTextField, findsOneWidget);

      // Enter sample CSV data
      const csvData = '''
Gamma Store,Retail,socks5://1.2.3.4:1080,c_user=10001
Delta Store,Wholesale,http://5.6.7.8:8080,c_user=10002
''';
      await tester.enterText(dialogTextField, csvData);
      await tester.pumpAndSettle();

      // Tap Parse & Preview
      expect(find.text('Parse & Preview'), findsOneWidget);
      await tester.tap(find.text('Parse & Preview'));
      await tester.pumpAndSettle();

      // Tap Import button in dialog
      final importAction = find.widgetWithText(FilledButton, 'Import (2)');
      expect(importAction, findsOneWidget);
      await tester.tap(importAction);
      await tester.pumpAndSettle();

      // Verify onSave was called with both parsed accounts
      expect(savedPayloads.length, 2);
      expect(savedPayloads[0]['name'], 'Gamma Store');
      expect(savedPayloads[0]['group'], 'Retail');
      expect(savedPayloads[0]['proxy'], 'socks5://1.2.3.4:1080');
      expect(savedPayloads[1]['name'], 'Delta Store');
      expect(savedPayloads[1]['group'], 'Wholesale');
    });

    testWidgets('opens bulk export dialog with format switches', (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AccountsPage(
              accounts: dummySnapshot.accounts,
              groups: const ['Retail', 'Wholesale'],
              busy: false,
              message: '',
              onSave: (_) async => true,
              onDelete: (_) async => true,
              onCreateGroup: (_) async => true,
            ),
          ),
        ),
      );

      // Tap Export button
      await tester.tap(find.text('Export'));
      await tester.pumpAndSettle();

      expect(find.text('Export Accounts Fleet'), findsOneWidget);
      expect(find.text('CSV Format'), findsOneWidget);
      expect(find.text('JSON Format'), findsOneWidget);
      expect(find.text('Include Session Cookies'), findsOneWidget);
      expect(find.text('Copy to Clipboard'), findsOneWidget);
      expect(find.text('Close'), findsOneWidget);

      await tester.tap(find.text('Close'));
      await tester.pumpAndSettle();
      expect(find.text('Export Accounts Fleet'), findsNothing);
    });
  });

  group('Campaign Schedule Anti-Collision Telemetry Tests', () {
    testWidgets('shows Safe telemetry when schedules have distinct runtimes and proxies', (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      final safeCampaigns = [
        const CampaignRecord(
          id: 'camp_1',
          name: 'Morning Campaign',
          mode: 'old_listings',
          accountIds: ['acc_1'],
          groupName: 'Retail',
          locations: ['New York'],
          enabled: true,
          status: 'idle',
          lastRun: '',
          nextRun: '',
          successCount: 0,
          failureCount: 0,
          attentionCount: 0,
        ),
      ];

      final safeSchedules = [
        const ScheduleRecord(
          id: 'sched_1',
          name: 'Daily 09:00 Run',
          campaignId: 'camp_1',
          scheduleType: 'daily',
          targetDate: '',
          targetTime: '09:00',
          weekdays: [1, 2, 3, 4, 5],
          timezone: 'America/New_York',
          enabled: true,
          lastRun: '',
          nextRun: '',
          lastResult: '',
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: CampaignsPage(
              campaigns: safeCampaigns,
              schedules: safeSchedules,
              accounts: dummySnapshot.accounts, // Distinct proxies
              listingGroups: const ['Retail'],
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

      // Telemetry Safe badge and banner
      expect(find.text('Schedule Anti-Collision Telemetry: Safe'), findsOneWidget);
      expect(find.text('OPTIMAL'), findsOneWidget);
    });

    testWidgets('shows Warning telemetry when accounts share identical proxies or runtimes overlap', (tester) async {
      await tester.binding.setSurfaceSize(const Size(1440, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      const collidingAccounts = [
        AccountSummary(
          id: 'acc_a',
          name: 'Shop A',
          group: 'Retail',
          loginMethod: 'cookies',
          status: 'ready',
          lastActivity: '',
          ready: true,
          blocked: false,
          restriction: '',
          proxy: '45.12.34.56:8080', // Shared proxy
        ),
        AccountSummary(
          id: 'acc_b',
          name: 'Shop B',
          group: 'Retail',
          loginMethod: 'cookies',
          status: 'ready',
          lastActivity: '',
          ready: true,
          blocked: false,
          restriction: '',
          proxy: '45.12.34.56:8080', // Shared proxy
        ),
      ];

      final collidingSchedules = [
        const ScheduleRecord(
          id: 'sched_1',
          name: 'Morning Run 1',
          campaignId: 'camp_1',
          scheduleType: 'daily',
          targetDate: '',
          targetTime: '10:00', // Colliding time
          weekdays: [1],
          timezone: 'UTC',
          enabled: true,
          lastRun: '',
          nextRun: '',
          lastResult: '',
        ),
        const ScheduleRecord(
          id: 'sched_2',
          name: 'Morning Run 2',
          campaignId: 'camp_2',
          scheduleType: 'daily',
          targetDate: '',
          targetTime: '10:00', // Colliding time
          weekdays: [1],
          timezone: 'UTC',
          enabled: true,
          lastRun: '',
          nextRun: '',
          lastResult: '',
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: CampaignsPage(
              campaigns: const [],
              schedules: collidingSchedules,
              accounts: collidingAccounts,
              listingGroups: const ['Retail'],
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

      // Warning alert should trigger
      expect(find.text('ATTENTION'), findsOneWidget);
      expect(find.textContaining('Anti-Collision Alert: 2 potential conflict(s) detected'), findsOneWidget);
    });
  });
}
