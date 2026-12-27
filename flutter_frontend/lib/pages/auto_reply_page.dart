import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/audio_waveform_player.dart';
import '../widgets/glass_card.dart';

/// Full-featured AI Auto Reply and Lead Intelligence workspace for Facebook Marketplace.
/// 1. Dashboard & Live Feed (9 real-time KPI metrics & active conversations)
/// 2. Conversations & Drafts (filter by state/account, draft reviewer, approve/send, takeover)
/// 3. Lead Pipeline CRM (stages, customer contact cards, note updater)
/// 4. Account Profiles & Verticals (business verticals, policies, tone, custom instructions)
/// 5. Safety & AI Settings (rate-limiting, buyer cooldown, prompt presets, TTS audio)
class AutoReplyPage extends StatefulWidget {
  const AutoReplyPage({
    super.key,
    required this.accounts,
    required this.busy,
    required this.message,
    required this.onLoadSnapshot,
    required this.onStart,
    required this.onStop,
    required this.onSaveSettings,
    required this.onSaveProfile,
    required this.onUpdateLead,
    required this.onUpdateConversation,
    required this.onClearHistory,
    this.onTestVoice,
    this.onTestModel,
    this.onTestRentalVoice,
    this.onGetRentalVoiceScript,
  });

  final List<AccountSummary> accounts;
  final bool busy;
  final String message;
  final Future<Map<String, dynamic>> Function([String? accountId]) onLoadSnapshot;
  final Future<bool> Function([List<String>? targetAccounts]) onStart;
  final Future<bool> Function() onStop;
  final Future<bool> Function(Map<String, dynamic> settings) onSaveSettings;
  final Future<bool> Function(Map<String, dynamic> profile) onSaveProfile;
  final Future<bool> Function({required String leadId, String? stage, String? notes}) onUpdateLead;
  final Future<bool> Function({required String threadId, String? draft, String? state}) onUpdateConversation;
  final Future<bool> Function() onClearHistory;
  final Future<Map<String, dynamic>> Function({String? voice, String? text, String? apiKey, String? model})? onTestVoice;
  final Future<Map<String, dynamic>> Function({required String model, String? apiKey})? onTestModel;
  final Future<Map<String, dynamic>> Function({
    String? voiceId,
    String? text,
    String? intent,
    String? price,
    String? location,
    String? apiKey,
    String? engine,
  })? onTestRentalVoice;
  final Future<Map<String, dynamic>> Function({
    String? buyerName,
    String? inquiryText,
    String? price,
    String? location,
    String? intent,
    bool? isUrdu,
  })? onGetRentalVoiceScript;

  @override
  State<AutoReplyPage> createState() => _AutoReplyPageState();
}

class _AutoReplyPageState extends State<AutoReplyPage> with SingleTickerProviderStateMixin {
  late TabController _tabController;
  bool _loading = true;
  bool _serviceRunning = false;
  String _selectedAccountFilter = 'ALL';

  // Snapshot Data
  Map<String, dynamic> _settings = {};
  List<String> _presets = [];
  Map<String, dynamic> _metrics = {};
  int _todayReplies = 0;
  List<dynamic> _history = [];
  List<dynamic> _conversations = [];
  List<dynamic> _leads = [];

  // Conversation inspector state
  Map<String, dynamic>? _selectedConv;
  final TextEditingController _draftController = TextEditingController();

  // Lead update state
  Map<String, dynamic>? _selectedLead;
  String _selectedLeadStage = 'NEW';
  final TextEditingController _leadNotesController = TextEditingController();

  // Profile Form state
  String _profileAccountSelected = '';
  final TextEditingController _businessNameCtrl = TextEditingController();
  final TextEditingController _phoneCtrl = TextEditingController();
  final TextEditingController _locationCtrl = TextEditingController();
  final TextEditingController _emailCtrl = TextEditingController();
  final TextEditingController _customRulesCtrl = TextEditingController();
  String _verticalSelected = 'General / Retail';
  String _deliveryPolicySelected = 'PICKUP_ONLY';
  String _pricePolicySelected = 'FIRM';

  // Settings tab controllers
  final TextEditingController _customInstructionsCtrl = TextEditingController();
  final TextEditingController _maxRepliesCtrl = TextEditingController(text: '20');
  final TextEditingController _buyerCooldownCtrl = TextEditingController(text: '30');
  final TextEditingController _replyDelayCtrl = TextEditingController(text: '4');
  final TextEditingController _apiKeyCtrl = TextEditingController();
  String _promptPresetSelected = 'Friendly Sales Rep';
  bool _ttsAlerts = true;

  // AI Model & Voice Note Settings
  String _aiModelSelected = 'gemini-flash-latest';
  bool _voiceNotesEnabled = false;
  String _voiceSelected = 'Puck';
  String _voiceDeliveryMode = 'voice_and_text';
  bool _testingVoice = false;
  bool _testingModel = false;
  String _modelTestResult = '';
  String _voiceTestResult = '';

