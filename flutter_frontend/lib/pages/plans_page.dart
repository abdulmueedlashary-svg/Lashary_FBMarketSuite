import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../services/backend_service.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../widgets/glass_card.dart';

class PlansPage extends StatefulWidget {
  const PlansPage({
    super.key,
    required this.user,
    this.contact,
    this.backend,
  });

  final UserProfileData user;
  final ContactInfoData? contact;
  final BackendClient? backend;

  @override
  State<PlansPage> createState() => _PlansPageState();
}

class _PlansPageState extends State<PlansPage> {
  bool _isAnnual = false;
  List<PlanTierData> _plans = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _isAnnual = widget.user.billingCycle.toLowerCase() == 'annual';
    _loadPlans();
  }

  Future<void> _loadPlans() async {
    if (widget.backend != null) {
      final list = await widget.backend!.loadPricingCatalogue();
      if (mounted) {
        setState(() {
          _plans = list;
          _loading = false;
        });
      }
    } else {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  void _openWhatsAppForPlan(String planName, int seats) {
    final phone = widget.contact?.supportWhatsappNumber.isNotEmpty == true
        ? widget.contact!.supportWhatsappNumber
        : '923347881924';

    final msg = UrlLauncherService.buildWhatsAppActivationMessage(
      displayName: widget.user.displayName,
      email: widget.user.email,
      accountId: widget.user.friendlyAccountId,
      requestedPlan: planName,
      seatCount: seats,
      billingCycle: _isAnnual ? 'annual' : 'monthly',
      deviceId: widget.user.deviceId,
      osVersion: widget.user.osVersion,
      appVersion: widget.contact?.version.isNotEmpty == true ? widget.contact!.version : '1.5.0-rc.3',
    );

    UrlLauncherService.openWhatsApp(phone, text: msg);
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header
          GlassCard(
            child: Padding(
              padding: const EdgeInsets.all(22),
              child: Row(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      color: isLight ? OmniSellerBrand.orangeTint : OmniSellerBrand.orange.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: const Icon(Icons.workspace_premium_rounded, color: OmniSellerBrand.orange, size: 24),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Subscription Plans & Device Seats',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w900,
                            color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          'Current Active Plan: ${widget.user.planName} (${widget.user.seatLimit} PC Seat${widget.user.seatLimit > 1 ? 's' : ''}) • ${widget.user.approvedDevicesCount} Approved',
                          style: const TextStyle(fontSize: 12, color: OmniSellerBrand.orange, fontWeight: FontWeight.w700),
                        ),
                      ],
                    ),
                  ),
                  // Cycle Toggle
                  Container(
                    padding: const EdgeInsets.all(4),
                    decoration: BoxDecoration(
                      color: isLight ? OmniSellerLightTokens.surfaceInset : AppColors.surfaceStrong,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: isLight ? OmniSellerLightTokens.border : AppColors.border),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        ChoiceChip(
                          label: const Text('Monthly', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                          selected: !_isAnnual,
                          onSelected: (val) => setState(() => _isAnnual = !val),
                        ),
                        const SizedBox(width: 4),
                        ChoiceChip(
                          label: const Text('Annual (Save 20%)', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                          selected: _isAnnual,
                          onSelected: (val) => setState(() => _isAnnual = val),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 20),

          // Plans Grid
          if (_loading)
            const Center(child: CircularProgressIndicator())
          else ...[
            GridView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                maxCrossAxisExtent: 380,
                crossAxisSpacing: 14,
                mainAxisSpacing: 14,
                mainAxisExtent: 310,
              ),
              itemCount: _plans.length,
              itemBuilder: (context, idx) {
                final p = _plans[idx];
                final isCurrent = p.id.toLowerCase() == widget.user.planId.toLowerCase();
                final pricePkr = _isAnnual ? p.annualPricePkr : p.monthlyPricePkr;
                final priceUsd = _isAnnual ? p.annualPriceUsd : p.monthlyPriceUsd;
                final priceText = p.isCustom
                    ? 'Custom Quote'
                    : '\$$priceUsd USD  •  Rs $pricePkr PKR${_isAnnual ? '/yr' : '/mo'}';

                return GlassCard(
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Text(
                              p.name,
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w900,
                                color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                              ),
                            ),
                            const Spacer(),
                            if (isCurrent)
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: AppColors.success.withValues(alpha: 0.2),
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: const Text('CURRENT PLAN', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w900, color: AppColors.success)),
                              ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(p.description, style: const TextStyle(fontSize: 11, color: AppColors.textMuted)),
                        const SizedBox(height: 8),
                        Text(priceText, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: AppColors.accent)),
                        const SizedBox(height: 10),
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          children: [
                            _featurePill(Icons.all_inclusive_rounded, 'Unlimited Accounts'),
                            _featurePill(Icons.bolt_rounded, '${p.concurrentThreads} Runner${p.concurrentThreads > 1 ? 's' : ''}'),
                            _featurePill(Icons.computer_rounded, '${p.seats} PC Seat${p.seats > 1 ? 's' : ''}'),
                          ],
                        ),
                        const Spacer(),
                        FilledButton.icon(
                          onPressed: () => _openWhatsAppForPlan(p.name, p.seats),
                          style: FilledButton.styleFrom(
                            backgroundColor: isCurrent
                                ? (Theme.of(context).brightness == Brightness.light
                                      ? OmniSellerLightTokens.surfaceInset
                                      : AppColors.surfaceStrong)
                                : AppColors.primary,
                            foregroundColor: isCurrent
                                ? (Theme.of(context).brightness == Brightness.light
                                      ? OmniSellerLightTokens.text
                                      : Colors.white)
                                : Colors.white,
                            minimumSize: const Size.fromHeight(38),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                          ),
                          icon: Icon(isCurrent ? Icons.check_circle_rounded : Icons.chat_bubble_rounded, size: 14),
                          label: Text(isCurrent ? 'Plan Active' : 'Select Plan on WhatsApp', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ],
        ],
      ),
    );
  }

  Widget _featurePill(IconData icon, String label) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
      decoration: BoxDecoration(
        color: AppColors.surfaceStrong,
        borderRadius: BorderRadius.circular(6),
        border: Border.all(color: AppColors.border),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 11, color: AppColors.accent),
          const SizedBox(width: 4),
          Text(label, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: AppColors.textSecondary)),
        ],
      ),
    );
  }
}
