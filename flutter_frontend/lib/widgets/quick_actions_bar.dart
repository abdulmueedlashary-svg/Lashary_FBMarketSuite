import 'package:flutter/material.dart';
import '../theme/app_theme.dart';
import '../constants/app_nav_routes.dart';

class QuickActionItem {
  const QuickActionItem({
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.pageIndex,
  });

  final String title;
  final String subtitle;
  final IconData icon;
  final int pageIndex;
}

class QuickActionsBar extends StatelessWidget {
  const QuickActionsBar({super.key, this.onNavigate});

  final ValueChanged<int>? onNavigate;

  static const actions = [
    QuickActionItem(
      title: 'Add Account',
      subtitle: 'Connect Facebook profile',
      icon: Icons.person_add_rounded,
      pageIndex: AppNavRoutes.accounts,
    ),
    QuickActionItem(
      title: 'FB ID Creator',
      subtitle: 'Auto account gen & SMS',
      icon: Icons.person_add_alt_1_rounded,
      pageIndex: AppNavRoutes.fbIdCreator,
    ),
    QuickActionItem(
      title: 'Auto Clicker',
      subtitle: 'Precision clicker (F4)',
      icon: Icons.ads_click_rounded,
      pageIndex: AppNavRoutes.autoClicker,
    ),
    QuickActionItem(
      title: 'SMS Verification',
      subtitle: 'OTP numbers & balances',
      icon: Icons.verified_user_rounded,
      pageIndex: AppNavRoutes.smsVerification,
    ),
    QuickActionItem(
      title: 'Proxy Manager',
      subtitle: 'Configure proxies & IP',
      icon: Icons.shield_rounded,
      pageIndex: AppNavRoutes.accounts,
    ),
    QuickActionItem(
      title: 'New Item Listing',
      subtitle: 'Post marketplace products',
      icon: Icons.add_shopping_cart_rounded,
      pageIndex: AppNavRoutes.itemListings,
    ),
    QuickActionItem(
      title: 'Vehicle Listing',
      subtitle: 'Automate car listings',
      icon: Icons.directions_car_rounded,
      pageIndex: AppNavRoutes.vehicleListings,
    ),
    QuickActionItem(
      title: 'Property Listing',
      subtitle: 'Automate real estate posts',
      icon: Icons.apartment_rounded,
      pageIndex: AppNavRoutes.propertyListings,
    ),
    QuickActionItem(
      title: 'Inventory',
      subtitle: 'Manage listing groups',
      icon: Icons.inventory_2_rounded,
      pageIndex: AppNavRoutes.inventory,
    ),
    QuickActionItem(
      title: 'Create Campaign',
      subtitle: 'Multi-account posting',
      icon: Icons.campaign_rounded,
      pageIndex: AppNavRoutes.campaigns,
    ),
    QuickActionItem(
      title: 'Scheduler',
      subtitle: 'Automated schedules',
      icon: Icons.schedule_rounded,
      pageIndex: AppNavRoutes.campaigns,
    ),
    QuickActionItem(
      title: 'Auto-Reply Lead Hunter',
      subtitle: 'AI customer conversion',
      icon: Icons.mark_chat_read_rounded,
      pageIndex: AppNavRoutes.autoReply,
    ),
    QuickActionItem(
      title: 'Analytics & Funnels',
      subtitle: 'View listing metrics',
      icon: Icons.query_stats_rounded,
      pageIndex: AppNavRoutes.analytics,
    ),
    QuickActionItem(
      title: 'System Diagnostics',
      subtitle: 'Test components & logs',
      icon: Icons.bug_report_rounded,
      pageIndex: AppNavRoutes.diagnostics,
    ),
    QuickActionItem(
      title: 'Settings & Theme',
      subtitle: 'Light/Dark themes & keys',
      icon: Icons.tune_rounded,
      pageIndex: AppNavRoutes.settings,
    ),
  ];

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Icon(Icons.flash_on_rounded, size: 18, color: OmniSellerBrand.orange),
            const SizedBox(width: 8),
            Text(
              'Quick Shortcuts',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w800,
                    letterSpacing: -0.2,
                  ),
            ),
            const SizedBox(width: 10),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: isLight ? OmniSellerBrand.orangeTint : const Color(0x28FC5C20),
                borderRadius: BorderRadius.circular(20),
                border: Border.all(
                  color: OmniSellerBrand.orange.withValues(alpha: 0.35),
                  width: 1,
                ),
              ),
              child: const Text(
                '1-Click Jump',
                style: TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.w800,
                  color: OmniSellerBrand.orange,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        LayoutBuilder(
          builder: (context, constraints) {
            final colCount = constraints.maxWidth >= 1200
                ? 5
                : (constraints.maxWidth >= 760 ? 3 : 2);
            final itemWidth =
                (constraints.maxWidth - (colCount - 1) * 10) / colCount;

            return Wrap(
              spacing: 10,
              runSpacing: 10,
              children: actions.map((item) {
                return SizedBox(
                  width: itemWidth,
                  child: _QuickActionCard(
                    item: item,
                    onTap: onNavigate != null
                        ? () => onNavigate!(item.pageIndex)
                        : null,
                  ),
                );
              }).toList(),
            );
          },
        ),
      ],
    );
  }
}

class _QuickActionCard extends StatefulWidget {
  const _QuickActionCard({required this.item, this.onTap});

  final QuickActionItem item;
  final VoidCallback? onTap;

  @override
  State<_QuickActionCard> createState() => _QuickActionCardState();
}

class _QuickActionCardState extends State<_QuickActionCard> {
  bool _hovered = false;

  @override
  Widget build(BuildContext context) {
    final item = widget.item;
    final isLight = Theme.of(context).brightness == Brightness.light;

    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;

    final bgColor = _hovered
        ? (isLight ? OmniSellerBrand.orangeTint : const Color(0x22FC5C20))
        : surfaceColor;

    final activeBorder = _hovered
        ? OmniSellerBrand.orange.withValues(alpha: 0.5)
        : borderColor;

    return MouseRegion(
      onEnter: (_) => setState(() => _hovered = true),
      onExit: (_) => setState(() => _hovered = false),
      cursor: SystemMouseCursors.click,
      child: GestureDetector(
        onTap: widget.onTap,
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 140),
          curve: Curves.easeOutCubic,
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
          decoration: BoxDecoration(
            color: bgColor,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: activeBorder,
              width: 1.0,
            ),
          ),
          child: Row(
            children: [
              Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  color: _hovered
                      ? (isLight ? Colors.white : const Color(0x33FC5C20))
                      : surfaceInsetColor,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                    color: _hovered
                        ? OmniSellerBrand.orange.withValues(alpha: 0.3)
                        : borderColor,
                  ),
                ),
                child: Icon(
                  item.icon,
                  size: 18,
                  color: _hovered ? OmniSellerBrand.orange : (isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      item.title,
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                        color: _hovered ? OmniSellerBrand.orange : textColor,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                    const SizedBox(height: 2),
                    Text(
                      item.subtitle,
                      style: TextStyle(
                        fontSize: 10.5,
                        color: textMuted,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ],
                ),
              ),
              Icon(
                Icons.arrow_forward_ios_rounded,
                size: 11,
                color: _hovered
                    ? OmniSellerBrand.orange
                    : (isLight ? const Color(0xFF9CA3AF) : const Color(0xFF4B5563)),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
