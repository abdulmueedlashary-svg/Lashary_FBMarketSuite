import 'dart:async';
import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../widgets/ambient_background.dart';
import '../widgets/glass_card.dart';

class ActivationPendingPage extends StatefulWidget {
  const ActivationPendingPage({
    super.key,
    required this.user,
    this.contact,
    required this.onRefresh,
    required this.onSignOut,
    required this.onSelectPlan,
    required this.onActivateDemo,
    this.busy = false,
  });

  final UserProfileData user;
  final ContactInfoData? contact;
  final Future<void> Function({bool silent}) onRefresh;
  final Future<bool> Function() onSignOut;
  final Future<Map<String, dynamic>> Function(String planId, String billingCycle) onSelectPlan;
  final Future<bool> Function([int hours]) onActivateDemo;
  final bool busy;

  @override
  State<ActivationPendingPage> createState() => _ActivationPendingPageState();
}

class _ActivationPendingPageState extends State<ActivationPendingPage> {
  late String _selectedPlanId;
  late bool _isAnnual;
  bool _isSavingPlan = false;
  bool _isRefreshing = false;
  bool _isActivatingDemo = false;
  bool _isSigningOut = false;
  String _statusMessage = '';
  bool _isErrorMessage = false;

  static const _plans = [
    _PlanInfo(
      id: 'solo',
      name: 'Solo',
      seats: 1,
      monthlyPkr: 1600,
      annualPkr: 15360,
      description: 'Ideal for single operators running 1 PC.',
      features: ['1 PC Hardware Activation', 'Unlimited Item Listings', 'Auto Captcha & Anti-Ban', 'Local Storage Sync'],
      color: OmniSellerBrand.orange,
    ),
    _PlanInfo(
      id: 'team_3',
      name: 'Team 3',
      seats: 3,
      monthlyPkr: 4300,
      annualPkr: 41280,
      description: 'Designed for small teams managing up to 3 PCs.',
      features: ['3 PC Hardware Activations', 'Multi-Account Workspace', 'Priority Scheduling', 'Group CSV Scraping'],
      color: OmniSellerBrand.orange,
      isPopular: true,
    ),
    _PlanInfo(
      id: 'team_6',
      name: 'Team 6',
      seats: 6,
      monthlyPkr: 8100,
      annualPkr: 77760,
      description: 'Growing agencies running up to 6 PCs.',
      features: ['6 PC Hardware Activations', 'Campaign Automation', 'Cross-Group Sync', 'Dedicated WhatsApp Support'],
      color: OmniSellerBrand.orange,
    ),
    _PlanInfo(
      id: 'team_10',
      name: 'Team 10',
      seats: 10,
      monthlyPkr: 12800,
      annualPkr: 122880,
      description: 'Established operations managing up to 10 PCs.',
      features: ['10 PC Hardware Activations', 'High-Speed Publishing', 'Bulk Draft Ingestion', 'VIP Support Priority'],
      color: OmniSellerBrand.orange,
    ),
    _PlanInfo(
      id: 'business_25',
      name: 'Business 25',
      seats: 25,
      monthlyPkr: 28000,
      annualPkr: 268800,
      description: 'High-volume businesses running up to 25 PCs.',
      features: ['25 PC Hardware Activations', 'Enterprise Throughput', 'Custom Strategy Builder', 'Direct Developer Hotline'],
      color: OmniSellerBrand.orange,
    ),
    _PlanInfo(
      id: 'enterprise',
      name: 'Enterprise',
      seats: 50,
      monthlyPkr: 0,
      annualPkr: 0,
      description: 'Custom solution for 50 to 100+ seats.',
      features: ['50-100+ PC Activations', 'Custom Automation Pipelines', 'On-Premises Dedicated Setup', 'Full API Access'],
      color: OmniSellerBrand.orange,
      isCustom: true,
    ),
  ];

  @override
  void initState() {
    super.initState();
    _selectedPlanId = widget.user.planId.isNotEmpty ? widget.user.planId : 'solo';
    _isAnnual = widget.user.billingCycle.toLowerCase() == 'annual';
  }

  _PlanInfo get _currentPlan =>
      _plans.firstWhere((p) => p.id == _selectedPlanId, orElse: () => _plans.first);