  // Realistic Home Rental Voice Settings
  bool _rentalVoiceEnabled = true;
  bool _voiceToVoiceLoop = true;
  String _rentalVoiceSelected = 'en-US-JennyNeural';
  String _rentalVoiceEngine = 'edge_neural';
  String _rentalDeliveryMode = 'voice_and_text';
  String _rentalPreviewIntent = 'AVAILABILITY';
  bool _testingRentalVoice = false;
  String _rentalVoiceTestResult = '';

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 5, vsync: this);
    if (widget.accounts.isNotEmpty) {
      _profileAccountSelected = widget.accounts.first.id;
    }
    _loadData();
  }

  @override
  void dispose() {
    _tabController.dispose();
    _draftController.dispose();
    _leadNotesController.dispose();
    _businessNameCtrl.dispose();
    _phoneCtrl.dispose();
    _locationCtrl.dispose();
    _emailCtrl.dispose();
    _customRulesCtrl.dispose();
    _customInstructionsCtrl.dispose();
    _maxRepliesCtrl.dispose();
    _buyerCooldownCtrl.dispose();
    _replyDelayCtrl.dispose();
    _apiKeyCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    setState(() => _loading = true);
    try {
      final res = await widget.onLoadSnapshot(
        _selectedAccountFilter == 'ALL' ? null : _selectedAccountFilter,
      );
      if (mounted) {
        setState(() {
          _loading = false;
          _serviceRunning = res['running'] == true;
          _settings = Map<String, dynamic>.from(res['settings'] ?? {});
          _presets = List<String>.from(res['presets'] ?? []);
          _metrics = Map<String, dynamic>.from(res['metrics'] ?? {});
          _todayReplies = (res['today_replies'] as num?)?.toInt() ?? 0;
          _history = List<dynamic>.from(res['history'] ?? []);
          _conversations = List<dynamic>.from(res['conversations'] ?? []);
          _leads = List<dynamic>.from(res['leads'] ?? []);

          // Sync settings
          _customInstructionsCtrl.text = _settings['custom_instructions'] ?? '';
          _maxRepliesCtrl.text = '${_settings['max_replies_per_hour'] ?? 20}';
          _buyerCooldownCtrl.text = '${_settings['buyer_cooldown_seconds'] ?? 30}';
          _replyDelayCtrl.text = '${_settings['reply_delay_seconds'] ?? 4}';
          _apiKeyCtrl.text = _settings['custom_api_key'] ?? '';
          _promptPresetSelected = _settings['prompt_preset'] ?? 'Friendly Sales Rep';
          _ttsAlerts = _settings['tts_alerts'] != false;
          _aiModelSelected = _settings['ai_model'] ?? 'gemini-flash-latest';
          _voiceNotesEnabled = _settings['voice_messages_enabled'] == true;
          _voiceSelected = _settings['voice_name'] ?? 'Puck';
          _voiceDeliveryMode = _settings['voice_delivery_mode'] ?? 'voice_and_text';
          _rentalVoiceEnabled = _settings['rental_voice_reply_enabled'] != false;
          _rentalVoiceSelected = _settings['rental_voice_id'] ?? 'en-US-JennyNeural';
          _rentalVoiceEngine = _settings['rental_voice_engine'] ?? 'edge_neural';
          _rentalDeliveryMode = _settings['rental_voice_delivery_mode'] ?? 'voice_and_text';
          _voiceToVoiceLoop = _settings['voice_to_voice_loop'] != false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Top Hero Control Card
            GlassCard(
              child: Column(
                children: [
                  Row(
                    children: [
                      Container(
                        width: 30,
                        height: 30,
                        decoration: BoxDecoration(
                          color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: const Icon(PhosphorIcons.robot, color: OmniSellerBrand.orange, size: 16),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'AI Auto Reply & Lead Intelligence',
                              style: TextStyle(
                                fontSize: 14.5,
                                fontWeight: FontWeight.w700,
                                color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              'Context-aware conversational AI assistant with structured lead CRM pipeline & anti-ban safety.',
                              style: TextStyle(
                                fontSize: 11,
                                color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                              ),
                            ),
                          ],
                        ),
                      ),
                      Wrap(
                        spacing: 8,
                        children: [
                          FilledButton.icon(
                            onPressed: widget.busy || _serviceRunning
                                ? null
                                : () async {
                                    final ok = await widget.onStart();
                                    if (ok && mounted) _loadData();
                                  },
                            style: FilledButton.styleFrom(
                              backgroundColor: OmniSellerBrand.orange,
                              foregroundColor: Colors.white,
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                            icon: const Icon(PhosphorIcons.playCircle, size: 15),
                            label: const Text(
                              'Start AI Auto Reply',
                              style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12),
                            ),
                          ),
                          OutlinedButton.icon(
                            onPressed: widget.busy || !_serviceRunning
                                ? null
                                : () async {
                                    final ok = await widget.onStop();
                                    if (ok && mounted) _loadData();
                                  },
                            style: OutlinedButton.styleFrom(
                              side: BorderSide(
                                color: _serviceRunning ? OmniSellerDarkTokens.danger : (isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
                              ),
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                            icon: const Icon(PhosphorIcons.stopCircle, size: 15, color: OmniSellerDarkTokens.danger),
                            label: const Text(
                              'Stop Service',
                              style: TextStyle(fontWeight: FontWeight.w600, color: OmniSellerDarkTokens.danger, fontSize: 12),
                            ),
                          ),
                          IconButton(
                            onPressed: _loadData,
                            icon: const Icon(PhosphorIcons.arrowsClockwise, size: 16),
                            tooltip: 'Refresh Workspace Feed',
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Divider(height: 1, color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
                  const SizedBox(height: 10),
                  // Live Telemetry KPI Chips
                  Wrap(
                    spacing: 16,
                    runSpacing: 6,
                    children: [
                      _statusPill(
                        'Service Status',
                        _serviceRunning ? 'Active Polling' : 'Idle',
                        _serviceRunning ? OmniSellerDarkTokens.success : (isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted),
                      ),
                      _statusPill(
                        'Replies Today',
                        '$_todayReplies',
                        OmniSellerBrand.orange,
                      ),
                      _statusPill(
                        'Active Profiles',
                        '${widget.accounts.length}',
                        OmniSellerDarkTokens.warning,
                      ),
                      _statusPill(
                        'AI Engine',
                        'Gemini 1.5 Flash (Free Tier)',
                        const Color(0xFF60A5FA),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Tabs Navigation Header
            Container(
              decoration: BoxDecoration(
                color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surface,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
              ),
              child: TabBar(
                controller: _tabController,
                indicatorColor: OmniSellerBrand.orange,
                labelColor: OmniSellerBrand.orange,
                unselectedLabelColor: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                labelStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12),
                tabs: const [
                  Tab(icon: Icon(PhosphorIcons.squaresFour, size: 15), text: 'Dashboard & Feed'),
                  Tab(icon: Icon(PhosphorIcons.phoneCall, size: 15), text: 'Conversations & Review'),
                  Tab(icon: Icon(PhosphorIcons.users, size: 15), text: 'Lead Pipeline (CRM)'),
                  Tab(icon: Icon(PhosphorIcons.userCircle, size: 15), text: 'Account Profiles & Rules'),
                  Tab(icon: Icon(PhosphorIcons.shieldCheck, size: 15), text: 'Safety & Settings'),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Tab Views Container
            SizedBox(
              height: 640,
              child: TabBarView(
                controller: _tabController,
                children: [
                  _buildDashboardTab(isLight),
                  _buildConversationsTab(isLight),
                  _buildLeadCrmTab(isLight),
                  _buildProfilesTab(isLight),
                  _buildSettingsTab(isLight),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _statusPill(String label, String value, Color color) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          '$label: ',
          style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: AppColors.textMuted),
        ),
        Text(
          value,
          style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: color),
        ),
      ],
    );
  }

  // --- TAB 1: Dashboard & Live Feed ---
  Widget _buildDashboardTab(bool isLight) {
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }
    return ListView(
      children: [
        // 9 KPI Metric Grid Cards
        GridView.count(
          crossAxisCount: 3,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          childAspectRatio: 2.8,
          crossAxisSpacing: 10,
          mainAxisSpacing: 10,
          children: [
            _metricCard('Active Chats', '${_metrics['active_conversations'] ?? 0}', AppColors.accent, Icons.forum_rounded),
            _metricCard('Messages Today', '${_metrics['messages_today'] ?? 0}', const Color(0xFF60A5FA), Icons.mark_chat_read_rounded),
            _metricCard('AI Replies Sent', '${_metrics['ai_replies_today'] ?? 0}', const Color(0xFF34D399), Icons.send_rounded),
            _metricCard('Human Review Needed', '${_metrics['human_review'] ?? 0}', const Color(0xFFF87171), Icons.person_search_rounded),
            _metricCard('Qualified Leads', '${_metrics['qualified_leads'] ?? 0}', const Color(0xFFFBBF24), Icons.verified_rounded),
            _metricCard('High-Intent Leads', '${_metrics['high_intent_leads'] ?? 0}', const Color(0xFFF43F5E), Icons.local_fire_department_rounded),
            _metricCard('Calls Requested', '${_metrics['calls_requested'] ?? 0}', const Color(0xFFA78BFA), Icons.phone_callback_rounded),
            _metricCard('Contacts Captured', '${_metrics['contacts_captured'] ?? 0}', const Color(0xFF2DD4BF), Icons.contact_phone_rounded),
            _metricCard('Failed / Blocked', '${_metrics['failed_replies'] ?? 0}', const Color(0xFF94A3B8), Icons.warning_amber_rounded),
          ],
        ),
        const SizedBox(height: 14),

        // Live Inquiries & Activity Feed Table
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    'Live Inquiries & Activity Feed',
                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
                  ),
                  OutlinedButton.icon(
                    onPressed: () async {
                      final ok = await widget.onClearHistory();
                      if (ok && mounted) _loadData();
                    },
                    icon: const Icon(Icons.delete_sweep_rounded, size: 16),
                    label: const Text('Clear Activity Feed', style: TextStyle(fontSize: 11)),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              if (_history.isEmpty)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 36),
                  child: Center(
                    child: Text(
                      'No message activity logged yet. Click "Start AI Auto Reply" to begin polling.',
                      style: TextStyle(color: AppColors.textMuted, fontSize: 12),
                    ),
                  ),
                )
              else
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: DataTable(
                    columns: const [
                      DataColumn(label: Text('Time')),
                      DataColumn(label: Text('Account')),
                      DataColumn(label: Text('Customer')),
                      DataColumn(label: Text('Item')),
                      DataColumn(label: Text('Customer Message')),
                      DataColumn(label: Text('AI Reply Text')),
                      DataColumn(label: Text('Status')),
                    ],
                    rows: _history.map((h) {
                      final item = Map<String, dynamic>.from(h is Map ? h : {});
                      return DataRow(
                        cells: [
                          DataCell(Text(item['time'] ?? '--', style: const TextStyle(fontSize: 11))),
                          DataCell(Text(item['account_name'] ?? '--', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600))),
                          DataCell(Text(item['customer_name'] ?? '--', style: const TextStyle(fontSize: 11))),
                          DataCell(Text(item['listing_title'] ?? '--', style: const TextStyle(fontSize: 11))),
                          DataCell(ConstrainedBox(
                            constraints: const BoxConstraints(maxWidth: 180),
                            child: Text(item['customer_message'] ?? '--', overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11)),
                          )),
                          DataCell(ConstrainedBox(
                            constraints: const BoxConstraints(maxWidth: 220),
                            child: Text(item['reply_text'] ?? '--', overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, color: AppColors.cyan)),
                          )),
                          DataCell(Container(
                            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                            decoration: BoxDecoration(
                              color: (item['status'] == 'SENT' ? AppColors.success : AppColors.warning).withValues(alpha: 0.15),
                              borderRadius: BorderRadius.circular(4),
                            ),
                            child: Text(
                              item['status'] ?? 'SENT',
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.w800,
                                color: item['status'] == 'SENT' ? AppColors.success : AppColors.warning,
                              ),
                            ),
                          )),
                        ],
                      );
                    }).toList(),
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _metricCard(String label, String value, Color color, IconData icon) {
    return GlassCard(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: color.withValues(alpha: 0.14),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(icon, color: color, size: 20),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(
                  value,
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900, color: color),
                ),
                Text(
                  label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 10, color: AppColors.textMuted, fontWeight: FontWeight.w600),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // --- TAB 2: Conversations & Draft Review ---
  Widget _buildConversationsTab(bool isLight) {
    return Column(
      children: [
        // Top filter
        Row(
          children: [
            const Text('Filter Account: ', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
            const SizedBox(width: 8),
            DropdownButton<String>(
              value: _selectedAccountFilter,
              items: [
                const DropdownMenuItem(value: 'ALL', child: Text('All Accounts')),
                ...widget.accounts.map((a) => DropdownMenuItem(value: a.id, child: Text(a.name))),
              ],
              onChanged: (val) {
                if (val != null) {
                  setState(() => _selectedAccountFilter = val);
                  _loadData();
                }
              },
            ),
            const Spacer(),
            IconButton(onPressed: _loadData, icon: const Icon(Icons.refresh_rounded)),
          ],
        ),
        const SizedBox(height: 10),

        // Conversations Table
        Expanded(
          flex: 3,
          child: GlassCard(
            padding: const EdgeInsets.all(8),
            child: _conversations.isEmpty
                ? const Center(child: Text('No active buyer conversations found.', style: TextStyle(color: AppColors.textMuted)))
                : ListView.builder(
                    itemCount: _conversations.length,
                    itemBuilder: (context, i) {
                      final conv = Map<String, dynamic>.from(_conversations[i] is Map ? _conversations[i] : {});
                      final isSelected = _selectedConv?['thread_id'] == conv['thread_id'];
                      return ListTile(
                        selected: isSelected,
                        selectedTileColor: AppColors.cyan.withValues(alpha: 0.1),
                        title: Text('${conv['buyer_name'] ?? 'Buyer'} • ${conv['listing_title'] ?? 'Listing'}', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
                        subtitle: Text(conv['latest_message'] ?? '', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11)),
                        trailing: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                          decoration: BoxDecoration(
                            color: conv['state'] == 'HUMAN_REVIEW' ? AppColors.danger.withValues(alpha: 0.2) : AppColors.success.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: Text(
                            conv['state'] ?? 'SENT',
                            style: TextStyle(
                              fontSize: 10,
                              fontWeight: FontWeight.w800,
                              color: conv['state'] == 'HUMAN_REVIEW' ? AppColors.danger : AppColors.success,
                            ),
                          ),
                        ),
                        onTap: () {
                          setState(() {
                            _selectedConv = conv;
                            _draftController.text = conv['draft_response'] ?? '';
                          });
                        },
                      );
                    },
                  ),
          ),
        ),
        const SizedBox(height: 10),

        // Draft Inspector & Action Card
        Expanded(
          flex: 2,
          child: GlassCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _selectedConv != null
                      ? 'Review AI Response Draft for ${_selectedConv!['buyer_name']}'
                      : 'Select a conversation above to review AI draft & customer details',
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13),
                ),
                const SizedBox(height: 8),
                Expanded(
                  child: TextField(
                    controller: _draftController,
                    maxLines: 4,
                    decoration: const InputDecoration(
                      hintText: 'Select a conversation to edit or review AI reply...',
                      border: OutlineInputBorder(),
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 10,
                  children: [
                    FilledButton.icon(
                      onPressed: _selectedConv == null
                          ? null
                          : () async {
                              final threadId = _selectedConv!['thread_id'] ?? '';
                              await widget.onUpdateConversation(
                                threadId: threadId,
                                draft: _draftController.text,
                                state: 'READY_TO_SEND',
                              );
                              if (mounted) _loadData();
                            },
                      icon: const Icon(Icons.check_circle_outline_rounded, size: 16),
                      label: const Text('Approve & Send'),
                    ),
                    OutlinedButton.icon(
                      onPressed: _selectedConv == null
                          ? null
                          : () async {
                              final threadId = _selectedConv!['thread_id'] ?? '';
                              await widget.onUpdateConversation(
                                threadId: threadId,
                                draft: _draftController.text,
                              );
                              if (mounted) _loadData();
                            },
                      icon: const Icon(Icons.save_rounded, size: 16),
                      label: const Text('Save Draft'),
                    ),
                    OutlinedButton.icon(
                      onPressed: _selectedConv == null
                          ? null
                          : () async {
                              final threadId = _selectedConv!['thread_id'] ?? '';
                              await widget.onUpdateConversation(
                                threadId: threadId,
                                state: 'HUMAN_REVIEW',
                              );
                              if (mounted) _loadData();
                            },
                      icon: const Icon(Icons.person_rounded, size: 16),
                      label: const Text('Human Takeover'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  // --- TAB 3: Lead Pipeline CRM ---
  Widget _buildLeadCrmTab(bool isLight) {
    return Column(
      children: [
        // Leads List
        Expanded(
          flex: 3,
          child: GlassCard(
            child: _leads.isEmpty
                ? const Center(child: Text('No buyer leads captured yet.', style: TextStyle(color: AppColors.textMuted)))
                : ListView.builder(
                    itemCount: _leads.length,
                    itemBuilder: (context, i) {
                      final lead = Map<String, dynamic>.from(_leads[i] is Map ? _leads[i] : {});
                      final isSelected = _selectedLead?['lead_id'] == lead['lead_id'];
                      return ListTile(
                        selected: isSelected,
                        selectedTileColor: AppColors.cyan.withValues(alpha: 0.1),
                        title: Text(
                          '${lead['customer_name'] ?? 'Buyer'} • ${lead['phone'] ?? lead['email'] ?? 'No direct contact'}',
                          style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13),
                        ),
                        subtitle: Text(
                          'Item: ${lead['listing_title'] ?? '--'} • Preferred: ${lead['preferred_contact'] ?? 'Chat'}',
                          style: const TextStyle(fontSize: 11),
                        ),
                        trailing: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                          decoration: BoxDecoration(
                            color: AppColors.primary.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: Text(
                            lead['stage'] ?? 'NEW',
                            style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: AppColors.cyan),
                          ),
                        ),
                        onTap: () {
                          setState(() {
                            _selectedLead = lead;
                            _selectedLeadStage = lead['stage'] ?? 'NEW';
                            _leadNotesController.text = lead['notes'] ?? '';
                          });
                        },
                      );
                    },
                  ),
          ),
        ),
        const SizedBox(height: 10),

        // Lead Detail & Stage Action Card
        Expanded(
          flex: 2,
          child: GlassCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Text(
                      _selectedLead != null
                          ? 'Update Lead: ${_selectedLead!['customer_name']}'
                          : 'Select a lead above to update pipeline stage or customer notes',
                      style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13),
                    ),
                    const Spacer(),
                    const Text('Move Stage: ', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                    DropdownButton<String>(
                      value: _selectedLeadStage,
                      items: const [
                        DropdownMenuItem(value: 'NEW', child: Text('NEW')),
                        DropdownMenuItem(value: 'INTERESTED', child: Text('INTERESTED')),
                        DropdownMenuItem(value: 'QUALIFIED', child: Text('QUALIFIED')),
                        DropdownMenuItem(value: 'HIGH INTENT', child: Text('HIGH INTENT')),
                        DropdownMenuItem(value: 'CONTACTED', child: Text('CONTACTED')),
                        DropdownMenuItem(value: 'CLOSED', child: Text('CLOSED')),
                      ],
                      onChanged: (val) {
                        if (val != null) setState(() => _selectedLeadStage = val);
                      },
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Expanded(
                  child: TextField(
                    controller: _leadNotesController,
                    maxLines: 3,
                    decoration: const InputDecoration(
                      hintText: 'Customer notes, call follow-up details, or deal outcome...',
                      border: OutlineInputBorder(),
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                FilledButton.icon(
                  onPressed: _selectedLead == null
                      ? null
                      : () async {
                          final leadId = _selectedLead!['lead_id'] ?? '';
                          await widget.onUpdateLead(
                            leadId: leadId,
                            stage: _selectedLeadStage,
                            notes: _leadNotesController.text,
                          );
                          if (mounted) _loadData();
                        },
                  icon: const Icon(Icons.save_rounded, size: 16),
                  label: const Text('Update Lead Record'),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  // --- TAB 4: Account Profiles & Verticals ---
  Widget _buildProfilesTab(bool isLight) {
    return ListView(
      children: [
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Text('Facebook Profile: ', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                  const SizedBox(width: 8),
                  DropdownButton<String>(
                    value: _profileAccountSelected.isNotEmpty ? _profileAccountSelected : null,
                    items: widget.accounts.map((a) => DropdownMenuItem(value: a.id, child: Text(a.name))).toList(),
                    onChanged: (val) {
                      if (val != null) setState(() => _profileAccountSelected = val);
                    },
                  ),
                  const SizedBox(width: 24),
                  const Text('Business Vertical: ', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                  const SizedBox(width: 8),
                  DropdownButton<String>(
                    value: _verticalSelected,
                    items: const [
                      DropdownMenuItem(value: 'General / Retail', child: Text('General / Retail')),
                      DropdownMenuItem(value: 'Room Rental', child: Text('Room Rental')),
                      DropdownMenuItem(value: 'Property', child: Text('Property / Real Estate')),
                      DropdownMenuItem(value: 'E-commerce', child: Text('E-commerce')),
                      DropdownMenuItem(value: 'Furniture', child: Text('Furniture')),
                      DropdownMenuItem(value: 'Electronics', child: Text('Electronics')),
                      DropdownMenuItem(value: 'Vehicles', child: Text('Vehicles')),
                    ],
                    onChanged: (val) {
                      if (val != null) setState(() => _verticalSelected = val);
                    },
                  ),
                ],
              ),
              const SizedBox(height: 16),

              // Form fields
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _businessNameCtrl,
                      decoration: const InputDecoration(labelText: 'Business Name / Store', border: OutlineInputBorder()),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: TextField(
                      controller: _phoneCtrl,
                      decoration: const InputDecoration(labelText: 'Contact Phone / WhatsApp', border: OutlineInputBorder()),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _locationCtrl,
                      decoration: const InputDecoration(labelText: 'Pickup Location / City', border: OutlineInputBorder()),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: TextField(
                      controller: _emailCtrl,
                      decoration: const InputDecoration(labelText: 'Contact Email', border: OutlineInputBorder()),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      initialValue: _deliveryPolicySelected,
                      decoration: const InputDecoration(labelText: 'Delivery Policy', border: OutlineInputBorder()),
                      items: const [
                        DropdownMenuItem(value: 'PICKUP_ONLY', child: Text('Pickup Only')),
                        DropdownMenuItem(value: 'DELIVERY_AVAILABLE', child: Text('Delivery Available')),
                        DropdownMenuItem(value: 'DELIVERY_FEE', child: Text('Delivery With Fee')),
                      ],
                      onChanged: (v) => setState(() => _deliveryPolicySelected = v!),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      initialValue: _pricePolicySelected,
                      decoration: const InputDecoration(labelText: 'Price Policy', border: OutlineInputBorder()),
                      items: const [
                        DropdownMenuItem(value: 'FIRM', child: Text('Firm / Non-Negotiable')),
                        DropdownMenuItem(value: 'NEGOTIABLE', child: Text('Negotiable')),
                      ],
                      onChanged: (v) => setState(() => _pricePolicySelected = v!),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _customRulesCtrl,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: 'Account Specific Rules & Working Hours',
                  hintText: 'e.g. Open 9 AM - 6 PM, cash only, no trades, deposit required...',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 14),
              FilledButton.icon(
                onPressed: () async {
                  await widget.onSaveProfile({
                    'account_id': _profileAccountSelected,
                    'business_name': _businessNameCtrl.text,
                    'vertical': _verticalSelected,
                    'phone': _phoneCtrl.text,
                    'location': _locationCtrl.text,
                    'email': _emailCtrl.text,
                    'delivery_policy': _deliveryPolicySelected,
                    'price_policy': _pricePolicySelected,
                    'custom_rules': _customRulesCtrl.text,
                  });
                  if (mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('Account profile saved successfully!')),
                    );
                  }
                },
                icon: const Icon(Icons.save_rounded),
                label: const Text('Save Account Business Profile'),
              ),
            ],
          ),
        ),
      ],
    );
  }

  // --- TAB 5: Safety & AI Settings ---
  Widget _buildSettingsTab(bool isLight) {
    return ListView(
      children: [
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Anti-Ban Safety & Polling Parameters', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14)),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _maxRepliesCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(
                        labelText: 'Max Replies / Hour / Account',
                        helperText: 'Safety cap to avoid Facebook rate limits (Default: 20)',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: TextField(
                      controller: _buyerCooldownCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(
                        labelText: 'Buyer Cooldown (seconds)',
                        helperText: 'Gap between replies to the same buyer (Default: 30s)',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _replyDelayCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(
                        labelText: 'Human Typing Delay (seconds)',
                        helperText: 'Simulates human typing before sending (Default: 4s)',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: SwitchListTile(
                      title: const Text('Voice / TTS Alerts', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700)),
                      subtitle: const Text('Speaks buyer name and inquiry on arrival', style: TextStyle(fontSize: 11)),
                      value: _ttsAlerts,
                      onChanged: (v) => setState(() => _ttsAlerts = v),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 18),
              const Divider(height: 1),
              const SizedBox(height: 18),

              // Gemini Model & Intelligence Tier
              Row(
                children: [
                  const Icon(Icons.psychology_rounded, size: 20, color: AppColors.primary),
                  const SizedBox(width: 8),
                  const Text('Google Gemini AI Model', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14)),
                ],
              ),
              const SizedBox(height: 6),
              Text(
                'Select the active Gemini model for conversation analysis and reply drafting.',
                style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    flex: 2,
                    child: DropdownButtonFormField<String>(
                                            initialValue: const [
                        'gemini-flash-latest',
                        'gemini-3.8-flash',
                        'gemini-3.6-flash',
                        'gemini-flash-lite-latest',
                        'gemini-3.5-flash-lite',
                        'gemini-3.1-flash-lite',
                        'gemini-omni-1.1-flash',
                        'gemini-pro-latest',
                      ].contains(_aiModelSelected) ? _aiModelSelected : 'gemini-flash-latest',
                      decoration: const InputDecoration(labelText: 'Gemini Model', border: OutlineInputBorder()),
                      items: const [
                        DropdownMenuItem(
                          value: 'gemini-flash-latest',
                          child: Text('gemini-flash-latest (Balanced & Fast — Default)'),
                        ),
                        DropdownMenuItem(
                          value: 'gemini-3.8-flash',
                          child: Text('gemini-3.8-flash (Flagship Multimodal — High Intelligence)'),
                        ),
                        DropdownMenuItem(
                          value: 'gemini-3.6-flash',
                          child: Text('gemini-3.6-flash (Production Flash — Stable Throughput)'),
                        ),
                        DropdownMenuItem(
                          value: 'gemini-flash-lite-latest',
                          child: Text('gemini-flash-lite-latest (Ultra-Fast — Lowest Latency)'),
                        ),
                        DropdownMenuItem(
                          value: 'gemini-3.5-flash-lite',
                          child: Text('gemini-3.5-flash-lite (Next-Gen Sub-Second Lite)'),
                        ),
                        DropdownMenuItem(
                          value: 'gemini-3.1-flash-lite',
                          child: Text('gemini-3.1-flash-lite (Lightweight Workhorse)'),
                        ),
                        DropdownMenuItem(
                          value: 'gemini-omni-1.1-flash',
                          child: Text('gemini-omni-1.1-flash (Omni Audio/Video/Vision Copilot)'),
                        ),
                        DropdownMenuItem(
                          value: 'gemini-pro-latest',
                          child: Text('gemini-pro-latest (Deep Reasoning & Policy Guard)'),
                        ),
                      ],
                      onChanged: (val) {
                        if (val != null) setState(() => _aiModelSelected = val);
                      },
                    ),
                  ),
                  const SizedBox(width: 12),
                  OutlinedButton.icon(
                    onPressed: _testingModel
                        ? null
                        : () async {
                            setState(() {
                              _testingModel = true;
                              _modelTestResult = 'Testing model...';
                            });
                            try {
                              if (widget.onTestModel != null) {
                                final res = await widget.onTestModel!(
                                  model: _aiModelSelected,
                                  apiKey: _apiKeyCtrl.text.trim().isNotEmpty ? _apiKeyCtrl.text.trim() : null,
                                );
                                if (mounted) {
                                  setState(() {
                                    _modelTestResult = res['message'] ?? (res['ok'] == true ? 'Connected!' : 'Failed');
                                  });
                                }
                              }
                            } catch (e) {
                              if (mounted) setState(() => _modelTestResult = 'Error: $e');
                            } finally {
                              if (mounted) setState(() => _testingModel = false);
                            }
                          },
                    icon: _testingModel
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.speed_rounded, size: 16),
                    label: const Text('Test Model Latency'),
                  ),
                ],
              ),
              if (_modelTestResult.isNotEmpty) ...[
                const SizedBox(height: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: _modelTestResult.toLowerCase().contains('connected') || _modelTestResult.toLowerCase().contains('responded')
                        ? AppColors.success.withValues(alpha: 0.12)
                        : AppColors.danger.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(
                    _modelTestResult,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                      color: _modelTestResult.toLowerCase().contains('connected') || _modelTestResult.toLowerCase().contains('responded')
                          ? AppColors.success
                          : AppColors.danger,
                    ),
                  ),
                ),
              ],

              const SizedBox(height: 18),
              const Divider(height: 1),
              const SizedBox(height: 18),

              // Human-like Voice Messages (Gemini TTS)
              Row(
                children: [
                  const Icon(Icons.record_voice_over_rounded, size: 20, color: AppColors.primary),
                  const SizedBox(width: 8),
                  const Text('Human Voice Messages (Gemini TTS)', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14)),
                ],
              ),
              const SizedBox(height: 6),
              Text(
                'AI synthesizes high-fidelity human speech and attaches genuine audio voice notes to buyer chats.',
                style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
              ),
              const SizedBox(height: 10),
              SwitchListTile(
                title: const Text('Send Voice Notes on Facebook Marketplace', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700)),
                subtitle: const Text('Generates and uploads a human voice note with every automated reply', style: TextStyle(fontSize: 11)),
                value: _voiceNotesEnabled,
                onChanged: (v) => setState(() => _voiceNotesEnabled = v),
              ),
              if (_voiceNotesEnabled) ...[
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: const ['Puck', 'Aoede', 'Charon', 'Kore', 'Fenrir'].contains(_voiceSelected)
                            ? _voiceSelected
                            : 'Puck',
                        decoration: const InputDecoration(labelText: 'Voice Persona', border: OutlineInputBorder()),
                        items: const [
                          DropdownMenuItem(value: 'Puck', child: Text('Puck (Friendly Male)')),
                          DropdownMenuItem(value: 'Aoede', child: Text('Aoede (Warm Female)')),
                          DropdownMenuItem(value: 'Charon', child: Text('Charon (Calm Male)')),
                          DropdownMenuItem(value: 'Kore', child: Text('Kore (Gentle Female)')),
                          DropdownMenuItem(value: 'Fenrir', child: Text('Fenrir (Energetic Male)')),
                        ],
                        onChanged: (val) {
                          if (val != null) setState(() => _voiceSelected = val);
                        },
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: const ['voice_and_text', 'voice_only', 'text_only'].contains(_voiceDeliveryMode)
                            ? _voiceDeliveryMode
                            : 'voice_and_text',
                        decoration: const InputDecoration(labelText: 'Delivery Mode', border: OutlineInputBorder()),
                        items: const [
                          DropdownMenuItem(value: 'voice_and_text', child: Text('Voice Note + Text (Recommended)')),
                          DropdownMenuItem(value: 'voice_only', child: Text('Voice Note Only')),
                          DropdownMenuItem(value: 'text_only', child: Text('Text Only')),
                        ],
                        onChanged: (val) {
                          if (val != null) setState(() => _voiceDeliveryMode = val);
                        },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                AudioWaveformPlayer(
                  voiceName: _voiceSelected,
                  deliveryMode: _voiceDeliveryMode,
                  isPlaying: _testingVoice,
                  statusText: _voiceTestResult,
                  onPlayToggle: () async {
                    if (_testingVoice) {
                      setState(() {
                        _testingVoice = false;
                        _voiceTestResult = 'Playback stopped.';
                      });
                      return;
                    }
                    setState(() {
                      _testingVoice = true;
                      _voiceTestResult = 'Synthesizing voice note...';
                    });
                    try {
                      if (widget.onTestVoice != null) {
                        final res = await widget.onTestVoice!(
                          voice: _voiceSelected,
                          text: 'Hi there! Yes, this item is still available. When would you like to pick it up?',
                          apiKey: _apiKeyCtrl.text.trim().isNotEmpty ? _apiKeyCtrl.text.trim() : null,
                        );
                        if (mounted) {
                          setState(() {
                            _voiceTestResult = res['message'] ?? (res['ok'] == true ? 'Playing voice sample!' : 'Synthesis failed');
                          });
                        }
                      }
                    } catch (e) {
                      if (mounted) setState(() => _voiceTestResult = 'Voice error: $e');
                    } finally {
                      if (mounted) setState(() => _testingVoice = false);
                    }
                  },
                ),
              ],

              _buildRentalVoiceSection(isLight),

              const SizedBox(height: 18),
              const Divider(height: 1),
              const SizedBox(height: 18),

              // Gemini API Key Field
              TextField(
                controller: _apiKeyCtrl,
                obscureText: true,
                decoration: const InputDecoration(
                  labelText: 'Custom Google Gemini API Key (Optional Override)',
                  hintText: 'AIzaSy... or leave blank to use global settings key',
                  helperText: 'Default test key is pre-configured for instant out-of-the-box operation',
                  border: OutlineInputBorder(),
                ),
              ),

              const SizedBox(height: 16),
              const Text('Global AI Prompt Instructions & Preset', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14)),
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                initialValue: _presets.contains(_promptPresetSelected) ? _promptPresetSelected : null,
                decoration: const InputDecoration(labelText: 'Prompt Preset Template', border: OutlineInputBorder()),
                items: _presets.map((p) => DropdownMenuItem(value: p, child: Text(p))).toList(),
                onChanged: (val) {
                  if (val != null) {
                    setState(() => _promptPresetSelected = val);
                  }
                },
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _customInstructionsCtrl,
                maxLines: 4,
                decoration: const InputDecoration(
                  labelText: 'Custom AI Assistant Directives',
                  hintText: 'Rules for the AI when responding to marketplace buyers...',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 18),
              FilledButton.icon(
                onPressed: () async {
                  await widget.onSaveSettings({
                    'max_replies_per_hour': int.tryParse(_maxRepliesCtrl.text) ?? 20,
                    'buyer_cooldown_seconds': int.tryParse(_buyerCooldownCtrl.text) ?? 30,
                    'reply_delay_seconds': int.tryParse(_replyDelayCtrl.text) ?? 4,
                    'tts_alerts': _ttsAlerts,
                    'ai_model': _aiModelSelected,
                    'voice_messages_enabled': _voiceNotesEnabled,
                    'voice_name': _voiceSelected,
                    'voice_delivery_mode': _voiceDeliveryMode,
                    'rental_voice_reply_enabled': _rentalVoiceEnabled,
                    'rental_voice_id': _rentalVoiceSelected,
                    'rental_voice_engine': _rentalVoiceEngine,
                    'rental_voice_delivery_mode': _rentalDeliveryMode,
                    'voice_to_voice_loop': _voiceToVoiceLoop,
                    'custom_api_key': _apiKeyCtrl.text.trim(),
                    'prompt_preset': _promptPresetSelected,
                    'custom_instructions': _customInstructionsCtrl.text,
                  });
                  if (mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('Safety, Gemini Model & Voice settings saved!')),
                    );
                  }
                },
                icon: const Icon(Icons.save_rounded),
                label: const Text('Save Auto-Reply & Voice Settings'),
              ),
            ],
          ),
        ),
      ],
    );
  }
  Widget _buildRentalVoiceSection(bool isLight) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 18),
        const Divider(height: 1),
        const SizedBox(height: 18),
        Row(
          children: [
            Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: AppColors.primary.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Icon(Icons.home_work_rounded, size: 20, color: AppColors.primary),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Text(
                        'Realistic Voice Reply for Home Rentals',
                        style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: AppColors.success.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(4),
                          border: Border.all(color: AppColors.success.withValues(alpha: 0.4)),
                        ),
                        child: const Text(
                          'NEURAL LEASING AGENT',
                          style: TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                            color: AppColors.success,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 3),
                  Text(
                    'When prospective tenants inquire about rent, tours, deposits, or bedrooms, OmniSeller automatically generates and sends an ultra-realistic human leasing agent voice note.',
                    style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text(
            'Enable Realistic Voice Replies for Rental Inquiries',
            style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
          ),
          subtitle: const Text(
            'Automatically detects property & rental questions and dispatches a warm, authentic human voice note into Messenger',
            style: TextStyle(fontSize: 11),
          ),
          value: _rentalVoiceEnabled,
          onChanged: (v) => setState(() => _rentalVoiceEnabled = v),
        ),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text(
            'Buyer Voice-to-Text & Voice-to-Voice Loop',
            style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
          ),
          subtitle: const Text(
            'Automatically transcribes incoming buyer audio notes and acknowledges their voice message directly',
            style: TextStyle(fontSize: 11),
          ),
          value: _voiceToVoiceLoop,
          onChanged: (v) => setState(() => _voiceToVoiceLoop = v),
        ),
        if (_rentalVoiceEnabled) ...[
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                flex: 2,
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: const [
                    'en-US-JennyNeural',
                    'en-US-GuyNeural',
                    'en-US-AriaNeural',
                    'en-US-ChristopherNeural',
                    'ur-PK-UzmaNeural',
                    'ur-PK-AsadNeural',
                  ].contains(_rentalVoiceSelected) ? _rentalVoiceSelected : 'en-US-JennyNeural',
                  decoration: const InputDecoration(
                    labelText: 'Leasing Agent Voice Persona',
                    border: OutlineInputBorder(),
                  ),
                  items: const [
                    DropdownMenuItem(
                      value: 'en-US-JennyNeural',
                      child: Text('Jenny (English • Warm & Friendly Property Manager)'),
                    ),
                    DropdownMenuItem(
                      value: 'en-US-GuyNeural',
                      child: Text('Guy (English • Professional Leasing Agent)'),
                    ),
                    DropdownMenuItem(
                      value: 'en-US-AriaNeural',
                      child: Text('Aria (English • Polished Real Estate Specialist)'),
                    ),
                    DropdownMenuItem(
                      value: 'en-US-ChristopherNeural',
                      child: Text('Christopher (English • Experienced Broker)'),
                    ),
                    DropdownMenuItem(
                      value: 'ur-PK-UzmaNeural',
                      child: Text('Uzma (Urdu • Native Pakistani Property Manager)'),
                    ),
                    DropdownMenuItem(
                      value: 'ur-PK-AsadNeural',
                      child: Text('Asad (Urdu • Native Pakistani Real Estate Consultant)'),
                    ),
                  ],
                  onChanged: (val) {
                    if (val != null) setState(() => _rentalVoiceSelected = val);
                  },
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                flex: 1,
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: const ['voice_and_text', 'voice_only', 'text_only'].contains(_rentalDeliveryMode)
                      ? _rentalDeliveryMode
                      : 'voice_and_text',
                  decoration: const InputDecoration(labelText: 'Delivery Mode', border: OutlineInputBorder()),
                  items: const [
                    DropdownMenuItem(
                      value: 'voice_and_text',
                      child: Text('Voice Note + Text (Recommended)'),
                    ),
                    DropdownMenuItem(
                      value: 'voice_only',
                      child: Text('Voice Note Only'),
                    ),
                    DropdownMenuItem(
                      value: 'text_only',
                      child: Text('Text Only'),
                    ),
                  ],
                  onChanged: (val) {
                    if (val != null) setState(() => _rentalDeliveryMode = val);
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: const [
                    'AVAILABILITY',
                    'PRICE_DEPOSIT',
                    'TOUR_VIEWING',
                    'APPLICATION',
                    'PETS_POLICIES',
                    'SPECS',
                  ].contains(_rentalPreviewIntent) ? _rentalPreviewIntent : 'AVAILABILITY',
                  decoration: const InputDecoration(
                    labelText: 'Sample Inquiry Scenario',
                    border: OutlineInputBorder(),
                  ),
                  items: const [
                    DropdownMenuItem(
                      value: 'AVAILABILITY',
                      child: Text('Availability ("Is this house available?")'),
                    ),
                    DropdownMenuItem(
                      value: 'PRICE_DEPOSIT',
                      child: Text('Rent & Deposit ("What is the rent and deposit?")'),
                    ),
                    DropdownMenuItem(
                      value: 'TOUR_VIEWING',
                      child: Text('Tour Scheduling ("Can I come see the place today?")'),
                    ),
                    DropdownMenuItem(
                      value: 'APPLICATION',
                      child: Text('Application ("How do I apply and credit requirements?")'),
                    ),
                    DropdownMenuItem(
                      value: 'PETS_POLICIES',
                      child: Text('Pets Policy ("Are dogs or cats allowed?")'),
                    ),
                    DropdownMenuItem(
                      value: 'SPECS',
                      child: Text('Layout & Specs ("How many bedrooms and parking?")'),
                    ),
                  ],
                  onChanged: (val) {
                    if (val != null) setState(() => _rentalPreviewIntent = val);
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: isLight ? Colors.grey.shade100 : const Color(0xFF161922),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: isLight ? Colors.grey.shade300 : const Color(0xFF262A36)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.record_voice_over_rounded, size: 14, color: AppColors.primary),
                    const SizedBox(width: 6),
                    Text(
                      'Spoken Voice Script Preview (${_rentalVoiceSelected.contains("ur-PK") ? "Urdu" : "English"})',
                      style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  _getRentalSampleText(_rentalPreviewIntent, _rentalVoiceSelected.contains('ur-PK')),
                  style: TextStyle(
                    fontSize: 12,
                    fontStyle: FontStyle.italic,
                    color: isLight ? Colors.black87 : Colors.white70,
                    height: 1.4,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          AudioWaveformPlayer(
            voiceName: _rentalVoiceSelected,
            deliveryMode: _rentalDeliveryMode,
            isPlaying: _testingRentalVoice,
            statusText: _rentalVoiceTestResult,
            sampleDurationSeconds: 6,
            onPlayToggle: () async {
              if (_testingRentalVoice) {
                setState(() {
                  _testingRentalVoice = false;
                  _rentalVoiceTestResult = 'Playback stopped.';
                });
                return;
              }
              setState(() {
                _testingRentalVoice = true;
                _rentalVoiceTestResult = 'Synthesizing realistic rental voice note...';
              });
              try {
                if (widget.onTestRentalVoice != null) {
                  final res = await widget.onTestRentalVoice!(
                    voiceId: _rentalVoiceSelected,
                    intent: _rentalPreviewIntent,
                    price: r'$1,500/mo',
                    location: 'Local Area',
                  );
                  if (mounted) {
                    setState(() {
                      _rentalVoiceTestResult = res['message'] ?? (res['ok'] == true ? 'Playing voice note!' : 'Synthesis failed');
                    });
                  }
                }
              } catch (e) {
                if (mounted) setState(() => _rentalVoiceTestResult = 'Voice error: $e');
              } finally {
                if (mounted) setState(() => _testingRentalVoice = false);
              }
            },
          ),
        ],
      ],
    );
  }

  String _getRentalSampleText(String intent, bool isUrdu) {
    if (isUrdu) {
      if (intent == 'AVAILABILITY') {
        return 'السلام علیکم! رینٹل پراپرٹی کے بارے میں پوچھنے کا شکریہ۔ جی ہاں یہ مکان ابھی بالکل دستیاب ہے۔ کیا آپ اس ہفتے اس کا وزٹ کرنا چاہیں گے؟';
      }
      if (intent == 'PRICE_DEPOSIT') {
        return 'السلام علیکم! اس کا کرایہ پندرہ سو ڈالر ہے، اور سیکیورٹی ڈپازٹ ایک ماہ کا کرایہ ہے۔ کیا آپ وزٹ کا ٹائم فکس کرنا چاہتے ہیں؟';
      }
      if (intent == 'TOUR_VIEWING') {
        return 'السلام علیکم! آپ کا وزٹ شیڈول کرنے میں مجھے خوشی ہوگی۔ ہمارے پاس آج دوپہر اور کل کے ٹائم سلاٹس خالی ہیں۔ آپ کو کون سا وقت مناسب رہے گا؟';
      }
      return 'السلام علیکم! رینٹل پراپرٹی میں دلچسپی لینے کا شکریہ۔ اگر آپ کا کوئی سوال ہے یا وزٹ کرنا چاہتے ہیں تو مجھے ضرور بتائیں۔';
    }

    if (intent == 'AVAILABILITY') {
      return '"Hey Sarah! Thanks so much for reaching out about the rental home. Yes, it is currently available and ready for move-in! It\'s a wonderful, clean property with great natural lighting. When are you looking to move, and would you like to come by for a quick in-person tour this week?"';
    }
    if (intent == 'PRICE_DEPOSIT') {
      return '"Hey Sarah! The rent is \$1,500 per month, and the security deposit is one month\'s rent. Water and trash services are included, so it\'s very manageable. Would you like me to send over the application link or schedule a tour?"';
    }
    if (intent == 'TOUR_VIEWING') {
      return '"Hey Sarah! We would love to show you around the property! I have tour openings available both this afternoon and tomorrow morning. What day and time works best for your schedule to come take a look?"';
    }
    if (intent == 'APPLICATION') {
      return '"Hey Sarah! Applying is super quick and straightforward. All we ask for is standard proof of income and a quick background check. Would you like me to drop the online application link right here in chat for you?"';
    }
    if (intent == 'PETS_POLICIES') {
      return '"Hey Sarah! Yes, pets are welcome with a small refundable deposit! The property has great areas nearby for walks as well. What kind of pet do you have, and would you like to schedule a showing?"';
    }
    return '"Hey Sarah! The property offers a spacious, bright layout with generous closets and parking. Everything is clean and move-in ready. Would you like to come tour it this week so you can see the layout firsthand?"';
  }
}
