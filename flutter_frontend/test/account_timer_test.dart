import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/material.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/account_timer_badge.dart';
import 'package:lashary_fbmarketsuite_frontend/theme/app_theme.dart';

void main() {
  group('AccountTimer Absolute Anti-Drift Engine', () {
    test('Calculates exact remaining duration from absolute ISO timestamp', () {
      final now = DateTime.utc(2026, 8, 30, 12, 0, 0);
      final expiry = '2026-08-30T14:14:37.000Z';

      final remaining = AccountTimer.getRemaining(expiry, now);
      expect(remaining.inHours, 2);
      expect(remaining.inMinutes % 60, 14);
      expect(remaining.inSeconds % 60, 37);

      final formatted = AccountTimer.formatRemaining(remaining);
      expect(formatted, '02:14:37');
    });

    test('Calculates multi-day remaining duration accurately', () {
      final now = DateTime.utc(2026, 8, 30, 12, 0, 0);
      final expiry = '2026-09-10T16:30:15.000Z'; // 11 days, 4 hours, 30 min, 15 sec

      final remaining = AccountTimer.getRemaining(expiry, now);
      expect(remaining.inDays, 11);
      expect(remaining.inHours % 24, 4);

      final formatted = AccountTimer.formatRemaining(remaining);
      expect(formatted, '11d 04:30:15');
    });

    test('Expired timestamp returns 00:00:00 without negative numbers', () {
      final now = DateTime.utc(2026, 8, 30, 12, 0, 0);
      final pastExpiry = '2026-08-30T11:59:59.000Z';

      final remaining = AccountTimer.getRemaining(pastExpiry, now);
      expect(remaining, Duration.zero);

      final formatted = AccountTimer.formatRemaining(remaining);
      expect(formatted, '00:00:00');

      final label = AccountTimer.getStatusLabel('active', remaining);
      expect(label, 'EXPIRED');

      final color = AccountTimer.getStatusColor('active', remaining);
      expect(color, AppColors.danger);
    });

    test('Empty or invalid expiry returns 00:00:00 without throwing', () {
      expect(AccountTimer.getRemaining(''), Duration.zero);
      expect(AccountTimer.getRemaining(null), Duration.zero);
      expect(AccountTimer.getRemaining('invalid-date'), Duration.zero);
      expect(AccountTimer.formatRemaining(Duration.zero), '00:00:00');
    });

    test('Restart does not reset expiry because it is computed from absolute timestamp', () {
      final expiry = '2026-08-30T16:00:00.000Z';

      // Session 1 at 12:00
      final t1 = DateTime.utc(2026, 8, 30, 12, 0, 0);
      final dur1 = AccountTimer.getRemaining(expiry, t1);
      expect(AccountTimer.formatRemaining(dur1), '04:00:00');

      // Application closed and restarted 1 hour later at 13:00
      final t2 = DateTime.utc(2026, 8, 30, 13, 0, 0);
      final dur2 = AccountTimer.getRemaining(expiry, t2);
      expect(AccountTimer.formatRemaining(dur2), '03:00:00');
    });

    test('Expiring soon threshold (< 60 min) selects warning status and color', () {
      final now = DateTime.utc(2026, 8, 30, 12, 0, 0);
      final expiry = '2026-08-30T12:09:42.000Z'; // 9 min, 42 sec

      final remaining = AccountTimer.getRemaining(expiry, now);
      expect(AccountTimer.formatRemaining(remaining), '00:09:42');

      final label = AccountTimer.getStatusLabel('active', remaining);
      expect(label, 'EXPIRING SOON');

      final color = AccountTimer.getStatusColor('active', remaining);
      expect(color, AppColors.warning);
    });
  });

  group('AccountTimerBadge Widget Tests', () {
    testWidgets('Renders live formatted countdown and updates over time', (tester) async {
      // Expiry 10 seconds in the future
      final expiryFuture = DateTime.now().toUtc().add(const Duration(seconds: 10)).toIso8601String();

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AccountTimerBadge(
              expiresAt: expiryFuture,
              status: 'active',
            ),
          ),
        ),
      );

      // Verify badge rendered
      expect(find.byType(AccountTimerBadge), findsOneWidget);
      expect(find.byIcon(Icons.timer_outlined), findsOneWidget);

      // Advance clock by 2 seconds
      await tester.pump(const Duration(seconds: 2));
      expect(find.byType(AccountTimerBadge), findsOneWidget);
    });

    testWidgets('Renders expired state with lock icon when passed expired timestamp', (tester) async {
      final pastExpiry = DateTime.now().toUtc().subtract(const Duration(hours: 1)).toIso8601String();

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AccountTimerBadge(
              expiresAt: pastExpiry,
              status: 'expired',
            ),
          ),
        ),
      );

      expect(find.text('00:00:00'), findsOneWidget);
      expect(find.text('EXPIRED'), findsOneWidget);
      expect(find.byIcon(Icons.lock_clock_rounded), findsOneWidget);
    });
  });
}