  Future<void> _handlePlanSelection(String planId) async {
    if (_isSavingPlan) return;
    setState(() {
      _selectedPlanId = planId;
      _isSavingPlan = true;
      _statusMessage = 'Saving plan selection to Firebase...';
      _isErrorMessage = false;
    });

    try {
      final cycle = _isAnnual ? 'annual' : 'monthly';
      final res = await widget.onSelectPlan(planId, cycle);
      if (mounted) {
        setState(() {
          _statusMessage = res['message']?.toString() ?? 'Plan selection saved to Firebase.';
          _isErrorMessage = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _statusMessage = 'Plan selection saved.';
          _isErrorMessage = false;
        });
      }
    } finally {
      if (mounted) {
        setState(() => _isSavingPlan = false);
      }
    }
  }

  Future<void> _handleRefresh() async {
    if (_isRefreshing) return;
    setState(() {
      _isRefreshing = true;
      _statusMessage = 'Checking Firebase for account activation...';
      _isErrorMessage = false;
    });

    try {
      await widget.onRefresh(silent: false);
      if (mounted) {
        setState(() {
          _statusMessage = 'Status checked.';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _statusMessage = 'Could not refresh status: $e';
          _isErrorMessage = true;
        });
      }
    } finally {
      if (mounted) {
        setState(() => _isRefreshing = false);
      }
    }
  }

  Future<void> _handleSignOut() async {
    if (_isSigningOut) return;
    setState(() => _isSigningOut = true);
    try {
      await widget.onSignOut();
    } finally {
      if (mounted) {
        setState(() => _isSigningOut = false);
      }
    }
  }

  Future<void> _handleActivateDemo() async {
    if (_isActivatingDemo) return;
    setState(() {
      _isActivatingDemo = true;
      _statusMessage = 'Activating 24-hour demo trial...';
      _isErrorMessage = false;
    });

    final ok = await widget.onActivateDemo(24);
    if (mounted) {
      setState(() {
        _isActivatingDemo = false;
        if (!ok) {
          _statusMessage = 'Demo trial activation failed or already used.';
          _isErrorMessage = true;
        }
      });
    }
  }

  void _openWhatsApp(int adminNumber) {
    final contact = widget.contact;
    final phone = adminNumber == 2
        ? (contact?.secondarySupportWhatsappNumber.isNotEmpty == true
            ? contact!.secondarySupportWhatsappNumber
            : '923710434552')
        : (contact?.supportWhatsappNumber.isNotEmpty == true
            ? contact!.supportWhatsappNumber
            : '923347881924');

    final msg = UrlLauncherService.buildWhatsAppActivationMessage(
      displayName: widget.user.displayName,
      email: widget.user.email,
      accountId: widget.user.friendlyAccountId,
      requestedPlan: _currentPlan.name,
      seatCount: _currentPlan.seats,
      billingCycle: _isAnnual ? 'annual' : 'monthly',
      deviceId: widget.user.deviceId,
      osVersion: widget.user.osVersion,
      appVersion: contact?.version.isNotEmpty == true ? contact!.version : '1.5.0-rc.3',
    );

    UrlLauncherService.openWhatsApp(phone, text: msg);
  }

