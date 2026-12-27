import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/pay_per_call_page.dart';

void main() {
  testWidgets('PayPerCallPage renders metrics, 4 tabs, niches, and ad studio', (tester) async {
    tester.view.physicalSize = const Size(1920, 1080);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() => tester.view.resetPhysicalSize());

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: PayPerCallPage(),
        ),
      ),
    );

    await tester.pumpAndSettle();

    // Verify header and badging
    expect(find.text('COMMERCIAL ARBITRAGE OS'), findsOneWidget);
    expect(find.text('HIGH PAYOUT (\$40 - \$160/CALL)'), findsOneWidget);
    expect(find.text('Pay-Per-Call Affiliate & Commercial Radar'), findsOneWidget);

    // Verify 4 KPI cards
    expect(find.text('TOTAL CALL REVENUE'), findsOneWidget);
    expect(find.text('QUALIFIED CALLS'), findsOneWidget);
    expect(find.text('SEARCH HEALTH SCORE'), findsOneWidget);
    expect(find.text('TELEGRAM MOBILE CLOSING'), findsOneWidget);

    // Verify 4 tabs (tab bar labels appear twice: in tab + in guide panel)
    expect(find.text('Affiliate Niches & Ad Studio'), findsWidgets);
    expect(find.text('Auto Group Posting & 4h Bump'), findsWidgets);
    expect(find.text('AI Client Hunting Radar'), findsWidgets);
    expect(find.text('Ghosting Radar & Telegram Closing'), findsWidgets);

    // Verify niches rendered
    expect(find.text('Auto Insurance Relief'), findsOneWidget);
    expect(find.text('ACA Healthcare Subsidies'), findsOneWidget);
    expect(find.text('Storm Damage & Roof Repair'), findsOneWidget);
    expect(find.text('Residential Solar Incentives'), findsOneWidget);
    expect(find.text('Instant Cash for Junk Cars'), findsOneWidget);

    // Verify Ad generator button
    expect(find.text('Generate Fresh Variation'), findsOneWidget);
  });
}
