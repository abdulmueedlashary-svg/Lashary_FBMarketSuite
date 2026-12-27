import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/widgets/legal_eula_modal.dart';

void main() {
  testWidgets('LegalEulaModal renders terms and requires mandatory checkbox acceptance', (tester) async {
    bool accepted = false;
    bool telemetry = false;

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: LegalEulaModal(
            onAccept: ({required bool telemetryOptIn}) async {
              accepted = true;
              telemetry = telemetryOptIn;
            },
          ),
        ),
      ),
    );

    // Verify title and terms
    expect(find.text('OmniSeller'), findsOneWidget);
    expect(find.text('Terms of Service, EULA & Diagnostic Telemetry Setup'), findsOneWidget);
    expect(find.text('1. End User License Agreement (EULA)'), findsOneWidget);

    // Find Launch button (should be disabled initially)
    final buttonFinder = find.widgetWithText(FilledButton, 'Accept & Launch OmniSeller');
    expect(buttonFinder, findsOneWidget);
    final button = tester.widget<FilledButton>(buttonFinder);
    expect(button.onPressed, isNull);

    // Tap mandatory checkbox
    final mandatoryCheckbox = find.byType(Checkbox).first;
    await tester.tap(mandatoryCheckbox);
    await tester.pump();

    // Now button should be enabled
    final enabledButton = tester.widget<FilledButton>(buttonFinder);
    expect(enabledButton.onPressed, isNotNull);

    // Tap button to submit
    await tester.tap(buttonFinder);
    await tester.pump();

    expect(accepted, isTrue);
    expect(telemetry, isTrue);
  });
}