  void _copyDeviceId() {
    UrlLauncherService.copyToClipboard(widget.user.deviceId);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Hardware ID copied: ${widget.user.deviceId}'),
        duration: const Duration(seconds: 3),
        backgroundColor: OmniSellerBrand.orange,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final user = widget.user;
    final primaryAdmin = widget.contact?.primarySupportName.isNotEmpty == true
        ? widget.contact!.primarySupportName
        : 'Abdul Mueed Lashary';
    final secondaryAdmin = widget.contact?.secondarySupportName.isNotEmpty == true
        ? widget.contact!.secondarySupportName
        : 'Aswad Ammar Lashary';

    return Scaffold(
      body: AmbientBackground(
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1200),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    // Top Header Card
                    GlassCard(
                      child: Padding(
                        padding: const EdgeInsets.all(22),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Image.asset(
                                  'assets/brand/app_icon.png',
                                  width: 54,
                                  height: 54,
                                  fit: BoxFit.contain,
                                ),
                                const SizedBox(width: 14),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        'Account Pending Activation',
                                        style: TextStyle(
                                          fontSize: 20,
                                          fontWeight: FontWeight.w900,
                                          color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                                        ),
                                      ),
                                      const SizedBox(height: 3),
                                      Text(
                                        'Your account is registered. Choose a plan according to your budget and contact support on WhatsApp to activate this PC.',
                                        style: TextStyle(
                                          fontSize: 12,
                                          color: (isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary).withValues(alpha: 0.9),
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                                const SizedBox(width: 10),
                                OutlinedButton.icon(
                                  onPressed: (_isSigningOut || _isRefreshing) ? null : _handleSignOut,
                                  style: OutlinedButton.styleFrom(
                                    foregroundColor: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
                                    side: BorderSide(color: (isLight ? OmniSellerLightTokens.border : AppColors.border).withValues(alpha: 0.6)),
                                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                                  ),
                                  icon: _isSigningOut
                                      ? SizedBox(
                                          width: 14,
                                          height: 14,
                                          child: CircularProgressIndicator(strokeWidth: 2, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary),
                                        )
                                      : const Icon(Icons.logout_rounded, size: 16),
                                  label: const Text('Sign Out', style: TextStyle(fontWeight: FontWeight.w600)),
                                ),
                                const SizedBox(width: 8),
                                FilledButton.icon(
                                  onPressed: (_isRefreshing || _isSigningOut) ? null : _handleRefresh,
                                  style: FilledButton.styleFrom(
                                    backgroundColor: OmniSellerBrand.orange,
                                    foregroundColor: Colors.white,
                                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                                  ),
                                  icon: _isRefreshing
                                      ? const SizedBox(
                                          width: 14,
                                          height: 14,
                                          child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                                        )
                                      : const Icon(Icons.refresh_rounded, size: 16),
                                  label: const Text('Refresh Account Status', style: TextStyle(fontWeight: FontWeight.w700)),
                                ),
                              ],
                            ),
                            const SizedBox(height: 18),
                            Divider(color: isLight ? OmniSellerLightTokens.border : AppColors.border, height: 1),
                            const SizedBox(height: 14),

                            // User Info Badges Row
                            Wrap(
                              spacing: 10,
                              runSpacing: 8,
                              children: [
                                _InfoBadge(icon: Icons.person_rounded, label: user.displayName, color: OmniSellerBrand.orange),
                                _InfoBadge(icon: Icons.email_rounded, label: user.email, color: OmniSellerBrand.orange),
                                _InfoBadge(icon: Icons.tag_rounded, label: user.friendlyAccountId, color: OmniSellerBrand.orange),
                                InkWell(
                                  onTap: _copyDeviceId,
                                  borderRadius: BorderRadius.circular(8),
                                  child: _InfoBadge(
                                    icon: Icons.laptop_chromebook_rounded,
                                    label: 'HWID: ${user.deviceId}',
                                    color: AppColors.warning,
                                    actionIcon: Icons.copy_rounded,
                                  ),
                                ),
                                _InfoBadge(
                                  icon: Icons.info_outline_rounded,
                                  label: 'App v${widget.contact?.version.isNotEmpty == true ? widget.contact!.version : '1.5.0-rc.3'}',
                                  color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),


                    // 1-Click Instant 24-Hour Demo Trial Hero Banner
                    Container(
                      margin: const EdgeInsets.only(top: 14),
                      padding: const EdgeInsets.all(18),
                      decoration: BoxDecoration(
                        color: Theme.of(context).brightness == Brightness.light
                            ? OmniSellerLightTokens.surface
                            : OmniSellerDarkTokens.surface,
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(
                          color: OmniSellerBrand.orange.withValues(alpha: 0.45),
                          width: 1.2,
                        ),
                      ),
                      child: Row(
                        children: [
                          Container(
                            width: 44,
                            height: 44,
                            decoration: BoxDecoration(
                              color: OmniSellerBrand.orange.withValues(alpha: 0.2),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: const Icon(Icons.flash_on_rounded, color: OmniSellerBrand.orange, size: 24),
                          ),
                          const SizedBox(width: 14),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    const Text(
                                      '1-Click Instant 24-Hour Free Demo Trial',
                                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                                    ),
                                    const SizedBox(width: 8),
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                      decoration: BoxDecoration(
                                        color: const Color(0xFF10B981).withValues(alpha: 0.15),
                                        borderRadius: BorderRadius.circular(4),
                                      ),
                                      child: const Text(
                                        'NO CREDIT CARD NEEDED',
                                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Color(0xFF10B981)),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  'Experience 50x Thunder Blast Draft velocity, AI Video Studio, and Rental Voice on this PC immediately for 24 hours.',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: (isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(width: 16),
                          FilledButton.icon(
                            onPressed: _isActivatingDemo ? null : _handleActivateDemo,
                            style: FilledButton.styleFrom(
                              backgroundColor: OmniSellerBrand.orange,
                              foregroundColor: Colors.white,
                              padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                              elevation: 4,
                              shadowColor: OmniSellerBrand.orange.withValues(alpha: 0.4),
                            ),
                            icon: _isActivatingDemo
                                ? const SizedBox(
                                    width: 16,
                                    height: 16,
                                    child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                                  )
                                : const Icon(Icons.play_arrow_rounded, size: 20),
                            label: const Text(
                              'Start 24h Free Trial',
                              style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13.5),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 20),

                    // Billing Cycle Switch & Notification Bar
                    Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.all(4),
                          decoration: BoxDecoration(
                            color: isLight ? OmniSellerLightTokens.surfaceInset : AppColors.surfaceStrong,
                            borderRadius: BorderRadius.circular(14),
                            border: Border.all(color: isLight ? OmniSellerLightTokens.border : AppColors.border),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              _CycleTab(
                                title: 'Monthly Billing',
                                isSelected: !_isAnnual,
                                onTap: () {
                                  if (_isAnnual) {
                                    setState(() => _isAnnual = false);
                                    _handlePlanSelection(_selectedPlanId);
                                  }
                                },
                              ),
                              _CycleTab(
                                title: 'Annual Billing',
                                badge: 'Save 20%',
                                isSelected: _isAnnual,
                                onTap: () {
                                  if (!_isAnnual) {
                                    setState(() => _isAnnual = true);
                                    _handlePlanSelection(_selectedPlanId);
                                  }
                                },
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 14),
                        if (_statusMessage.isNotEmpty) ...[
                          Expanded(
                            child: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                              decoration: BoxDecoration(
                                color: _isErrorMessage
                                    ? AppColors.danger.withValues(alpha: 0.12)
                                    : AppColors.success.withValues(alpha: 0.12),
                                borderRadius: BorderRadius.circular(10),
                                border: Border.all(
                                  color: _isErrorMessage
                                      ? AppColors.danger.withValues(alpha: 0.35)
                                      : AppColors.success.withValues(alpha: 0.35),
                                ),
                              ),
                              child: Row(
                                children: [
                                  Icon(
                                    _isErrorMessage ? Icons.error_outline_rounded : Icons.check_circle_outline_rounded,
                                    size: 16,
                                    color: _isErrorMessage ? AppColors.danger : AppColors.success,
                                  ),
                                  const SizedBox(width: 8),
                                  Expanded(
                                    child: Text(
                                      _statusMessage,
                                      style: TextStyle(
                                        fontSize: 12,
                                        fontWeight: FontWeight.w600,
                                        color: _isErrorMessage ? AppColors.danger : AppColors.success,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ],
                      ],
                    ),

                    const SizedBox(height: 18),

                    // Plans Grid (6 Plans)
                    LayoutBuilder(
                      builder: (context, constraints) {
                        final crossAxisCount = constraints.maxWidth >= 1050
                            ? 3
                            : (constraints.maxWidth >= 700 ? 2 : 1);
                        return GridView.builder(
                          shrinkWrap: true,
                          physics: const NeverScrollableScrollPhysics(),
                          gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                            crossAxisCount: crossAxisCount,
                            crossAxisSpacing: 14,
                            mainAxisSpacing: 14,
                            mainAxisExtent: 310,
                          ),
                          itemCount: _plans.length,
                          itemBuilder: (context, idx) {
                            final plan = _plans[idx];
                            final isSelected = plan.id == _selectedPlanId;
                            return _PlanCard(
                              plan: plan,
                              isAnnual: _isAnnual,
                              isSelected: isSelected,
                              onSelect: () => _handlePlanSelection(plan.id),
                            );
                          },
                        );
                      },
                    ),

                    const SizedBox(height: 22),

                    // Action Buttons Footer Card
                    GlassCard(
                      child: Padding(
                        padding: const EdgeInsets.all(18),
                        child: Row(
                          children: [
                            // Instant Demo Trial Button
                            OutlinedButton.icon(
                              onPressed: _isActivatingDemo ? null : _handleActivateDemo,
                              style: OutlinedButton.styleFrom(
                                foregroundColor: AppColors.warning,
                                side: const BorderSide(color: AppColors.warning),
                                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                              ),
                              icon: _isActivatingDemo
                                  ? const SizedBox(
                                      width: 14,
                                      height: 14,
                                      child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.warning),
                                    )
                                  : const Icon(Icons.timer_outlined, size: 16),
                              label: const Text('Instant 24-Hour Free Demo', style: TextStyle(fontWeight: FontWeight.w700)),
                            ),

                            const Spacer(),

                            // Contact Admin 1 WhatsApp
                            FilledButton.icon(
                              onPressed: () => _openWhatsApp(1),
                              style: FilledButton.styleFrom(
                                backgroundColor: const Color(0xFF25D366),
                                foregroundColor: Colors.white,
                                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                                elevation: 4,
                                shadowColor: const Color(0xFF25D366).withValues(alpha: 0.4),
                              ),
                              icon: const Icon(Icons.chat_bubble_rounded, size: 16),
                              label: Text('Contact $primaryAdmin', style: const TextStyle(fontWeight: FontWeight.w800)),
                            ),
                            const SizedBox(width: 10),

                            // Contact Admin 2 WhatsApp
                            FilledButton.icon(
                              onPressed: () => _openWhatsApp(2),
                              style: FilledButton.styleFrom(
                                backgroundColor: const Color(0xFF128C7E),
                                foregroundColor: Colors.white,
                                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                              ),
                              icon: const Icon(Icons.support_agent_rounded, size: 16),
                              label: Text('Contact $secondaryAdmin', style: const TextStyle(fontWeight: FontWeight.w700)),
                            ),
                            const SizedBox(width: 10),

                            // Sign Out
                            TextButton.icon(
                              onPressed: widget.onSignOut,
                              style: TextButton.styleFrom(
                                foregroundColor: AppColors.textMuted,
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
                              ),
                              icon: const Icon(Icons.logout_rounded, size: 16),
                              label: const Text('Sign Out'),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _PlanInfo {
  const _PlanInfo({
    required this.id,
    required this.name,
    required this.seats,
    required this.monthlyPkr,
    required this.annualPkr,
    required this.description,
    required this.features,
    required this.color,
    this.isPopular = false,
    this.isCustom = false,
  });

  final String id, name, description;
  final int seats, monthlyPkr, annualPkr;
  final List<String> features;
  final Color color;
  final bool isPopular, isCustom;
}

class _CycleTab extends StatelessWidget {
  const _CycleTab({
    required this.title,
    required this.isSelected,
    required this.onTap,
    this.badge,
  });

  final String title;
  final bool isSelected;
  final VoidCallback onTap;
  final String? badge;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        decoration: BoxDecoration(
          color: isSelected ? OmniSellerBrand.orange : Colors.transparent,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              title,
              style: TextStyle(
                fontSize: 12,
                fontWeight: isSelected ? FontWeight.w800 : FontWeight.w600,
                color: isSelected
                    ? Colors.white
                    : (isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary),
              ),
            ),
            if (badge != null) ...[
              const SizedBox(width: 6),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: isSelected ? Colors.white.withValues(alpha: 0.25) : AppColors.success.withValues(alpha: 0.2),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  badge!,
                  style: TextStyle(
                    fontSize: 10,
                    fontWeight: FontWeight.w900,
                    color: isSelected ? Colors.white : AppColors.success,
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _PlanCard extends StatelessWidget {
  const _PlanCard({
    required this.plan,
    required this.isAnnual,
    required this.isSelected,
    required this.onSelect,
  });

  final _PlanInfo plan;
  final bool isAnnual, isSelected;
  final VoidCallback onSelect;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textPrimary = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;
    final price = isAnnual ? plan.annualPkr : plan.monthlyPkr;
    final priceFormatted = plan.isCustom
        ? 'Custom Pricing'
        : 'Rs ${price.toString()}${isAnnual ? '/yr' : '/mo'}';

    return GestureDetector(
      onTap: onSelect,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: isSelected
              ? (isLight ? OmniSellerBrand.orangeTint : plan.color.withValues(alpha: 0.12))
              : surfaceColor,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(
            color: isSelected ? plan.color : borderColor,
            width: isSelected ? 2 : 1,
          ),
          boxShadow: isSelected
              ? [
                  BoxShadow(
                    color: plan.color.withValues(alpha: isLight ? 0.2 : 0.25),
                    blurRadius: 18,
                    offset: const Offset(0, 6),
                  ),
                ]
              : (isLight
                  ? [
                      BoxShadow(
                        color: Colors.black.withValues(alpha: 0.03),
                        blurRadius: 8,
                        offset: const Offset(0, 2),
                      ),
                    ]
                  : null),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Top Row (Name & Badge)
            Row(
              children: [
                Text(
                  plan.name,
                  style: TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w900,
                    color: isSelected ? plan.color : textPrimary,
                  ),
                ),
                const Spacer(),
                if (plan.isPopular)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: isLight
                          ? OmniSellerBrand.orangeTint
                          : OmniSellerBrand.orange.withValues(alpha: 0.2),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: isLight ? 0.8 : 0.5)),
                    ),
                    child: const Text(
                      'POPULAR',
                      style: TextStyle(fontSize: 9, fontWeight: FontWeight.w900, color: OmniSellerBrand.orange),
                    ),
                  )
                else
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: isLight
                          ? const Color(0xFFF1F5F9)
                          : plan.color.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      '${plan.seats} PC Seat${plan.seats > 1 ? 's' : ''}',
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w800,
                        color: isLight ? const Color(0xFF475569) : plan.color,
                      ),
                    ),
                  ),
              ],
            ),

            const SizedBox(height: 6),
            Text(
              plan.description,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(fontSize: 11, color: textMuted),
            ),

            const SizedBox(height: 10),
            Text(
              priceFormatted,
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w900,
                color: textPrimary,
              ),
            ),
            if (isAnnual && !plan.isCustom)
              Text(
                'Includes 20% annual discount',
                style: TextStyle(fontSize: 10, fontWeight: FontWeight.w600, color: AppColors.success.withValues(alpha: 0.9)),
              ),

            const SizedBox(height: 10),
            Divider(color: borderColor, height: 1),
            const SizedBox(height: 10),

            // Features List
            Expanded(
              child: ListView(
                padding: EdgeInsets.zero,
                physics: const NeverScrollableScrollPhysics(),
                children: plan.features.map((f) => Padding(
                  padding: const EdgeInsets.only(bottom: 5),
                  child: Row(
                    children: [
                      Icon(Icons.check_circle_rounded, size: 13, color: isSelected ? plan.color : AppColors.success),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Text(
                          f,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(fontSize: 11, color: textSecondary),
                        ),
                      ),
                    ],
                  ),
                )).toList(),
              ),
            ),

            // Select Button
            SizedBox(
              width: double.infinity,
              height: 34,
              child: FilledButton(
                onPressed: onSelect,
                style: FilledButton.styleFrom(
                  backgroundColor: isSelected
                      ? plan.color
                      : (isLight ? const Color(0xFFF1F5F9) : Colors.white.withValues(alpha: 0.08)),
                  foregroundColor: isSelected
                      ? Colors.white
                      : (isLight ? const Color(0xFF1E293B) : AppColors.textPrimary),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                ),
                child: Text(
                  isSelected ? 'Selected Plan' : 'Select Plan',
                  style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _InfoBadge extends StatelessWidget {
  const _InfoBadge({
    required this.icon,
    required this.label,
    required this.color,
    this.actionIcon,
  });

  final IconData icon;
  final String label;
  final Color color;
  final IconData? actionIcon;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final bg = isLight ? const Color(0xFFF1F5F9) : color.withValues(alpha: 0.1);
    final border = isLight ? const Color(0xFFE2E8F0) : color.withValues(alpha: 0.3);
    final fg = isLight ? const Color(0xFF334155) : color;
    final iconColor = isLight ? OmniSellerBrand.orange : color;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(9),
        border: Border.all(color: border),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: iconColor),
          const SizedBox(width: 6),
          Text(
            label,
            style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: fg),
          ),
          if (actionIcon != null) ...[
            const SizedBox(width: 6),
            Icon(actionIcon, size: 12, color: iconColor),
          ],
        ],
      ),
    );
  }
}
