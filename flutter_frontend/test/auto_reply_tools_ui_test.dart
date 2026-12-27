import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/models/app_snapshot.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/auto_reply_page.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/seller_tools_page.dart';

void main() {
  testWidgets('AutoReplyPage renders all 5 tabs and dashboard KPIs', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));

    final accounts = [
      AccountSummary.fromJson({
        'id': 'acc_1',
        'name': 'Primary Sales Account',
        'group': 'Electronics',
        'loginMethod': 'Cookies',
        'status': 'Active',
        'lastActivity': '2026-09-08',
        'ready': true,
      }),
    ];

    await tester.pumpWidget(
      MaterialApp(
        theme: ThemeData.dark(),
        home: Scaffold(
          body: AutoReplyPage(
            accounts: accounts,
            busy: false,
            message: '',
            onLoadSnapshot: ([accId]) async => {
              'running': false,
              'metrics': {
                'active_conversations': 12,
                'messages_today': 45,
                'ai_replies_today': 38,
                'human_review': 3,
                'qualified_leads': 8,
                'high_intent_leads': 5,
                'calls_requested': 2,
                'contacts_captured': 6,
                'failed_replies': 0,
              },
              'today_replies': 38,
              'settings': {
                'enabled': true,
                'prompt_preset': 'Friendly Sales Rep',
                'custom_instructions': 'Be helpful and polite.',
                'reply_delay_seconds': 4,
                'max_replies_per_hour': 25,
                'buyer_cooldown_seconds': 30,
                'tts_alerts': false,
              },
              'presets': ['Friendly Sales Rep', 'Direct Closer', 'Professional Store'],
              'history': [
                {
                  'buyer_name': 'Sarah Connor',
                  'time': '10:45 AM',
                  'account_name': 'Primary Sales Account',
                  'message': 'Is this still available?',
                  'reply': 'Yes, Sarah! It is available for pickup or local delivery.',
                  'intent': 'AVAILABILITY',
                  'confidence': 0.95,
                  'status': 'SENT',
                },
              ],
              'conversations': [
                {
                  'thread_id': 'th_123',
                  'buyer_name': 'John Doe',
                  'listing_title': 'Modern Chair',
                  'state': 'NEEDS_REVIEW',
                  'last_message': 'Can you do 200?',
                  'suggested_draft': 'I can do 220 for pickup today.',
                },
              ],
              'leads': [
                {
                  'lead_id': 'lead_1',
                  'buyer_name': 'John Doe',
                  'stage': 'QUALIFIED',
                  'account_id': 'acc_1',
                  'source_listing': 'Leather Sofa',
                  'phone': '+1234567890',
                  'budget': '220',
                  'notes': 'Interested in today pickup',
                },
              ],
            },
            onStart: ([accs]) async => true,
            onStop: () async => true,
            onSaveSettings: (s) async => true,
            onSaveProfile: (p) async => true,
            onUpdateLead: ({required leadId, stage, notes}) async => true,
            onUpdateConversation: ({required threadId, draft, state}) async => true,
            onClearHistory: () async => true,
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    // Verify Hero Header elements
    expect(find.text('AI Auto Reply & Lead Intelligence'), findsOneWidget);
    expect(find.text('Start AI Auto Reply'), findsOneWidget);

    // Verify 5 Tabs
    expect(find.text('Dashboard & Feed'), findsOneWidget);
    expect(find.text('Conversations & Review'), findsOneWidget);
    expect(find.text('Lead Pipeline (CRM)'), findsOneWidget);
    expect(find.text('Account Profiles & Rules'), findsOneWidget);
    expect(find.text('Safety & Settings'), findsOneWidget);

    // Verify KPI Metrics on Dashboard Tab
    expect(find.text('Active Chats'), findsOneWidget);
    expect(find.text('Messages Today'), findsOneWidget);
    expect(find.text('AI Replies Sent'), findsOneWidget);
    expect(find.text('Human Review Needed'), findsOneWidget);
    expect(find.text('Qualified Leads'), findsOneWidget);

    // Click Tab 2: Conversations & Review
    await tester.tap(find.text('Conversations & Review'));
    await tester.pumpAndSettle();
    expect(find.text('Filter Account: '), findsOneWidget);
    expect(find.text('All Accounts'), findsOneWidget);

    // Click Tab 3: Lead Pipeline (CRM)
    await tester.tap(find.text('Lead Pipeline (CRM)'));
    await tester.pumpAndSettle();
    expect(find.text('Move Stage: '), findsOneWidget);

    // Click Tab 4: Account Profiles & Rules
    await tester.tap(find.text('Account Profiles & Rules'));
    await tester.pumpAndSettle();
    expect(find.text('Facebook Profile: '), findsOneWidget);
    expect(find.text('Business Vertical: '), findsOneWidget);

    // Click Tab 5: Safety & Settings
    await tester.tap(find.text('Safety & Settings'));
    await tester.pumpAndSettle();
    expect(find.text('Anti-Ban Safety & Polling Parameters'), findsOneWidget);
    expect(find.text('Realistic Voice Reply for Home Rentals'), findsOneWidget);
    expect(find.text('NEURAL LEASING AGENT'), findsOneWidget);
    expect(find.text('Enable Realistic Voice Replies for Rental Inquiries'), findsOneWidget);

    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('SellerToolsPage renders all 5 tabs and tool utilities', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1440, 900));

    await tester.pumpWidget(
      MaterialApp(
        theme: ThemeData.dark(),
        home: Scaffold(
          body: SellerToolsPage(
            busy: false,
            onGenerateImageVariations: ({required sourceImage, count = 20, outputDir}) async => {
              'ok': true,
              'output_dir': 'C:\\temp\\variations',
              'generated_count': 20,
            },
            onScanDuplicateImages: (folder) async => {
              'ok': true,
              'clusters': 2,
              'total_duplicates': 4,
            },
            onSpinSpintax: ({required template, count = 10}) async => {
              'ok': true,
              'variations': ['Variation 1', 'Variation 2'],
            },
            onGenerateFancyFonts: (text) async => {
              'ok': true,
              'bold': '𝐁𝐨𝐥𝐝',
              'italic': '𝘐𝘵𝘢𝘭𝘪𝘤',
              'monospace': '𝙼𝚘𝚗𝚘',
            },
            onTestProxies: (proxies) async => {
              'ok': true,
              'results': [],
              'working': 0,
              'failed': 0,
            },
            onScoreListing: (listing) async => {
              'ok': true,
              'score': 92,
              'flags': [],
              'suggestions': ['Looks good!'],
            },
            onGetFingerprint: () async => {
              'ok': true,
              'fingerprint': {
                'hardware_id': 'TEST-HWID-1234',
                'device_name': 'WORKSTATION-TEST',
                'os_version': 'Windows 11',
                'browser_user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
              },
            },
            onRotateFingerprint: ([accId = '']) async => {
              'ok': true,
              'fingerprint': {'hardware_id': 'ROTATED-HWID-9999'},
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    // Verify Hero Header
    expect(find.text('Ultra AI Tools Hub'), findsOneWidget);

    // Verify 5 Tabs
    expect(find.text('Image Studio'), findsOneWidget);
    expect(find.text('Content Spinner'), findsOneWidget);
    expect(find.text('Proxy Gateway'), findsOneWidget);
    expect(find.text('Policy Scorer'), findsOneWidget);
    expect(find.text('Anti-Detect'), findsOneWidget);

    // Verify Image Studio contents
    expect(find.text('1-to-N Unique Image Variation Generator'), findsOneWidget);
    expect(find.text('Duplicate Image Detector (Perceptual dHash)'), findsOneWidget);

    // Click Tab 2: Content Spinner
    await tester.tap(find.text('Content Spinner'));
    await tester.pumpAndSettle();
    expect(find.text('Spintax Description & Title Spinner'), findsOneWidget);

    // Click Tab 3: Proxy Gateway
    await tester.tap(find.text('Proxy Gateway'));
    await tester.pumpAndSettle();
    expect(find.text('Multi-Threaded Proxy Latency Gateway'), findsOneWidget);

    // Click Tab 4: Policy Scorer
    await tester.tap(find.text('Policy Scorer'));
    await tester.pumpAndSettle();
    expect(find.text('Listing Quality & Policy Compliance Scorer'), findsOneWidget);

    // Click Tab 5: Anti-Detect Studio
    await tester.tap(find.text('Anti-Detect'));
    await tester.pumpAndSettle();
    expect(find.text('Hardware & Browser Fingerprint Studio'), findsOneWidget);

    await tester.binding.setSurfaceSize(null);
  });
}
