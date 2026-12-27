import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/app/lashary_app.dart';
import 'package:lashary_fbmarketsuite_frontend/models/app_snapshot.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/item_data_dialog.dart';

void main() {
  testWidgets('ItemDataDialog multi-select toggles Sticky Floating Batch Dock', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));

    final groupData = {
      'mode': 'products',
      'products': [
        {
          'title': 'iPhone 13 Pro',
          'price': '650',
          'category': 'Mobile phones',
          'condition': 'Used - Like New',
          'tags': 'iphone, apple, mobile',
          'description': 'Mint condition iPhone 13 Pro',
          'locations': 'Dallas, TX',
          'images': <String>[],
          'options': <String, bool>{},
        },
        {
          'title': 'MacBook Pro M2',
          'price': '1200',
          'category': 'Electronics & computers',
          'condition': 'New',
          'tags': 'macbook, apple, laptop',
          'description': 'Brand new sealed MacBook',
          'locations': 'Plano, TX',
          'images': <String>[],
          'options': <String, bool>{},
        },
      ],
    };

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ItemDataDialog(
            groupData: groupData,
            onSave: (data) async => true,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    // Verify initial state: Product Folders mode selected, 2 products visible in sidebar
    expect(
      find.descendant(of: find.byType(ListView), matching: find.text('iPhone 13 Pro')),
      findsOneWidget,
    );
    expect(
      find.descendant(of: find.byType(ListView), matching: find.text('MacBook Pro M2')),
      findsOneWidget,
    );

    // Dock should not be visible when 0 selected
    expect(find.textContaining('Selected'), findsNothing);

    // Checkboxes should exist (1 header + 2 items = 3 checkboxes)
    final checkboxes = find.byType(Checkbox);
    expect(checkboxes, findsNWidgets(3));

    // Tap first item checkbox (index 1 in checkboxes: 0 is select-all, 1 is product 0, 2 is product 1)
    await tester.tap(checkboxes.at(1));
    await tester.pumpAndSettle();

    // Floating batch dock should now be visible with "1 Selected"
    expect(find.text('1 Selected'), findsOneWidget);
    expect(find.text('Bulk Price'), findsOneWidget);
    expect(find.text('Duplicate'), findsAtLeastNWidgets(1));
    expect(find.text('Delete'), findsAtLeastNWidgets(1));

    // Tap select all checkbox (checkbox at 0)
    await tester.tap(checkboxes.at(0));
    await tester.pumpAndSettle();
    expect(find.text('2 Selected'), findsOneWidget);

    // Tap duplicate button in dock
    await tester.tap(find.byKey(const ValueKey('batch_duplicate_btn')));
    await tester.pumpAndSettle();

    // Selection should be cleared after duplication and new items added
    expect(
      find.descendant(of: find.byType(ListView), matching: find.text('iPhone 13 Pro (Copy)')),
      findsOneWidget,
    );

    // Tap Copy Title icon button
    expect(find.byTooltip('Copy Title'), findsOneWidget);
    await tester.tap(find.byTooltip('Copy Title'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Title copied to clipboard!'), findsOneWidget);

    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('EmergencyStopLiveHud displays active account and triggers onStop callback', (tester) async {
    bool stopTriggered = false;
    const auto = AutomationSummary(
      running: true,
      stage: 'posting',
      action: 'Posting',
      current: 1,
      total: 10,
      draftsSaved: 0,
      published: 1,
      waiting: 0,
      paused: false,
      failed: 0,
      needsAttention: 0,
      runId: 'run-123',
      currentAccount: 'Alex Test Account',
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Center(
            child: EmergencyStopLiveHud(
              auto: auto,
              onStop: () => stopTriggered = true,
            ),
          ),
        ),
      ),
    );
    await tester.pump();

    // Verify HUD text contents
    expect(find.text('Posting: Alex Test Account'), findsOneWidget);
    expect(find.text('STOP (Esc)'), findsOneWidget);

    // Tap STOP button
    await tester.tap(find.text('STOP (Esc)'));
    await tester.pump();

    expect(stopTriggered, isTrue);
  });
}
