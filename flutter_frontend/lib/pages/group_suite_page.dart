import '../services/url_launcher_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/glass_card.dart';

class GroupSuitePage extends StatefulWidget {
  const GroupSuitePage({super.key, this.backend});

  final BackendClient? backend;

  @override
  State<GroupSuitePage> createState() => _GroupSuitePageState();
}

class _GroupSuitePageState extends State<GroupSuitePage> with SingleTickerProviderStateMixin, AutomaticKeepAliveClientMixin {
  @override
  bool get wantKeepAlive => true;

  late TabController _tabController;

  bool _loading = true;
  String _loadError = '';

  // Data lists
  List<dynamic> _joinedGroups = [];
  List<dynamic> _groupPosts = [];
  List<dynamic> _huntedLeads = [];

  // Auto Joiner Form State
  final TextEditingController _searchKeywordController = TextEditingController(text: 'Buy Sell Trade');
  final TextEditingController _searchCityController = TextEditingController(text: 'Dallas, TX');
  int _minMembers = 2000;
  bool _autoAnswerQuestions = true;
  bool _isSearchingGroups = false;

  // Group Posting State
  String? _selectedGroupUrl;
  final TextEditingController _postTextController = TextEditingController();
  final TextEditingController _postPriceController = TextEditingController(text: '\$150');
  bool _enableAutoBump = true;
  bool _isPosting = false;

  // Radar Scan State
  final TextEditingController _radarKeywordController = TextEditingController(text: 'Honda Civic');
  bool _isScanningRadar = false;

