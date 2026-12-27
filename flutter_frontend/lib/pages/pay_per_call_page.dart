import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/glass_card.dart';

class PayPerCallPage extends StatefulWidget {
  const PayPerCallPage({super.key, this.backend});

  final BackendClient? backend;

  @override
  State<PayPerCallPage> createState() => _PayPerCallPageState();
}

class _PayPerCallPageState extends State<PayPerCallPage> with SingleTickerProviderStateMixin {
  late TabController _tabController;

  bool _loading = true;
  String _loadError = '';

  // Metrics
  double _totalRevenueUsd = 0.0;
  int _totalCalls = 0;
  int _qualifiedCalls = 0;
  double _healthScorePct = 100.0;

  // Data lists
  List<dynamic> _niches = [];
  List<dynamic> _campaigns = [];
  List<dynamic> _groupPosts = [];
  List<dynamic> _huntedLeads = [];
  List<dynamic> _ghostingAudits = [];
  bool _telegramConfigured = false;

  // Ad Generator State
  String _selectedNicheId = 'auto_insurance';
  final String _targetCity = 'Dallas, TX';
  Map<String, dynamic>? _generatedAd;

  // Admin question solver state
  final TextEditingController _questionInputController = TextEditingController();
  List<String> _solvedAnswers = [];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 4, vsync: this);
    _loadAllData();
  }

  @override
  void dispose() {
    _tabController.dispose();
    _questionInputController.dispose();
    super.dispose();
  }

  Future<void> _loadAllData() async {
    setState(() {
      _loading = true;
      _loadError = '';
    });
    if (widget.backend == null) {
      _populateMockData();
      setState(() => _loading = false);
      return;
    }

    try {
      final results = await Future.wait([
        widget.backend!.get('/v1/ppc/summary'),
        widget.backend!.get('/v1/ppc/niches'),
        widget.backend!.get('/v1/ppc/campaigns'),
        widget.backend!.get('/v1/groups/posts'),
        widget.backend!.get('/v1/hunting/leads'),
        widget.backend!.get('/v1/ghosting/audits'),
        widget.backend!.get('/v1/ghosting/summary'),
        widget.backend!.get('/v1/telegram/status'),
      ]);
      final summaryRes = results[0];
      if (summaryRes['ok'] == true && summaryRes['summary'] != null) {
        final s = summaryRes['summary'];
        _totalRevenueUsd = (s['total_revenue_usd'] as num?)?.toDouble() ?? 0.0;
        _totalCalls = (s['total_calls'] as num?)?.toInt() ?? 0;
        _qualifiedCalls = (s['qualified_calls'] as num?)?.toInt() ?? 0;
      }

      final nichesRes = results[1];
      if (nichesRes['ok'] == true) {
        _niches = nichesRes['niches'] as List<dynamic>? ?? [];
      }

      final campsRes = results[2];
      if (campsRes['ok'] == true) {
        _campaigns = campsRes['campaigns'] as List<dynamic>? ?? [];
      }

      final postsRes = results[3];
      if (postsRes['ok'] == true) {
        _groupPosts = postsRes['posts'] as List<dynamic>? ?? [];
      }

      final leadsRes = results[4];
      if (leadsRes['ok'] == true) {
        _huntedLeads = leadsRes['leads'] as List<dynamic>? ?? [];
      }

      final auditsRes = results[5];
      if (auditsRes['ok'] == true) {
        _ghostingAudits = auditsRes['audits'] as List<dynamic>? ?? [];
      }

      final ghostSummary = results[6];
      if (ghostSummary['ok'] == true && ghostSummary['summary'] != null) {
        _healthScorePct = (ghostSummary['summary']['health_score_pct'] as num?)?.toDouble() ?? 100.0;
      }

      final tgRes = results[7];
      if (tgRes['ok'] == true) {
        _telegramConfigured = tgRes['configured'] == true;
      }
    } catch (e) {
      _loadError = 'Unable to load Pay-Per-Call data: $e';
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _populateMockData() {
    _totalRevenueUsd = 480.0;
    _totalCalls = 9;
    _qualifiedCalls = 7;
    _healthScorePct = 94.2;
    _niches = [
      {'niche_id': 'auto_insurance', 'display_name': 'Auto Insurance Relief', 'min_payout_usd': 40.0, 'max_payout_usd': 80.0},
      {'niche_id': 'aca_healthcare', 'display_name': 'ACA Healthcare Subsidies', 'min_payout_usd': 50.0, 'max_payout_usd': 90.0},
      {'niche_id': 'roofing', 'display_name': 'Storm Damage & Roof Repair', 'min_payout_usd': 75.0, 'max_payout_usd': 150.0},
      {'niche_id': 'solar', 'display_name': 'Residential Solar Incentives', 'min_payout_usd': 80.0, 'max_payout_usd': 160.0},
      {'niche_id': 'junk_cars', 'display_name': 'Instant Cash for Junk Cars', 'min_payout_usd': 35.0, 'max_payout_usd': 70.0},
    ];
    _campaigns = [
      {'id': 'ppc_1', 'name': 'Texas Auto Relief', 'niche_id': 'auto_insurance', 'total_calls': 6, 'qualified_calls': 5, 'total_revenue_usd': 320.0, 'phone_numbers': ['(800) 555-0199']},
      {'id': 'ppc_2', 'name': 'Florida Storm Roofing', 'niche_id': 'roofing', 'total_calls': 3, 'qualified_calls': 2, 'total_revenue_usd': 160.0, 'phone_numbers': ['(888) 555-0244']},
    ];
    _huntedLeads = [
      {'id': 'lead_1', 'author_name': 'David Miller', 'niche_keyword': 'car insurance', 'detected_intent_snippet': 'looking for cheap full coverage car insurance in dallas', 'outreach_status': 'new', 'generated_pitch': 'Hey David, saw you were looking for car insurance in Dallas. We have state rate reductions active right now!'},
      {'id': 'lead_2', 'author_name': 'Sarah Jenkins', 'niche_keyword': 'roof repair', 'detected_intent_snippet': 'need a roofer after yesterday hail storm', 'outreach_status': 'contacted', 'generated_pitch': 'Hi Sarah! We have certified local roofers offering zero out-of-pocket insurance claim assistance.'},
    ];
    _ghostingAudits = [
      {'listing_id': 'lst_1', 'title': 'Affordable Auto Insurance Comparison', 'location': 'Dallas, TX', 'is_indexed': true, 'status': 'HEALTHY_INDEXED'},
      {'listing_id': 'lst_2', 'title': 'Cash For Junk Cars Free Towing', 'location': 'Houston, TX', 'is_indexed': false, 'status': 'GHOSTED_SHADOWBANNED'},
    ];
  }

  Future<void> _generateAd() async {
    if (widget.backend != null) {
      try {
        final res = await widget.backend!.post('/v1/ppc/generate-ad', {
          'niche_id': _selectedNicheId,
          'target_city': _targetCity,
        });
        if (res['ok'] == false) {
          throw StateError(
            res['message']?.toString() ?? res['error']?.toString() ?? 'Failed to generate ad copy',
          );
        }
        if (!mounted) return;
        setState(() {
          _generatedAd = res;
        });
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Ad generation failed: $e'),
            backgroundColor: AppColors.danger,
          ),
        );
      }
    } else {
      setState(() {
        _generatedAd = {
          'title': 'Auto Insurance Relief - Dallas Area',
          'description': 'Drivers who haven\'t had an accident in 2 years can qualify for up to \$610/year rate reductions.\n\nCall now: (800) 555-0199',
          'price': '0',
          'phone': '(800) 555-0199',
        };
      });
    }
  }

  Future<void> _simulateCall() async {
    if (_campaigns.isEmpty) return;
    final campId = _campaigns.first['id'];
    if (widget.backend != null) {
      try {
        final res = await widget.backend!.post('/v1/ppc/record-call', {
          'campaign_id': campId,
          'caller_phone': '2145550188',
          'duration_secs': 125,
        });
        await _loadAllData();
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Call Logged! Duration: 125s | Qualified: ${res['qualified']} | Earned: \$${res['payout_usd']}'),
            backgroundColor: AppColors.mint,
          ),
        );
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Error: $e')));
      }
    }
  }

  Future<void> _solveAdminQuestions() async {
    final text = _questionInputController.text.trim();
    if (text.isEmpty) return;
    final questions = text.split('\n').where((q) => q.trim().isNotEmpty).toList();
    if (widget.backend != null) {
      try {
        final res = await widget.backend!.post('/v1/groups/solve-questions', {'questions': questions});
        if (!mounted) return;
        if (res['ok'] == true && res['answers'] != null) {
          setState(() {
            _solvedAnswers = List<String>.from(res['answers']);
          });
        }
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Failed: $e')));
      }
    } else {
      setState(() {
        _solvedAnswers = questions.map((q) => 'Yes, I agree to follow all group rules and treat all members with respect.').toList();
      });
    }
  }

  Future<void> _remediateGhosted(String listingId) async {
    if (widget.backend != null) {
      try {
        final res = await widget.backend!.post('/v1/ghosting/remediate', {'listing_id': listingId});
        await _loadAllData();
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(res['message'] ?? 'Remediation scheduled!'),
            backgroundColor: AppColors.primary,
          ),
        );
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Error: $e')));
      }
    }
  }

  Future<void> _testTelegram() async {
    if (widget.backend != null) {
      try {
        final res = await widget.backend!.post('/v1/telegram/test', {});
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(res['ok'] == true ? 'Telegram connected: ${res['message']}' : 'Telegram error: ${res['error']}'),
            backgroundColor: res['ok'] == true ? AppColors.mint : AppColors.error,
          ),
        );
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Error: $e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: AppColors.mint))
          : SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Page Header
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                                  borderRadius: BorderRadius.circular(6),
                                  border: Border.all(
                                    color: OmniSellerBrand.orange.withValues(alpha: 0.35),
                                    width: 1,
                                  ),
                                ),
                                child: const Text(
                                  'COMMERCIAL ARBITRAGE OS',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.w700,
                                    color: OmniSellerBrand.orange,
                                    letterSpacing: 0.6,
                                  ),
                                ),
                              ),
                              const SizedBox(width: 8),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                                  borderRadius: BorderRadius.circular(6),
                                  border: Border.all(
                                    color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.controlBorder,
                                    width: 1,
                                  ),
                                ),
                                child: Text(
                                  'HIGH PAYOUT (\$40 - \$160/CALL)',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.w600,
                                    color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
                                    letterSpacing: 0.5,
                                  ),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          const Text(
                            'Pay-Per-Call Affiliate & Commercial Radar',
                            style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, letterSpacing: -0.5),
                          ),
                          Text(
                            'Monetize buyer demand beyond physical items. Deploy trackable phone campaigns, auto group bumps, & ghosting defense.',
                            style: TextStyle(fontSize: 12, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
                          ),
                        ],
                      ),
                      Row(
                        children: [
                          FilledButton.icon(
                            onPressed: _simulateCall,
                            icon: const Icon(PhosphorIcons.phoneCall, size: 15),
                            label: const Text('Simulate Call Payout', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 12)),
                            style: FilledButton.styleFrom(
                              backgroundColor: OmniSellerBrand.orange,
                              foregroundColor: Colors.white,
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                            ),
                          ),
                          const SizedBox(width: 10),
                          IconButton(
                            icon: const Icon(Icons.refresh_rounded),
                            onPressed: _loadAllData,
                            tooltip: 'Refresh All Engines',
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 18),

                  if (_loadError.isNotEmpty) ...[
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                      decoration: BoxDecoration(
                        color: AppColors.danger.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: AppColors.danger.withValues(alpha: 0.45)),
                      ),
                      child: Row(
                        children: [
                          const Icon(Icons.error_outline_rounded, color: AppColors.danger, size: 18),
                          const SizedBox(width: 10),
                          Expanded(child: Text(_loadError, style: const TextStyle(fontSize: 12.5))),
                          TextButton(onPressed: _loadAllData, child: const Text('Retry')),
                        ],
                      ),
                    ),
                    const SizedBox(height: 14),
                  ],

                  // ─── API Keys Required ────────────────────────────────────────────
                  _ApiKeyRequiredBanner(isLight: isLight),
                  const SizedBox(height: 14),

                  // ─── What Each Tab Does ───────────────────────────────────────────
                  _TabGuidePanel(isLight: isLight),
                  const SizedBox(height: 18),

                  // 4 High-Impact Metric Cards
                  Row(
                    children: [
                      Expanded(
                        child: _MetricCard(
                          title: 'TOTAL CALL REVENUE',
                          value: '\$${_totalRevenueUsd.toStringAsFixed(0)}',
                          subtitle: 'USD Lifetime Affiliate Payout',
                          icon: Icons.payments_rounded,
                          accentColor: AppColors.mint,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: _MetricCard(
                          title: 'QUALIFIED CALLS',
                          value: '$_qualifiedCalls / $_totalCalls',
                          subtitle: '${_totalCalls > 0 ? ((_qualifiedCalls / _totalCalls) * 100).toStringAsFixed(0) : 0}% Qualification Rate',
                          icon: Icons.phone_in_talk_rounded,
                          accentColor: AppColors.primary,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: _MetricCard(
                          title: 'SEARCH HEALTH SCORE',
                          value: '${_healthScorePct.toStringAsFixed(0)}%',
                          subtitle: '${_ghostingAudits.where((a) => a['is_indexed'] == false).length} Ghosted Listings Detected',
                          icon: Icons.visibility_rounded,
                          accentColor: _healthScorePct >= 90 ? AppColors.mint : AppColors.warning,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: _MetricCard(
                          title: 'TELEGRAM MOBILE CLOSING',
                          value: _telegramConfigured ? 'CONNECTED' : 'STANDBY',
                          subtitle: '1-Tap Remote Push Replies',
                          icon: Icons.send_rounded,
                          accentColor: _telegramConfigured ? AppColors.mint : AppColors.textMuted,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 18),

                  // Interactive Tabs
                  Container(
                    decoration: BoxDecoration(
                      color: isLight ? Colors.white : AppColors.surface,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
                    ),
                    child: TabBar(
                      controller: _tabController,
                      indicatorColor: OmniSellerBrand.orange,
                      labelColor: OmniSellerBrand.orange,
                      unselectedLabelColor: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
                      labelStyle: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13),
                      tabs: const [
                        Tab(icon: Icon(Icons.campaign_rounded, size: 16), text: 'Affiliate Niches & Ad Studio'),
                        Tab(icon: Icon(Icons.groups_rounded, size: 16), text: 'Auto Group Posting & 4h Bump'),
                        Tab(icon: Icon(Icons.radar_rounded, size: 16), text: 'AI Client Hunting Radar'),
                        Tab(icon: Icon(Icons.security_rounded, size: 16), text: 'Ghosting Radar & Telegram Closing'),
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),

                  // Tab Views
                  SizedBox(
                    height: 820,
                    child: TabBarView(
                      controller: _tabController,
                      children: [
                        _buildAffiliateNichesTab(isLight),
                        _buildGroupPostingTab(isLight),
                        _buildClientHuntingTab(isLight),
                        _buildGhostingAndTelegramTab(isLight),
                      ],
                    ),
                  ),
                ],
              ),
            ),
    );
  }

  Widget _buildAffiliateNichesTab(bool isLight) {
    return ListView(
      children: [
        // 5 Commercial Niches Grid
        const Text('5 HIGH-PAYOUT AFFILIATE NICHES', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13, letterSpacing: 1.1)),
        const SizedBox(height: 10),
        GridView.builder(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: 5,
            crossAxisSpacing: 10,
            mainAxisSpacing: 10,
            childAspectRatio: 1.45,
          ),
          itemCount: _niches.length,
          itemBuilder: (context, index) {
            final n = _niches[index];
            final isSelected = _selectedNicheId == n['niche_id'];
            return InkWell(
              onTap: () {
                setState(() => _selectedNicheId = n['niche_id']);
                _generateAd();
              },
              borderRadius: BorderRadius.circular(12),
              child: Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: isSelected ? AppColors.primary.withValues(alpha: 0.15) : (isLight ? Colors.white : AppColors.card),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: isSelected ? AppColors.primary : (isLight ? AppColors.lightBorder : AppColors.border),
                    width: isSelected ? 2 : 1,
                  ),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(n['display_name'] ?? '', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                      decoration: BoxDecoration(
                        color: AppColors.mint.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: Text(
                        '\$${n['min_payout_usd']?.toStringAsFixed(0)} - \$${n['max_payout_usd']?.toStringAsFixed(0)} / Call',
                        style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 11, color: AppColors.mint),
                      ),
                    ),
                  ],
                ),
              ),
            );
          },
        ),
        const SizedBox(height: 20),

        // Live Dynamic Ad Generator Panel
        GlassCard(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('DYNAMIC LISTING & COMMUNITY AD STUDIO', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
                  ElevatedButton.icon(
                    onPressed: _generateAd,
                    icon: const Icon(Icons.bolt_rounded, size: 16),
                    label: const Text('Generate Fresh Variation'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppColors.primary,
                      foregroundColor: Colors.white,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              if (_generatedAd != null) ...[
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: isLight ? const Color(0xFFF8FAFC) : const Color(0xFF07070A),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(
                            child: Text(
                              _generatedAd!['title'] ?? '',
                              style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15),
                            ),
                          ),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                            decoration: BoxDecoration(
                              color: AppColors.mint.withValues(alpha: 0.15),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: Text(
                              'Phone: ${_generatedAd!['phone'] ?? ''}',
                              style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 12, color: AppColors.mint),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      SelectableText(
                        _generatedAd!['description'] ?? '',
                        style: TextStyle(fontSize: 12, height: 1.4, color: isLight ? AppColors.lightTextPrimary : AppColors.textPrimary),
                      ),
                      const SizedBox(height: 10),
                      Align(
                        alignment: Alignment.centerRight,
                        child: OutlinedButton.icon(
                          onPressed: () {
                            Clipboard.setData(ClipboardData(text: '${_generatedAd!['title']}\n\n${_generatedAd!['description']}'));
                            ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Copied ad to clipboard!')));
                          },
                          icon: const Icon(Icons.copy_rounded, size: 14),
                          label: const Text('Copy to Clipboard', style: TextStyle(fontSize: 11)),
                        ),
                      ),
                    ],
                  ),
                ),
              ] else ...[
                const Text('Select a niche above and click Generate to produce a high-converting, compliant ad package.'),
              ],
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildGroupPostingTab(bool isLight) {
    return ListView(
      children: [
        // Admin Question Solver Box
        GlassCard(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('GEMINI 2.5 FLASH ADMIN QUESTION AUTO-SOLVER', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
              const SizedBox(height: 6),
              Text(
                'Paste group entry questions or rules to get instant, 100% compliant human answers to guarantee group approval.',
                style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _questionInputController,
                maxLines: 3,
                decoration: InputDecoration(
                  hintText: 'e.g. Do you agree to follow rules? Where are you located? Why do you want to join?',
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                  filled: true,
                  fillColor: isLight ? Colors.white : AppColors.surface,
                ),
              ),
              const SizedBox(height: 10),
              ElevatedButton.icon(
                onPressed: _solveAdminQuestions,
                icon: const Icon(Icons.psychology_rounded, size: 16),
                label: const Text('Solve Questions'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppColors.primary,
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
              ),
              if (_solvedAnswers.isNotEmpty) ...[
                const SizedBox(height: 12),
                const Text('Generated Compliant Answers:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                const SizedBox(height: 6),
                ...List.generate(_solvedAnswers.length, (i) => Container(
                  margin: const EdgeInsets.only(bottom: 6),
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppColors.mint.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: AppColors.mint.withValues(alpha: 0.3)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.check_circle_rounded, size: 16, color: AppColors.mint),
                      const SizedBox(width: 8),
                      Expanded(child: SelectableText(_solvedAnswers[i], style: const TextStyle(fontSize: 12))),
                    ],
                  ),
                )),
              ],
            ],
          ),
        ),
        const SizedBox(height: 16),

        // 4-Hour Post Bump List
        const Text('ACTIVE GROUP POSTS & 4-HOUR BUMP LOOP', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
        const SizedBox(height: 10),
        if (_groupPosts.isEmpty)
          Container(
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              color: isLight ? Colors.white : AppColors.card,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
            ),
            child: const Center(child: Text('No group posts currently active. Dispatch listings to start the 4h bump loop.')),
          )
        else
          ..._groupPosts.map((p) => Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: GlassCard(
              padding: const EdgeInsets.all(12),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(p['group_name'] ?? 'Community Group', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
                      const SizedBox(height: 4),
                      Text('Composer: ${p['composer_type']} | Bumps: ${p['bump_count'] ?? 0}', style: const TextStyle(fontSize: 11, color: AppColors.textMuted)),
                    ],
                  ),
                ],
              ),
            ),
          )),
      ],
    );
  }

  Widget _buildClientHuntingTab(bool isLight) {
    return ListView(
      children: [
        // Admin Whitelist Defense Banner
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: AppColors.mint.withValues(alpha: 0.12),
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: AppColors.mint.withValues(alpha: 0.35)),
          ),
          child: const Row(
            children: [
              Icon(Icons.verified_user_rounded, color: AppColors.mint, size: 22),
              SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('ADMIN WHITELIST DEFENSE: ACTIVE', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 12, color: AppColors.mint)),
                    Text('OmniSeller automatically detects and blocks outreach to group admins and moderators to prevent account restrictions.', style: TextStyle(fontSize: 11)),
                  ],
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),

        // Hunted Inbound Leads
        const Text('DETECTED BUYER DEMAND & COMPETITOR POACH RADAR', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
        const SizedBox(height: 10),
        if (_huntedLeads.isEmpty)
          const Text('No buyer inquiries captured yet. Radar scans active group feeds every 10 minutes.')
        else
          ..._huntedLeads.map((lead) => Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: GlassCard(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Row(
                        children: [
                          CircleAvatar(
                            radius: 14,
                            backgroundColor: AppColors.primary.withValues(alpha: 0.2),
                            child: const Icon(Icons.person_rounded, size: 16, color: AppColors.primary),
                          ),
                          const SizedBox(width: 8),
                          Text(lead['author_name'] ?? 'Buyer', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
                        ],
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: lead['outreach_status'] == 'contacted' ? AppColors.mint.withValues(alpha: 0.15) : AppColors.primary.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          (lead['outreach_status'] ?? 'new').toString().toUpperCase(),
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w900,
                            color: lead['outreach_status'] == 'contacted' ? AppColors.mint : AppColors.primary,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text('"${lead['detected_intent_snippet'] ?? ''}"', style: const TextStyle(fontStyle: FontStyle.italic, fontSize: 12)),
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: isLight ? const Color(0xFFF8FAFC) : const Color(0xFF0C0C12),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Row(
                      children: [
                        const Icon(Icons.lightbulb_rounded, size: 16, color: AppColors.warning),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            lead['generated_pitch'] ?? '',
                            style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextPrimary : AppColors.textPrimary),
                          ),
                        ),
                        IconButton(
                          icon: const Icon(Icons.copy_rounded, size: 16),
                          tooltip: 'Copy Pitch',
                          onPressed: () {
                            Clipboard.setData(ClipboardData(text: lead['generated_pitch'] ?? ''));
                            ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Pitch copied!')));
                          },
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          )),
      ],
    );
  }

  Widget _buildGhostingAndTelegramTab(bool isLight) {
    return ListView(
      children: [
        // Telegram Mobile Closing Bot Panel
        GlassCard(
          padding: const EdgeInsets.all(16),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Row(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      color: AppColors.mint.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: const Icon(Icons.send_rounded, color: AppColors.mint, size: 24),
                  ),
                  const SizedBox(width: 14),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('TELEGRAM 1-TAP MOBILE CLOSING BOT', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
                      Text(
                        _telegramConfigured ? 'Status: Active and receiving real-time buyer lead push alerts.' : 'Status: Token not configured. Add Telegram Bot Token in Settings.',
                        style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
                      ),
                    ],
                  ),
                ],
              ),
              ElevatedButton.icon(
                onPressed: _testTelegram,
                icon: const Icon(Icons.notifications_active_rounded, size: 16),
                label: const Text('Send Test Alert'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppColors.mint,
                  foregroundColor: Colors.black,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 20),

        // Ghosting Radar Audits
        const Text('GHOSTING & SHADOWBAN RADAR AUDITS', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
        const SizedBox(height: 10),
        if (_ghostingAudits.isEmpty)
          const Text('No listing audits yet. Run an audit to test public search indexing.')
        else
          ..._ghostingAudits.map((a) {
            final isGhosted = a['is_indexed'] == false;
            return Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: GlassCard(
                padding: const EdgeInsets.all(14),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(a['title'] ?? 'Listing', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13)),
                        const SizedBox(height: 4),
                        Text('Location: ${a['location'] ?? 'Local'} | Search Status: ${a['status']}', style: TextStyle(fontSize: 11, color: isGhosted ? AppColors.error : AppColors.mint)),
                      ],
                    ),
                    if (isGhosted)
                      ElevatedButton.icon(
                        onPressed: () => _remediateGhosted(a['listing_id'] ?? ''),
                        icon: const Icon(Icons.healing_rounded, size: 16),
                        label: const Text('Delist & Mutate Relist'),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppColors.primary,
                          foregroundColor: Colors.white,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                      )
                    else
                      const Icon(Icons.check_circle_rounded, color: AppColors.mint, size: 20),
                  ],
                ),
              ),
            );
          }),
      ],
    );
  }
}

