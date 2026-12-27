import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/models/app_snapshot.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/accounts_page.dart';
import 'package:lashary_fbmarketsuite_frontend/theme/app_theme.dart';

void main() {
  group('AccountTrustInfo Unit Tests', () {
    test('computes restricted profile for blocked account', () {
      const blockedAccount = AccountSummary(
        id: 'acc_blocked',
        name: 'Blocked Profile',
        group: 'Group 1',
        loginMethod: 'cookies',
        status: 'blocked',
        lastActivity: '2026-09-01T10:00:00',
        ready: false,
        blocked: true,
        restriction: 'Checkpoint',
      );

      final trust = AccountTrustInfo.compute(blockedAccount);
      expect(trust.stage, 'restricted');
      expect(trust.dailyCap, 0);
      expect(trust.score, 12);
    });

    test('computes warmup profile for new unverified account', () {
      const newAccount = AccountSummary(
        id: 'acc_new',
        name: 'New Profile',
        group: 'Group 1',
        loginMethod: '',
        status: 'pending',
        lastActivity: '',
        ready: false,
        blocked: false,
        restriction: '',
        proxy: '',
      );

      final trust = AccountTrustInfo.compute(newAccount);
      expect(trust.stage, 'warmup');
      expect(trust.dailyCap, 5);
      expect(trust.score, lessThan(40));
    });

    test('computes mature profile for verified account with proxy, cookies, and activity', () {
      const matureAccount = AccountSummary(
        id: 'acc_mature',
        name: 'Veteran Profile',
        group: 'Production',
        loginMethod: 'cookies',
        status: 'ready',
        lastActivity: '2026-09-13T12:00:00',
        ready: true,
        blocked: false,
        restriction: '',
        cUser: '1000847291',
        cookies: 'c_user=1000847291; xs=abc',
        proxy: 'socks5://user:pass@1.2.3.4:1080',
        proxyEnabled: true,
      );

      final trust = AccountTrustInfo.compute(matureAccount);
      expect(trust.stage, 'mature');
      expect(trust.dailyCap, 25);
      expect(trust.score, greaterThanOrEqualTo(80));
    });
  });

  group('AccountsPage Proxy Batch Ping & Trust Meter Widget Tests', () {
    final testAccounts = [
      const AccountSummary(
        id: 'acc_1',
        name: 'Alpha Profile',
        group: 'Main',
        loginMethod: 'cookies',
        status: 'ready',
        lastActivity: '2026-09-12T14:30:00',
        ready: true,
        blocked: false,
        restriction: '',
        proxy: 'socks5://127.0.0.1:1080',
        proxyEnabled: true,
        proxyType: 'SOCKS5',
        cUser: '10001',
      ),
      const AccountSummary(
        id: 'acc_2',
        name: 'Beta Profile',
        group: 'Main',
        loginMethod: 'cookies',
        status: 'ready',
        lastActivity: '2026-09-11T11:00:00',
        ready: true,
        blocked: false,
        restriction: '',
        proxy: 'http://127.0.0.1:8080',
        proxyEnabled: true,
        proxyType: 'HTTP',
      ),
      const AccountSummary(
        id: 'acc_3',
        name: 'Gamma Profile',
        group: 'Secondary',
        loginMethod: 'cookies',
        status: 'pending',
        lastActivity: '',
        ready: false,
        blocked: false,
        restriction: '',
        proxy: '',
        proxyEnabled: false,
      ),
    ];

    testWidgets('renders Ping All button, trust meter, and executes batch diagnostic', (tester) async {
      tester.view.physicalSize = const Size(1440, 900);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() => tester.view.resetPhysicalSize());

      final testedAccountIds = <String>[];
      int? navigatedIndex;

      await tester.pumpWidget(
        MaterialApp(
          theme: buildAppTheme(),
          home: Scaffold(
            body: AccountsPage(
              accounts: testAccounts,
              groups: const ['Main', 'Secondary'],
              busy: false,
              message: '',
              onSave: (_) async => true,
              onDelete: (_) async => true,
              onCreateGroup: (_) async => true,
              onNavigate: (index) => navigatedIndex = index,
              onTestProxy: (accId) async {
                testedAccountIds.add(accId);
                if (accId == 'acc_1') {
                  return {
                    'ok': true,
                    'latency_ms': 95,
                    'ip': '1.2.3.4',
                    'country': 'US',
                  };
                } else {
                  return {
                    'ok': false,
                    'latency_ms': 0,
                    'message': 'Cannot reach proxy gateway',
                  };
                }
              },
            ),
          ),
        ),
      );

      // Verify header and Ping All Proxies button
      expect(find.text('Ping All Proxies'), findsOneWidget);
      expect(find.text('Alpha Profile'), findsOneWidget);
      expect(find.text('Beta Profile'), findsOneWidget);

      // Verify Trust meters rendered on cards
      expect(find.textContaining('Cap:'), findsWidgets);

      // Trigger Batch Proxy Ping
      await tester.tap(find.text('Ping All Proxies'));
      await tester.pump();
      await tester.pumpAndSettle();

      // Verify both proxy-enabled accounts were tested (acc_1 and acc_2, but not acc_3)
      expect(testedAccountIds, containsAll(['acc_1', 'acc_2']));
      expect(testedAccountIds.contains('acc_3'), isFalse);

      // Verify semantic latency badge updated for fast/optimal proxy
      expect(find.textContaining('95ms Optimal'), findsOneWidget);
      // Verify offline badge updated for failed proxy
      expect(find.textContaining('Port Offline'), findsOneWidget);

      // Open Trust & Health Meter sheet by tapping the trust pill of Alpha Profile
      final trustPill = find.byWidgetPredicate(
        (widget) => widget is Text && widget.data != null && widget.data!.contains('Mature'),
      );
      expect(trustPill, findsWidgets);
      await tester.tap(trustPill.first);
      await tester.pumpAndSettle();

      // Verify Account Health & Trust Meter dialog is opened
      expect(find.text('Account Health & Trust Meter'), findsOneWidget);
      expect(find.text('HEALTH FACTORS & SAFETY CHECKS'), findsOneWidget);
      expect(find.text('Start Warm-Up Routine'), findsOneWidget);

      // Tap Start Warm-Up Routine button
      await tester.tap(find.text('Start Warm-Up Routine'));
      await tester.pumpAndSettle();

      // Verify navigation callback to WarmupPage (index 12, AppNavRoutes.idWarmup) was triggered
      expect(navigatedIndex, 12);
    });
  });
}