  // Questionnaire Solver Test
  final TextEditingController _questionInputController = TextEditingController();
  List<String> _solvedAnswers = [];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
    _loadAllData();
  }

  @override
  void dispose() {
    _tabController.dispose();
    _searchKeywordController.dispose();
    _searchCityController.dispose();
    _postTextController.dispose();
    _postPriceController.dispose();
    _radarKeywordController.dispose();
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
        widget.backend!.get('/v1/groups/list'),
        widget.backend!.get('/v1/groups/posts'),
        widget.backend!.get('/v1/hunting/leads'),
      ]);
      final grpRes = results[0];
      if (grpRes['ok'] == true) {
        _joinedGroups = grpRes['groups'] as List<dynamic>? ?? [];
      }

      final postsRes = results[1];
      if (postsRes['ok'] == true) {
        _groupPosts = postsRes['posts'] as List<dynamic>? ?? [];
      }

      final leadsRes = results[2];
      if (leadsRes['ok'] == true) {
        _huntedLeads = leadsRes['leads'] as List<dynamic>? ?? [];
      }
    } catch (e) {
      debugPrint('Error loading group suite data: $e');
      _loadError = 'Failed to load Group Suite data: $e';
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _populateMockData() {
    _joinedGroups = [
      {
        'id': 'grp_1',
        'group_name': 'Dallas Buy Sell & Trade Community',
        'group_url': 'https://facebook.com/groups/dallasbuysell',
        'member_count': 48500,
        'is_public': true,
        'status': 'joined',
      },
      {
        'id': 'grp_2',
        'group_name': 'Texas Marketplace & Local Classifieds',
        'group_url': 'https://facebook.com/groups/texasmarket',
        'member_count': 32100,
        'is_public': true,
        'status': 'joined',
      },
      {
        'id': 'grp_3',
        'group_name': 'DFW Contractors, Services & Home Deals',
        'group_url': 'https://facebook.com/groups/dfwservices',
        'member_count': 19400,
        'is_public': false,
        'status': 'pending_approval',
      },
    ];

    _groupPosts = [
      {
        'id': 'gp_1',
        'group_name': 'Dallas Buy Sell & Trade Community',
        'group_url': 'https://facebook.com/groups/dallasbuysell',
        'post_text': '2022 Honda Civic Touring - Excellent Condition! Clean title, fresh inspection.',
        'composer_type': 'buy_sell',
        'bump_count': 4,
        'status': 'active',
      },
      {
        'id': 'gp_2',
        'group_name': 'Texas Marketplace & Local Classifieds',
        'group_url': 'https://facebook.com/groups/texasmarket',
        'post_text': 'Commercial Home Services: Fast Roofing Inspection & Free Damage Quotes.',
        'composer_type': 'discussion',
        'bump_count': 2,
        'status': 'active',
      },
    ];

    _huntedLeads = [
      {
        'id': 'lead_1',
        'author_name': 'Marcus Vance',
        'author_profile_url': 'https://facebook.com',
        'source_context': 'Dallas Buy Sell & Trade Community',
        'detected_intent_snippet': 'ISO: Looking for a reliable Honda Civic or Accord under \$20k cash ready!',
        'niche_keyword': 'Honda Civic',
        'outreach_status': 'new',
        'generated_pitch': 'Hey Marcus, saw your post looking for a Honda Civic in Dallas Buy/Sell. We currently have a clean, verified 2019 Civic available with fresh inspection. Let me know if you would like photos and details!',
      },
      {
        'id': 'lead_2',
        'author_name': 'Sarah Jenkins',
        'author_profile_url': 'https://facebook.com',
        'source_context': 'DFW Contractors & Home Deals',
        'detected_intent_snippet': 'Need a licensed roofer to check storm damage after yesterday hail storm. Anyone available?',
        'niche_keyword': 'Roof Repair',
        'outreach_status': 'contacted',
        'generated_pitch': 'Hi Sarah! Noticed your inquiry about roof storm damage. Our team is doing free drone inspections in DFW this week with zero out-of-pocket obligation. Want me to send over availability?',
      },
    ];
  }

  Future<void> _searchAndJoinGroups() async {
    setState(() => _isSearchingGroups = true);
    final kw = _searchKeywordController.text.trim();
    final city = _searchCityController.text.trim();

    try {
      String statusMsg = 'Auto-Joined "$city $kw Network" (Admin questions solved via Gemini)';
      if (widget.backend != null) {
        final res = await widget.backend!.postTask('/v1/groups/join', {
          'keyword': kw,
          'city': city,
          'group_name': '$city $kw Network',
          'max_groups': 5,
        });
        if (res['ok'] == false) {
          throw StateError(
            res['message']?.toString() ?? res['error']?.toString() ?? 'Group join failed',
          );
        }
        statusMsg = res['message']?.toString() ??
            'Joined ${res['count'] ?? 0} Facebook group(s) matching "$kw"';
        await _loadAllData();
      } else {
        setState(() {
          _joinedGroups.insert(0, {
            'id': 'grp_${DateTime.now().millisecondsSinceEpoch}',
            'group_name': '$city $kw Network',
            'group_url': 'https://www.facebook.com/groups/${kw.toLowerCase().replaceAll(' ', '')}',
            'member_count': 24500,
            'is_public': true,
            'status': 'joined',
          });
        });
      }

      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(statusMsg),
          backgroundColor: AppColors.mint,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Join failed: $e'), backgroundColor: AppColors.danger),
      );
    } finally {
      if (mounted) setState(() => _isSearchingGroups = false);
    }
  }

  Future<void> _publishGroupPost() async {
    final text = _postTextController.text.trim();
    if (text.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter post text')),
      );
      return;
    }

    setState(() => _isPosting = true);
    try {
      final grpName = _selectedGroupUrl != null
          ? (_joinedGroups.firstWhere(
              (g) => g['group_url'] == _selectedGroupUrl,
              orElse: () => {'group_name': 'Community Group'},
            )['group_name'] as String)
          : 'Local Marketplace Group';

      String postSuccessMsg = 'Group post published to Facebook.';
      if (widget.backend != null) {
        final res = await widget.backend!.postTask('/v1/groups/posts/publish', {
          'account_id': 'default',
          'group_url': _selectedGroupUrl ?? 'https://facebook.com/groups/local',
          'group_name': grpName,
          'post_text': text,
          'composer_type': 'buy_sell',
        });
        if (res['ok'] == false) {
          throw StateError(
            res['message']?.toString() ?? res['error']?.toString() ?? 'Group publish failed',
          );
        }
        postSuccessMsg = res['message']?.toString() ?? postSuccessMsg;
        await _loadAllData();
      } else {
        setState(() {
          _groupPosts.insert(0, {
            'id': 'gp_${DateTime.now().millisecondsSinceEpoch}',
            'group_name': grpName,
            'group_url': _selectedGroupUrl ?? 'https://facebook.com/groups/local',
            'post_text': text,
            'composer_type': 'buy_sell',
            'bump_count': 0,
            'status': 'active',
          });
        });
      }

      _postTextController.clear();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(widget.backend != null ? postSuccessMsg : 'Group post recorded locally.'),
          backgroundColor: AppColors.mint,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Post failed: $e'), backgroundColor: AppColors.danger),
      );
    } finally {
      if (mounted) setState(() => _isPosting = false);
    }
  }

  Future<void> _bumpPost(String postId) async {
    try {
      if (widget.backend != null) {
        final res = await widget.backend!.postTask('/v1/groups/posts/bump', {'post_id': postId});
        if (res['ok'] == false) {
          throw StateError(
            res['message']?.toString() ?? res['error']?.toString() ?? 'Bump failed',
          );
        }
        await _loadAllData();
      } else {
        setState(() {
          for (final p in _groupPosts) {
            if (p['id'] == postId) {
              p['bump_count'] = (p['bump_count'] as int? ?? 0) + 1;
            }
          }
        });
      }

      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Post Bumped! Comment dispatched with anti-ban natural delay.'),
          backgroundColor: AppColors.mint,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Bump failed: $e')));
    }
  }

  Future<void> _scanForLeads() async {
    setState(() => _isScanningRadar = true);
    final kw = _radarKeywordController.text.trim();

    try {
      String scanMsg = 'Radar Scan Complete: High-intent inquiry captured for "$kw"!';
      if (widget.backend != null) {
        final res = await widget.backend!.postTask('/v1/hunting/scan', {
          'keyword': kw,
          'group_url': _selectedGroupUrl ?? '',
          'group_name': 'Dallas Buy Sell & Trade',
        });
        if (res['ok'] == false) {
          throw StateError(
            res['message']?.toString() ?? res['error']?.toString() ?? 'Radar scan failed',
          );
        }
        scanMsg = res['message']?.toString() ?? scanMsg;
        await _loadAllData();
      } else {
        setState(() {
          _huntedLeads.insert(0, {
            'id': 'lead_${DateTime.now().millisecondsSinceEpoch}',
            'author_name': 'Alex Rivera',
            'author_profile_url': 'https://facebook.com',
            'source_context': 'Texas Marketplace & Local Classifieds',
            'detected_intent_snippet': 'ISO: Anyone selling a clean $kw? Cash in hand, can pick up today.',
            'niche_keyword': kw,
            'outreach_status': 'new',
            'generated_pitch': 'Hey Alex, saw your post looking for $kw in Texas Marketplace. We have verified options available with fast local turnaround. Let me know if you would like details!',
          });
        });
      }

      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(scanMsg),
          backgroundColor: AppColors.mint,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Radar error: $e'), backgroundColor: AppColors.danger),
      );
    } finally {
      if (mounted) setState(() => _isScanningRadar = false);
    }
  }

  Future<void> _updateLeadStatus(String leadId, String newStatus) async {
    try {
      if (widget.backend != null) {
        await widget.backend!.post('/v1/hunting/leads/status', {
          'lead_id': leadId,
          'status': newStatus,
        });
        await _loadAllData();
      } else {
        setState(() {
          for (final l in _huntedLeads) {
            if (l['id'] == leadId) {
              l['outreach_status'] = newStatus;
            }
          }
        });
      }
    } catch (e) {
      debugPrint('Status update error: $e');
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
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Solver error: $e')));
      }
    } else {
      setState(() {
        _solvedAnswers = questions.map((q) => 'Yes, I agree to follow all group rules and treat all members with respect.').toList();
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final isLight = Theme.of(context).brightness == Brightness.light;

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: OmniSellerBrand.orange))
          : SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Header
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Wrap(
                            spacing: 8,
                            runSpacing: 4,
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
                                    'GROWTH & INBOUND ENGINE',
                                    style: TextStyle(
                                      fontSize: 10,
                                      fontWeight: FontWeight.w700,
                                      color: OmniSellerBrand.orange,
                                      letterSpacing: 0.6,
                                    ),
                                  ),
                                ),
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
                                  'AUTO JOIN • 4H POST BUMP • ISO BUYER RADAR',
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
                          const SizedBox(height: 8),
                          Text(
                            'Facebook Group Suite & Client Radar',
                            style: TextStyle(
                              fontSize: 22,
                              fontWeight: FontWeight.w700,
                              color: isLight ? OmniSellerLightTokens.text : Colors.white,
                              letterSpacing: -0.5,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            'Automated group search & auto-joining with questionnaire solving, scheduled 4-hour group bumping, and buyer intent radar',
                            style: TextStyle(
                              fontSize: 13,
                              color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
                            ),
                          ),
                        ],
                      ),
                      ),
                      const SizedBox(width: 16),
                      ElevatedButton.icon(
                        onPressed: _loadAllData,
                        icon: const Icon(Icons.refresh_rounded, size: 16),
                        label: const Text('Refresh Data'),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
                          foregroundColor: isLight ? OmniSellerLightTokens.text : Colors.white,
                          elevation: 0,
                          side: BorderSide(
                            color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
                          ),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 20),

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
                    const SizedBox(height: 16),
                  ],

                  // 4 KPI Summary Cards
                  LayoutBuilder(
                    builder: (context, constraints) {
                      final cardWidth = (constraints.maxWidth - 36) / 4;
                      return Wrap(
                        spacing: 12,
                        runSpacing: 12,
                        children: [
                          _buildKpiCard('JOINED GROUPS', '${_joinedGroups.length}', 'Active Network', OmniIconColors.purple, cardWidth, isLight),
                          _buildKpiCard('ACTIVE POSTS', '${_groupPosts.length}', 'Scheduled & Bumped', OmniIconColors.teal, cardWidth, isLight),
                          _buildKpiCard('4H BUMPS DISPATCHED', '${_groupPosts.fold<int>(0, (sum, p) => sum + ((p['bump_count'] as int?) ?? 0))}', 'Zero-Ban Rotation', OmniSellerBrand.orange, cardWidth, isLight),
                          _buildKpiCard('HUNTED BUYER LEADS', '${_huntedLeads.length}', 'Admin Protected', OmniIconColors.mintGreen, cardWidth, isLight),
                        ],
                      );
                    },
                  ),
                  const SizedBox(height: 20),

                  // Tab Navigation
                  Container(
                    decoration: BoxDecoration(
                      color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(
                        color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
                      ),
                    ),
                    child: TabBar(
                      controller: _tabController,
                      indicatorSize: TabBarIndicatorSize.tab,
                      indicator: BoxDecoration(
                        color: OmniSellerBrand.orange,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      labelColor: Colors.white,
                      unselectedLabelColor: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
                      labelStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                      tabs: const [
                        Tab(icon: Icon(Icons.group_add_rounded, size: 16), text: 'Auto Group Joiner & AI Solver'),
                        Tab(icon: Icon(Icons.dynamic_feed_rounded, size: 16), text: 'Group Multi-Poster & 4h Bump'),
                        Tab(icon: Icon(Icons.radar_rounded, size: 16), text: 'AI Client Hunting Radar'),
                      ],
                    ),
                  ),
                  const SizedBox(height: 20),

                  // Tab Views
                  SizedBox(
                    height: 720,
                    child: TabBarView(
                      controller: _tabController,
                      children: [
                        _buildAutoJoinerTab(isLight),
                        _buildGroupPostingTab(isLight),
                        _buildClientHuntingTab(isLight),
                      ],
                    ),
                  ),
                ],
              ),
            ),
    );
  }

  Widget _buildKpiCard(String label, String value, String subtext, Color accent, double width, bool isLight) {
    return Container(
      width: width,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w600,
              color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
              letterSpacing: 0.5,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            value,
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.w800,
              color: accent,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            subtext,
            style: TextStyle(
              fontSize: 11,
              color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildAutoJoinerTab(bool isLight) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Left Column: Search & Join Controls
        SizedBox(
          width: 380,
          child: GlassCard(
            child: SingleChildScrollView(
              child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.search_rounded, size: 18, color: OmniSellerBrand.orange),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Search & Auto-Join Groups',
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w700,
                          color: isLight ? OmniSellerLightTokens.text : Colors.white,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                TextField(
                  controller: _searchKeywordController,
                  decoration: const InputDecoration(
                    labelText: 'Target Keyword / Niche',
                    hintText: 'e.g. Buy Sell Trade, Contractors, Cars',
                    prefixIcon: Icon(Icons.tag_rounded, size: 16),
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _searchCityController,
                  decoration: const InputDecoration(
                    labelText: 'Target City / Location',
                    hintText: 'e.g. Dallas, TX or Los Angeles, CA',
                    prefixIcon: Icon(Icons.location_on_outlined, size: 16),
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        'Min Members: $_minMembers',
                        style: TextStyle(
                          fontSize: 12,
                          color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
                        ),
                      ),
                    ),
                    Slider(
                      value: _minMembers.toDouble(),
                      min: 500,
                      max: 20000,
                      divisions: 39,
                                            onChanged: (val) => setState(() => _minMembers = val.round()),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  value: _autoAnswerQuestions,
                                    title: const Text('Gemini Auto-Answer Questions', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
                  subtitle: const Text('Solves admission rules, bot checks, and location prompts automatically', style: TextStyle(fontSize: 11)),
                  onChanged: (val) => setState(() => _autoAnswerQuestions = val),
                ),
                const SizedBox(height: 14),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: _isSearchingGroups ? null : _searchAndJoinGroups,
                    icon: _isSearchingGroups
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Icon(Icons.bolt_rounded, size: 16),
                    label: Text(_isSearchingGroups ? 'Joining Network...' : 'Execute Auto-Join (Thunder Speed)'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: OmniSellerBrand.orange,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                  ),
                ),
                const Divider(height: 30),

                // Question Solver Tester
                Text(
                  'Admin Entry Questionnaire Solver',
                  style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: isLight ? OmniSellerLightTokens.text : Colors.white),
                ),
                const SizedBox(height: 6),
                TextField(
                  controller: _questionInputController,
                  maxLines: 2,
                  decoration: const InputDecoration(
                    hintText: 'Enter admission questions (1 per line)',
                    hintStyle: TextStyle(fontSize: 11),
                  ),
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton(
                    onPressed: _solveAdminQuestions,
                    child: const Text('Test Gemini AI Answers', style: TextStyle(fontSize: 11)),
                  ),
                ),
                if (_solvedAnswers.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: _solvedAnswers
                          .map((ans) => Padding(
                                padding: const EdgeInsets.symmetric(vertical: 2),
                                child: Text('• $ans', style: const TextStyle(fontSize: 11, color: AppColors.mint)),
                              ))
                          .toList(),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
      const SizedBox(width: 16),

        // Right Column: Joined Groups Table
        Expanded(
          child: GlassCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'Target Joined Groups (${_joinedGroups.length})',
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: isLight ? OmniSellerLightTokens.text : Colors.white,
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: AppColors.mint.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: const Text(
                        'READY FOR MULTI-POSTING',
                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: AppColors.mint),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Expanded(
                  child: ListView.separated(
                    itemCount: _joinedGroups.length,
                    separatorBuilder: (_, _) => const Divider(height: 1),
                    itemBuilder: (context, idx) {
                      final g = _joinedGroups[idx];
                      final isPending = g['status'] == 'pending_approval';
                      return ListTile(
                        dense: true,
                        contentPadding: const EdgeInsets.symmetric(vertical: 4, horizontal: 8),
                        leading: CircleAvatar(
                          radius: 18,
                          backgroundColor: isPending ? OmniIconColors.warningAmber.withValues(alpha: 0.2) : AppColors.mint.withValues(alpha: 0.2),
                          child: Icon(
                            isPending ? Icons.pending_rounded : Icons.check_circle_rounded,
                            size: 18,
                            color: isPending ? OmniIconColors.warningAmber : AppColors.mint,
                          ),
                        ),
                        title: Text(
                          g['group_name'] ?? 'Group',
                          style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                        ),
                        subtitle: Text(
                          '${g['member_count'] ?? 15000} members • ${g['is_public'] == true ? 'Public Group' : 'Private Group'}',
                          style: TextStyle(fontSize: 11, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary),
                        ),
                        trailing: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                              decoration: BoxDecoration(
                                color: isPending ? OmniIconColors.warningAmber.withValues(alpha: 0.15) : AppColors.mint.withValues(alpha: 0.15),
                                borderRadius: BorderRadius.circular(4),
                              ),
                              child: Text(
                                isPending ? 'PENDING' : 'JOINED',
                                style: TextStyle(
                                  fontSize: 10,
                                  fontWeight: FontWeight.w700,
                                  color: isPending ? OmniIconColors.warningAmber : AppColors.mint,
                                ),
                              ),
                            ),
                            const SizedBox(width: 8),
                            IconButton(
                              icon: const Icon(Icons.open_in_new_rounded, size: 16),
                              tooltip: 'Open Group in Browser',
                              onPressed: () => UrlLauncherService.openBrowser(g['group_url'] ?? 'https://facebook.com/groups'),
                            ),
                          ],
                        ),
                      );
                    },
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildGroupPostingTab(bool isLight) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Left Column: Create Group Post
        SizedBox(
          width: 400,
          child: GlassCard(
            child: SingleChildScrollView(
              child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.post_add_rounded, size: 18, color: OmniSellerBrand.orange),
                    const SizedBox(width: 8),
                    Text(
                      'Compose Group Post',
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: isLight ? OmniSellerLightTokens.text : Colors.white,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: _selectedGroupUrl ?? (_joinedGroups.isNotEmpty ? _joinedGroups.first['group_url'] : null),
                  decoration: const InputDecoration(
                    labelText: 'Target Facebook Group',
                    prefixIcon: Icon(Icons.groups_rounded, size: 16),
                  ),
                  items: _joinedGroups.map<DropdownMenuItem<String>>((g) {
                    return DropdownMenuItem<String>(
                      value: g['group_url'] as String,
                      child: Text(
                        g['group_name'] as String? ?? 'Group',
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 12),
                      ),
                    );
                  }).toList(),
                  onChanged: (val) => setState(() => _selectedGroupUrl = val),
                ),
                const SizedBox(height: 10),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: AppColors.primary.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: const Row(
                    children: [
                      Icon(Icons.auto_awesome, size: 14, color: AppColors.primary),
                      SizedBox(width: 6),
                      Text(
                        'Smart Composer Mode: Auto-Detect Buy/Sell vs Discussion',
                        style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: AppColors.primary),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _postTextController,
                  maxLines: 4,
                  decoration: const InputDecoration(
                    labelText: 'Post Message / Pitch Copy',
                    hintText: 'Enter your offer details, product condition, and contact info...',
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _postPriceController,
                        decoration: const InputDecoration(
                          labelText: 'Price Tag',
                          hintText: 'e.g. \$150 or Free Quote',
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  value: _enableAutoBump,
                                    title: const Text('Enable 4-Hour Auto-Bumper', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
                  subtitle: const Text('Automatically posts randomized bump comments every 4 hours to keep listing at top', style: TextStyle(fontSize: 11)),
                  onChanged: (val) => setState(() => _enableAutoBump = val),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: _isPosting ? null : _publishGroupPost,
                    icon: _isPosting
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Icon(Icons.send_rounded, size: 16),
                    label: Text(_isPosting ? 'Saving…' : 'Save group post'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: OmniSellerBrand.orange,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
      const SizedBox(width: 16),

        // Right Column: Active Group Posts & Bumping Tracker
        Expanded(
          child: GlassCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'Active Group Posts & 4h Bump Engine (${_groupPosts.length})',
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: isLight ? OmniSellerLightTokens.text : Colors.white,
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: OmniSellerBrand.orange.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: const Text(
                        '4-HOUR ROTATION ACTIVE',
                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: OmniSellerBrand.orange),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Expanded(
                  child: ListView.separated(
                    itemCount: _groupPosts.length,
                    separatorBuilder: (_, _) => const Divider(height: 1),
                    itemBuilder: (context, idx) {
                      final p = _groupPosts[idx];
                      return ListTile(
                        dense: true,
                        contentPadding: const EdgeInsets.symmetric(vertical: 6, horizontal: 8),
                        title: Text(
                          p['post_text'] ?? '',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                        ),
                        subtitle: Padding(
                          padding: const EdgeInsets.only(top: 4),
                          child: Text(
                            '${p['group_name']} • Composer: ${p['composer_type']} • Bumps: ${p['bump_count']}x',
                            style: TextStyle(fontSize: 11, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary),
                          ),
                        ),
                        trailing: ElevatedButton.icon(
                          onPressed: () => _bumpPost(p['id']),
                          icon: const Icon(Icons.arrow_upward_rounded, size: 14),
                          label: const Text('Bump Now', style: TextStyle(fontSize: 11)),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                            foregroundColor: OmniSellerBrand.orange,
                            elevation: 0,
                            side: BorderSide(color: OmniSellerBrand.orange.withValues(alpha: 0.4)),
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildClientHuntingTab(bool isLight) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Top Search & Defense Banner
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(
              color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
            ),
          ),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _radarKeywordController,
                  decoration: const InputDecoration(
                    labelText: 'Radar Niche / Buyer Intent Keywords',
                    hintText: 'e.g. Honda Civic, Roof Repair, iPhone 15, Appliances',
                    prefixIcon: Icon(Icons.radar_rounded, size: 16),
                  ),
                ),
              ),
              const SizedBox(width: 14),
              ElevatedButton.icon(
                onPressed: _isScanningRadar ? null : _scanForLeads,
                icon: _isScanningRadar
                    ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                    : const Icon(Icons.travel_explore_rounded, size: 16),
                label: Text(_isScanningRadar ? 'Scanning Feeds...' : 'Scan Groups for Buyers'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppColors.mint,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
              ),
              const SizedBox(width: 14),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                decoration: BoxDecoration(
                  color: AppColors.mint.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(6),
                  border: Border.all(color: AppColors.mint.withValues(alpha: 0.3)),
                ),
                child: const Row(
                  children: [
                    Icon(Icons.shield_rounded, size: 16, color: AppColors.mint),
                    SizedBox(width: 6),
                    Text(
                      'Admin Whitelist Defense Active\n(Zero outreach to moderators)',
                      style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: AppColors.mint),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),

        // Hunted Leads List
        Expanded(
          child: GlassCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'Inbound High-Intent Buyer Leads (${_huntedLeads.length})',
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: isLight ? OmniSellerLightTokens.text : Colors.white,
                      ),
                    ),
                    Text(
                      'Matched against: "ISO", "Looking for", "Need a", "Anyone selling"',
                      style: TextStyle(
                        fontSize: 11,
                        color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Expanded(
                  child: ListView.separated(
                    itemCount: _huntedLeads.length,
                    separatorBuilder: (_, _) => const Divider(height: 1),
                    itemBuilder: (context, idx) {
                      final lead = _huntedLeads[idx];
                      final isContacted = lead['outreach_status'] == 'contacted';

                      return Container(
                        padding: const EdgeInsets.all(12),
                        margin: const EdgeInsets.symmetric(vertical: 4),
                        decoration: BoxDecoration(
                          color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(
                            color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.controlBorder,
                          ),
                        ),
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
                                      backgroundColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                      child: Text(
                                        lead['author_name'] != null && (lead['author_name'] as String).isNotEmpty
                                            ? (lead['author_name'] as String)[0]
                                            : 'B',
                                        style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: OmniSellerBrand.orange),
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    Text(
                                      lead['author_name'] ?? 'Prospective Buyer',
                                      style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
                                    ),
                                    const SizedBox(width: 8),
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                      decoration: BoxDecoration(
                                        color: AppColors.primary.withValues(alpha: 0.15),
                                        borderRadius: BorderRadius.circular(4),
                                      ),
                                      child: Text(
                                        lead['niche_keyword'] ?? 'Niche',
                                        style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: AppColors.primary),
                                      ),
                                    ),
                                  ],
                                ),
                                Row(
                                  children: [
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                      decoration: BoxDecoration(
                                        color: isContacted ? AppColors.mint.withValues(alpha: 0.15) : OmniSellerBrand.orange.withValues(alpha: 0.15),
                                        borderRadius: BorderRadius.circular(4),
                                      ),
                                      child: Text(
                                        isContacted ? 'CONTACTED' : 'NEW INTENT',
                                        style: TextStyle(
                                          fontSize: 10,
                                          fontWeight: FontWeight.w700,
                                          color: isContacted ? AppColors.mint : OmniSellerBrand.orange,
                                        ),
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    IconButton(
                                      icon: const Icon(Icons.open_in_new_rounded, size: 14),
                                      tooltip: 'Open Buyer Profile',
                                      onPressed: () => UrlLauncherService.openBrowser(lead['author_profile_url'] ?? 'https://facebook.com'),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                            const SizedBox(height: 6),
                            Text(
                              'Inquiry: "${lead['detected_intent_snippet'] ?? ''}"',
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w500,
                                color: isLight ? OmniSellerLightTokens.text : Colors.white,
                              ),
                            ),
                            const SizedBox(height: 6),
                            Container(
                              padding: const EdgeInsets.all(8),
                              decoration: BoxDecoration(
                                color: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Row(
                                children: [
                                  Expanded(
                                    child: Text(
                                      'AI Pitch: ${lead['generated_pitch'] ?? ''}',
                                      style: TextStyle(fontSize: 11, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary),
                                    ),
                                  ),
                                  const SizedBox(width: 8),
                                  ElevatedButton.icon(
                                    onPressed: () {
                                      Clipboard.setData(ClipboardData(text: lead['generated_pitch'] ?? ''));
                                      _updateLeadStatus(lead['id'], 'contacted');
                                      ScaffoldMessenger.of(context).showSnackBar(
                                        const SnackBar(content: Text('AI Pitch copied to clipboard! Lead marked contacted.')),
                                      );
                                    },
                                    icon: const Icon(Icons.copy_rounded, size: 12),
                                    label: const Text('Copy Pitch', style: TextStyle(fontSize: 11)),
                                    style: ElevatedButton.styleFrom(
                                      backgroundColor: OmniSellerBrand.orange,
                                      foregroundColor: Colors.white,
                                      elevation: 0,
                                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      );
                    },
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