class _MetricCard extends StatelessWidget {
  const _MetricCard({
    required this.title,
    required this.value,
    required this.subtitle,
    required this.icon,
    required this.accentColor,
  });

  final String title;
  final String value;
  final String subtitle;
  final IconData icon;
  final Color accentColor;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.controlBorder,
          width: 1,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                title,
                style: TextStyle(
                  fontSize: 10.5,
                  fontWeight: FontWeight.w700,
                  color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                  letterSpacing: 0.8,
                ),
              ),
              Container(
                width: 26,
                height: 26,
                decoration: BoxDecoration(
                  color: accentColor.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Icon(icon, size: 14, color: accentColor),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            value,
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w700,
              color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
              letterSpacing: -0.5,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            subtitle,
            style: TextStyle(fontSize: 11, color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted),
          ),
        ],
      ),
    );
  }
}


// ─── Helper Widgets ───────────────────────────────────────────────────────────

class _ApiKeyRequiredBanner extends StatelessWidget {
  const _ApiKeyRequiredBanner({required this.isLight});
  final bool isLight;

  @override
  Widget build(BuildContext context) {
    final chips = [
      _ApiKeyChipData(
        label: 'Gemini API Key',
        purpose: 'Admin Question Auto-Solver, AI ad hook generation, listing content AI',
        getKeyUrl: 'aistudio.google.com → Get API Key (Free)',
      ),
      _ApiKeyChipData(
        label: 'Telegram Bot Token + Chat ID',
        purpose: '1-Tap Mobile Closing Bot — receive instant buyer lead push alerts on your phone',
        getKeyUrl: 't.me/BotFather → /newbot',
      ),
      _ApiKeyChipData(
        label: 'Ringba / Retreaver / Twilio (Optional)',
        purpose: 'Trackable rotating phone numbers for Pay-Per-Call affiliate campaigns',
        getKeyUrl: 'ringba.com or twilio.com',
      ),
    ];

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: OmniSellerBrand.orange.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: 0.35)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.key_rounded, size: 16, color: OmniSellerBrand.orange),
              SizedBox(width: 8),
              Text(
                'API KEYS REQUIRED TO UNLOCK FULL FEATURES',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w900,
                  color: OmniSellerBrand.orange,
                  letterSpacing: 0.4,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: chips.map((c) => _ApiKeyChipWidget(data: c, isLight: isLight)).toList(),
          ),
          const SizedBox(height: 10),
          Text(
            'Configure all keys in Settings → AI Engine & Mobile Alerts. Features show placeholder data until keys are added.',
            style: TextStyle(
              fontSize: 11,
              color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
            ),
          ),
        ],
      ),
    );
  }
}

