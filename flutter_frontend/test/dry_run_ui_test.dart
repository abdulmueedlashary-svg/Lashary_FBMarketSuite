import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/theme/app_theme.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/dry_run_result_dialog.dart';

void main() {
  group('Dry Run Result Dialog UI Tests', () {
    testWidgets('Renders READY state with passed checks and Start button', (
      tester,
    ) async {
      bool started = false;
      final report = {
        'valid': true,
        'totalChecks': 4,
        'passedChecks': 4,
        'warningChecks': 0,
        'errorChecks': 0,
        'summary': 'All validation checks passed.',
        'items': [
          {
            'category': 'Accounts',
            'name': 'Account Selection',
            'status': 'passed',
            'message': '1 account(s) selected.',
          },
          {
            'category': 'Listings',
            'name': 'Listing Titles',
            'status': 'passed',
            'message': 'All listing titles are present.',
          },
          {
            'category': 'Images',
            'name': 'Local Image Files',
            'status': 'passed',
            'message': '3 image(s) verified on disk.',
          },
          {
            'category': 'Settings',
            'name': 'Automation Mode',
            'status': 'passed',
            'message': 'Mode is valid.',
          },
        ],
      };

      await tester.pumpWidget(
        MaterialApp(
          theme: buildAppTheme(),
          home: Scaffold(
            body: DryRunResultDialog(
              report: report,
              onStartReal: () => started = true,
            ),
          ),
        ),
      );

      expect(find.text('Dry Run & Pre-Flight Validation'), findsOneWidget);
      expect(find.text('READY — ALL CHECKS PASSED'), findsOneWidget);
      expect(find.text('All validation checks passed.'), findsOneWidget);
      expect(
        find.text('Zero external Facebook mutations performed during Dry Run.'),
        findsOneWidget,
      );
      expect(find.text('Account Selection'), findsOneWidget);
      expect(find.text('Start Automation'), findsOneWidget);

      await tester.tap(find.text('Start Automation'));
      await tester.pumpAndSettle();
      expect(started, isTrue);
    });

    testWidgets('Renders WARNING state with warning items', (tester) async {
      final report = {
        'valid': true,
        'totalChecks': 3,
        'passedChecks': 2,
        'warningChecks': 1,
        'errorChecks': 0,
        'summary': 'Validation found 0 error(s) and 1 warning(s).',
        'items': [
          {
            'category': 'Accounts',
            'name': 'Account Selection',
            'status': 'passed',
            'message': 'Ready.',
          },
          {
            'category': 'Images',
            'name': 'Local Image Files',
            'status': 'warning',
            'message': '1 image missing on disk.',
          },
        ],
      };

      await tester.pumpWidget(
        MaterialApp(
          theme: buildAppTheme(),
          home: Scaffold(body: DryRunResultDialog(report: report)),
        ),
      );

      expect(find.text('READY WITH WARNINGS'), findsOneWidget);
      expect(find.text('1 image missing on disk.'), findsOneWidget);
    });

    testWidgets('Renders ERROR state and hides Start Automation button', (
      tester,
    ) async {
      final report = {
        'valid': false,
        'totalChecks': 2,
        'passedChecks': 1,
        'warningChecks': 0,
        'errorChecks': 1,
        'summary': 'Validation found 1 error(s) and 0 warning(s).',
        'items': [
          {
            'category': 'Accounts',
            'name': 'Account Selection',
            'status': 'error',
            'message': 'No accounts selected.',
          },
        ],
      };

      await tester.pumpWidget(
        MaterialApp(
          theme: buildAppTheme(),
          home: Scaffold(body: DryRunResultDialog(report: report)),
        ),
      );

      expect(find.text('ERROR — ACTION REQUIRED'), findsOneWidget);
      expect(find.text('No accounts selected.'), findsOneWidget);
      expect(
        find.text('Start Automation'),
        findsNothing,
      ); // Disabled / hidden on error
    });
  });
}
