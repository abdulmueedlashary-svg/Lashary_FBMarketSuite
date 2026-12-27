import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/group_suite_page.dart';

void main() {
  testWidgets('GroupSuitePage renders header, 4 KPIs, 3 tabs, and joiner controls', (tester) async {
    tester.view.physicalSize = const Size(1920, 1080);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() => tester.view.resetPhysicalSize());

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: GroupSuitePage(),
        ),
      ),
    );

    await tester.pumpAndSettle();

    // Verify header and badging
    expect(find.text('GROWTH & INBOUND ENGINE'), findsOneWidget);
    expect(find.text('AUTO JOIN • 4H POST BUMP • ISO BUYER RADAR'), findsOneWidget);
    expect(find.text('Facebook Group Suite & Client Radar'), findsOneWidget);

    // Verify 4 KPI cards
    expect(find.text('JOINED GROUPS'), findsOneWidget);
    expect(find.text('ACTIVE POSTS'), findsOneWidget);
    expect(find.text('4H BUMPS DISPATCHED'), findsOneWidget);
    expect(find.text('HUNTED BUYER LEADS'), findsOneWidget);

    // Verify 3 tabs
    expect(find.text('Auto Group Joiner & AI Solver'), findsOneWidget);
    expect(find.text('Group Multi-Poster & 4h Bump'), findsOneWidget);
    expect(find.text('AI Client Hunting Radar'), findsOneWidget);

    // Verify Auto-Join button
    expect(find.text('Execute Auto-Join (Thunder Speed)'), findsOneWidget);
  });
}