class _ApiKeyChipData {
  const _ApiKeyChipData({
    required this.label,
    required this.purpose,
    required this.getKeyUrl,
  });
  final String label;
  final String purpose;
  final String getKeyUrl;
}

class _ApiKeyChipWidget extends StatelessWidget {
  const _ApiKeyChipWidget({required this.data, required this.isLight});
  final _ApiKeyChipData data;
  final bool isLight;

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(maxWidth: 340),
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: isLight ? Colors.white : AppColors.surface,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: 0.25)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.vpn_key_rounded, size: 13, color: OmniSellerBrand.orange),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  data.label,
                  style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: OmniSellerBrand.orange),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            data.purpose,
            style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
          ),
          const SizedBox(height: 4),
          Row(
            children: [
              const Icon(Icons.open_in_new_rounded, size: 11, color: AppColors.cyan),
              const SizedBox(width: 4),
              Expanded(
                child: SelectableText(
                  data.getKeyUrl,
                  style: const TextStyle(
                    fontSize: 10,
                    color: AppColors.cyan,
                    decoration: TextDecoration.underline,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _TabGuidePanel extends StatelessWidget {
  const _TabGuidePanel({required this.isLight});
  final bool isLight;

  static const _tabs = [
    _TabGuideEntry(
      icon: Icons.campaign_rounded,
      label: 'Affiliate Niches & Ad Studio',
      description:
          'Build high-payout phone call ad campaigns for Auto Insurance (\$40–\$80/call), '
          'Roofing (\$75–\$150/call), Solar (\$80–\$160/call), ACA Healthcare, and more. '
          'Generate AI ad hooks and deploy trackable phone numbers that earn you per qualifying call.',
      requiresKey: 'Gemini API Key (for AI hook generation)',
    ),
    _TabGuideEntry(
      icon: Icons.groups_rounded,
      label: 'Auto Group Posting & 4h Bump',
      description:
          'Paste Facebook group entry questions and let the Gemini AI Auto-Solver generate '
          '100% compliant, human-sounding answers to guarantee group approval. '
          'Tracks your active group posts and automatically re-bumps them every 4 hours.',
      requiresKey: 'Gemini API Key (for Admin Question Auto-Solver)',
    ),
    _TabGuideEntry(
      icon: Icons.radar_rounded,
      label: 'AI Client Hunting Radar',
      description:
          'Scans Facebook Groups for buyer-intent posts containing keywords like '
          '"ISO", "looking for", "need", or "anyone sell". Surfaces them as hot leads '
          'you can message first. Includes Admin Whitelist Defense to suppress false positives.',
      requiresKey: 'Gemini API Key (for intent scoring)',
    ),
    _TabGuideEntry(
      icon: Icons.security_rounded,
      label: 'Ghosting Radar & Telegram Closing',
      description:
          'Detects which of your marketplace listings are ghosted (not indexed by Facebook search). '
          'Also connects your Telegram Bot so when a buyer messages you, '
          'you get an instant push notification on your phone and can reply with '
          '1-tap closing messages from anywhere — no PC required.',
      requiresKey: 'Telegram Bot Token + Chat ID (from @BotFather)',
    ),
  ];

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: isLight ? Colors.white : AppColors.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'WHAT EACH TAB DOES',
            style: TextStyle(fontSize: 11, fontWeight: FontWeight.w900, letterSpacing: 0.5),
          ),
          const SizedBox(height: 10),
          ..._tabs.expand((entry) => [
            _TabGuideRow(entry: entry, isLight: isLight),
            if (entry != _tabs.last) const Divider(height: 16),
          ]),
        ],
      ),
    );
  }
}

class _TabGuideEntry {
  const _TabGuideEntry({
    required this.icon,
    required this.label,
    required this.description,
    required this.requiresKey,
  });
  final IconData icon;
  final String label;
  final String description;
  final String requiresKey;
}

class _TabGuideRow extends StatelessWidget {
  const _TabGuideRow({required this.entry, required this.isLight});
  final _TabGuideEntry entry;
  final bool isLight;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.all(6),
          decoration: BoxDecoration(
            color: OmniSellerBrand.orange.withValues(alpha: 0.12),
            borderRadius: BorderRadius.circular(6),
          ),
          child: Icon(entry.icon, size: 16, color: OmniSellerBrand.orange),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(entry.label, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800)),
              const SizedBox(height: 3),
              Text(
                entry.description,
                style: TextStyle(
                  fontSize: 11,
                  color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
                  height: 1.45,
                ),
              ),
              const SizedBox(height: 4),
              Row(
                children: [
                  const Icon(Icons.key_rounded, size: 11, color: AppColors.cyan),
                  const SizedBox(width: 4),
                  Expanded(
                    child: Text(
                      'Requires: ${entry.requiresKey}',
                      style: const TextStyle(fontSize: 10, color: AppColors.cyan, fontWeight: FontWeight.w700),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }
}
