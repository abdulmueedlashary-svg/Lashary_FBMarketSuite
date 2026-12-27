part of 'lashary_app.dart';

class _NavItem {
  const _NavItem(
    this.label,
    this.icon,
    this.color,
    this.description, {
    this.section = '',
    this.animationType = OmniIconAnimationType.scale,
  });
  final String label, description, section;
  final PhosphorIconData icon;
  final Color color;
  final OmniIconAnimationType animationType;
}

const _navigation = [
  _NavItem(
    'Dashboard',
    OmniIconRegistry.dashboard,
    OmniIconRegistry.dashboardColor,
    'Live Overview',
    section: 'MAIN',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'Accounts',
    OmniIconRegistry.accounts,
    OmniIconRegistry.accountsColor,
    'Saved Profiles',
    animationType: OmniIconAnimationType.horizontalNudge,
  ),
  _NavItem(
    'Item Listings',
    OmniIconRegistry.itemListings,
    OmniIconRegistry.itemListingsColor,
    'Item Workspace',
    section: 'MARKETPLACE',
    animationType: OmniIconAnimationType.verticalLift,
  ),
  _NavItem(
    'Vehicle Listings',
    OmniIconRegistry.vehicleListings,
    OmniIconRegistry.vehicleListingsColor,
    'Vehicle Workspace',
    animationType: OmniIconAnimationType.horizontalNudge,
  ),
  _NavItem(
    'Property Listings',
    OmniIconRegistry.propertyListings,
    OmniIconRegistry.propertyListingsColor,
    'Property Workspace',
    animationType: OmniIconAnimationType.verticalLift,
  ),
  _NavItem(
    'Inventory',
    OmniIconRegistry.inventory,
    OmniIconRegistry.inventoryColor,
    'Listing Groups',
    animationType: OmniIconAnimationType.verticalLift,
  ),
  _NavItem(
    'Campaigns',
    OmniIconRegistry.campaigns,
    OmniIconRegistry.campaignsColor,
    'Automation Schedules',
    section: 'AUTOMATION',
    animationType: OmniIconAnimationType.tilt,
  ),
  _NavItem(
    'FB ID Creator',
    OmniIconRegistry.fbIdCreator,
    OmniIconRegistry.fbIdCreatorColor,
    'Auto Account Gen & SMS',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'Auto Clicker',
    OmniIconRegistry.autoClicker,
    OmniIconRegistry.autoClickerColor,
    'Precision Anti-Detection',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'SMS Verification',
    OmniIconRegistry.smsVerification,
    OmniIconRegistry.smsVerificationColor,
    'OTP Numbers & Checkpoints',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'Like & Comment',
    OmniIconRegistry.likeAndComment,
    OmniIconRegistry.likeAndCommentColor,
    'Post Interaction',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'Scrape Data',
    OmniIconRegistry.scrapeData,
    OmniIconRegistry.scrapeDataColor,
    'CSV Collection',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'ID Warmup',
    OmniIconRegistry.idWarmup,
    OmniIconRegistry.idWarmupColor,
    'Anti-Ban Simulation',
    animationType: OmniIconAnimationType.pulse,
  ),
  _NavItem(
    'AI Auto Reply',
    OmniIconRegistry.autoReply,
    OmniIconRegistry.autoReplyColor,
    'Inbox Bot & CRM',
    animationType: OmniIconAnimationType.tilt,
  ),
  _NavItem(
    'Ultra AI Tools',
    OmniIconRegistry.ultraAiTools,
    OmniIconRegistry.ultraAiToolsColor,
    'Image Studio & Spinner',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'Job History',
    OmniIconRegistry.jobHistory,
    OmniIconRegistry.jobHistoryColor,
    'Recent Activity',
    section: 'MONITORING',
    animationType: OmniIconAnimationType.gearRotate,
  ),
  _NavItem(
    'Analytics',
    OmniIconRegistry.analytics,
    OmniIconRegistry.analyticsColor,
    'Performance Metrics',
    animationType: OmniIconAnimationType.verticalLift,
  ),
  _NavItem(
    'Logs',
    OmniIconRegistry.logs,
    OmniIconRegistry.logsColor,
    'Support Diagnostics',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'Diagnostics',
    OmniIconRegistry.diagnostics,
    OmniIconRegistry.diagnosticsColor,
    'Subsystem Health',
    animationType: OmniIconAnimationType.pulse,
  ),
  _NavItem(
    'Maintenance',
    OmniIconRegistry.maintenance,
    OmniIconRegistry.maintenanceColor,
    'Storage Cleanup',
    section: 'SYSTEM',
    animationType: OmniIconAnimationType.tilt,
  ),
  _NavItem(
    'Help & Support',
    OmniIconRegistry.help,
    OmniIconRegistry.helpColor,
    'Developer & Guides',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'Settings',
    OmniIconRegistry.settings,
    OmniIconRegistry.settingsColor,
    'Preferences & Keys',
    animationType: OmniIconAnimationType.gearRotate,
  ),
  _NavItem(
    'Pay-Per-Call OS',
    OmniIconRegistry.payPerCall,
    OmniIconRegistry.payPerCallColor,
    'High Payout Calls & Radar',
    section: 'COMMERCIAL',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'Facebook Group Suite',
    OmniIconRegistry.groupSuite,
    OmniIconRegistry.groupSuiteColor,
    'Auto Join, Post & Bump',
    section: 'COMMERCIAL',
    animationType: OmniIconAnimationType.scale,
  ),
  _NavItem(
    'AI Video Studio',
    OmniIconRegistry.aiVideoStudio,
    OmniIconRegistry.aiVideoStudioColor,
    'Product videos',
    section: 'COMMERCIAL',
    animationType: OmniIconAnimationType.scale,
  ),
];
const _sidebarGroups = [
  (
    label: 'Listings',
    start: AppNavRoutes.vehicleListings,
    end: AppNavRoutes.campaigns,
    icon: Icons.storefront_outlined,
  ),
  (
    label: 'Automation',
    start: AppNavRoutes.fbIdCreator,
    end: AppNavRoutes.jobHistory,
    icon: Icons.bolt_outlined,
  ),
  (
    label: 'Activity',
    start: AppNavRoutes.jobHistory,
    end: AppNavRoutes.maintenance,
    icon: Icons.insights_outlined,
  ),
  (
    label: 'Workspace tools',
    start: AppNavRoutes.maintenance,
    end: AppNavRoutes.settings,
    icon: Icons.build_outlined,
  ),
  (
    label: 'Sales tools',
    start: AppNavRoutes.payPerCall,
    end: AppNavRoutes.aiVideoStudio + 1,
    icon: Icons.work_outline_rounded,
  ),
];

class _Sidebar extends StatefulWidget {
  const _Sidebar({
    required this.expanded,
    required this.selected,
    required this.onToggleExpanded,
    required this.onSelected,
  });
  final bool expanded;
  final int selected;
  final VoidCallback onToggleExpanded;
  final ValueChanged<int> onSelected;
  @override
  State<_Sidebar> createState() => _SidebarState();
}

class _SidebarState extends State<_Sidebar> {
  final Set<String> _openGroups = {};

  @override
  void didUpdateWidget(covariant _Sidebar oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.selected == widget.selected) return;
    for (final group in _sidebarGroups) {
      if (widget.selected >= group.start && widget.selected < group.end) {
        _openGroups.add(group.label);
      }
    }
  }

  Widget _destination(int index) => Padding(
    padding: const EdgeInsets.only(bottom: 2),
    child: _NavButton(
      item: _navigation[index],
      selected: index == widget.selected,
      expanded: widget.expanded,
      onTap: () => widget.onSelected(index),
    ),
  );

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final borderColor = isLight
        ? OmniSellerLightTokens.border
        : OmniSellerDarkTokens.border;
    final sidebarBg = isLight
        ? OmniSellerLightTokens.sidebar
        : OmniSellerDarkTokens.sidebar;
    return AnimatedContainer(
      duration: const Duration(milliseconds: 180),
      curve: Curves.easeInOutCubic,
      width: widget.expanded ? 240 : 64,
      margin: EdgeInsets.zero,
      decoration: BoxDecoration(
        color: sidebarBg,
        border: Border(right: BorderSide(color: borderColor, width: 1.0)),
      ),
      padding: EdgeInsets.symmetric(
        horizontal: widget.expanded ? 12 : 6,
        vertical: 12,
      ),
      child: Column(
        children: [
          // App Brand Header
          SizedBox(
            height: 44,
            child: ClipRect(
              child: OverflowBox(
                minWidth: 0,
                maxWidth: 240,
                alignment: widget.expanded
                    ? Alignment.centerLeft
                    : Alignment.center,
                child: SizedBox(
                  width: widget.expanded ? 212 : 52,
                  child: widget.expanded
                      ? Row(
                          children: [
                            ClipRRect(
                              borderRadius: BorderRadius.circular(6),
                              child: Image.asset(
                                'assets/brand/app_icon.png',
                                width: 28,
                                height: 28,
                                fit: BoxFit.contain,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisAlignment: MainAxisAlignment.center,
                                children: [
                                  Text(
                                    'OmniSeller',
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      color: isLight
                                          ? OmniSellerLightTokens.text
                                          : OmniSellerDarkTokens.text,
                                      fontWeight: FontWeight.w700,
                                      fontSize: 14,
                                      letterSpacing: -0.2,
                                    ),
                                  ),
                                  const SizedBox(height: 1),
                                  Text(
                                    'by Lashary Softwares',
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      color: isLight
                                          ? OmniSellerLightTokens.textMuted
                                          : OmniSellerDarkTokens.textMuted,
                                      fontWeight: FontWeight.w500,
                                      fontSize: 10,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        )
                      : Center(
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(6),
                            child: Image.asset(
                              'assets/brand/app_icon.png',
                              width: 28,
                              height: 28,
                              fit: BoxFit.contain,
                            ),
                          ),
                        ),
                ),
              ),
            ),
          ),
          const SizedBox(height: 8),
          Divider(color: borderColor, height: 1),
          const SizedBox(height: 8),
          // Navigation Item List
          Expanded(
            child: Material(
              color: Colors.transparent,
              child: ListView(
                padding: EdgeInsets.zero,
                children: [
                  _destination(AppNavRoutes.dashboard),
                  _destination(AppNavRoutes.accounts),
                  _destination(AppNavRoutes.itemListings),
                  _destination(AppNavRoutes.campaigns),
                  const SizedBox(height: 8),
                  for (final group in _sidebarGroups)
                    if (widget.expanded) ...[
                      Semantics(
                        expanded: _openGroups.contains(group.label),
                        child: ListTile(
                          dense: true,
                          contentPadding: const EdgeInsets.symmetric(
                            horizontal: 8,
                          ),
                          leading: Icon(group.icon, size: 17),
                          title: Text(
                            group.label,
                            style: theme.textTheme.labelLarge,
                          ),
                          trailing: Icon(
                            _openGroups.contains(group.label)
                                ? Icons.expand_less_rounded
                                : Icons.expand_more_rounded,
                            size: 16,
                          ),
                          onTap: () => setState(() {
                            if (!_openGroups.remove(group.label)) {
                              _openGroups.add(group.label);
                            }
                          }),
                        ),
                      ),
                      if (_openGroups.contains(group.label))
                        for (
                          var index = group.start;
                          index < group.end;
                          index++
                        )
                          _destination(index),
                    ] else
                      PopupMenuButton<int>(
                        icon: Icon(group.icon, size: 20),
                        tooltip: group.label,
                        onSelected: widget.onSelected,
                        itemBuilder: (context) => [
                          for (
                            var index = group.start;
                            index < group.end;
                            index++
                          )
                            PopupMenuItem(
                              value: index,
                              child: Text(_navigation[index].label),
                            ),
                        ],
                      ),
                  _destination(AppNavRoutes.settings),
                ],
              ),
            ),
          ),
          const SizedBox(height: 6),
          Divider(color: borderColor, height: 1),
          const SizedBox(height: 6),
          // Collapse / Expand Toggle Button
          InkWell(
            onTap: widget.onToggleExpanded,
            borderRadius: BorderRadius.circular(8),
            child: Container(
              height: 32,
              decoration: BoxDecoration(
                color: isLight
                    ? OmniSellerLightTokens.surfaceInset
                    : OmniSellerDarkTokens.surfaceInset,
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: borderColor, width: 0.8),
              ),
              child: ClipRect(
                child: OverflowBox(
                  minWidth: 0,
                  maxWidth: 240,
                  alignment: widget.expanded
                      ? Alignment.centerLeft
                      : Alignment.center,
                  child: SizedBox(
                    width: widget.expanded ? 212 : 52,
                    child: widget.expanded
                        ? Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 10),
                            child: Row(
                              children: [
                                Icon(
                                  Icons.chevron_left_rounded,
                                  size: 20,
                                  color: isLight
                                      ? OmniSellerLightTokens.textMuted
                                      : OmniSellerDarkTokens.textMuted,
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text(
                                    'Collapse Sidebar',
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      color: isLight
                                          ? OmniSellerLightTokens.textMuted
                                          : OmniSellerDarkTokens.textMuted,
                                      fontSize: 11,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          )
                        : Center(
                            child: Icon(
                              Icons.chevron_right_rounded,
                              size: 20,
                              color: isLight
                                  ? OmniSellerLightTokens.textMuted
                                  : OmniSellerDarkTokens.textMuted,
                            ),
                          ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _NavButton extends StatefulWidget {
  const _NavButton({
    required this.item,
    required this.selected,
    required this.expanded,
    required this.onTap,
  });
  final _NavItem item;
  final bool selected, expanded;
  final VoidCallback onTap;
  @override
  State<_NavButton> createState() => _NavButtonState();
}

class _NavButtonState extends State<_NavButton> {
  bool hovering = false;
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final isSelected = widget.selected;
    // Solid flat surface tokens - STRICT ZERO GRADIENTS
    final activeBg = isLight
        ? OmniSellerBrand.orangeTint
        : OmniSellerDarkTokens.selected;
    final activeBorder = isLight
        ? OmniSellerBrand.orangeBorder
        : OmniSellerBrand.orange.withValues(alpha: 0.45);
    final hoverBg = isLight
        ? OmniSellerLightTokens.surfaceHover
        : OmniSellerDarkTokens.surfaceHover;
    // Enterprise SaaS sidebar icon color:
    // When selected: high-saturation Brand Flame Orange
    // When hovered: high-saturation accent color from registry
    // When resting: disciplined steel-slate (eliminates cartoon rainbow clutter)
    final iconColor = isSelected
        ? OmniSellerBrand.orange
        : (hovering
              ? widget.item.color
              : (isLight
                    ? OmniSellerLightTokens.textSecondary
                    : OmniSellerDarkTokens.textSecondary));
    final textColor = isSelected
        ? (isLight
              ? OmniSellerLightTokens.selectedText
              : OmniSellerDarkTokens.selectedText)
        : (hovering
              ? (isLight
                    ? OmniSellerLightTokens.text
                    : OmniSellerDarkTokens.text)
              : (isLight
                    ? OmniSellerLightTokens.textSecondary
                    : OmniSellerDarkTokens.textSecondary));
    final tooltipMsg = widget.item.description.isNotEmpty
        ? '${widget.item.label} • ${widget.item.description}'
        : widget.item.label;
    return Tooltip(
      message: tooltipMsg,
      waitDuration: const Duration(milliseconds: 300),
      child: MouseRegion(
        onEnter: (_) => setState(() => hovering = true),
        onExit: (_) => setState(() => hovering = false),
        child: Semantics(
          button: true,
          label: widget.item.label,
          selected: isSelected,
          child: InkWell(
            onTap: widget.onTap,
            borderRadius: BorderRadius.circular(8),
            focusColor: theme.colorScheme.primary.withValues(alpha: 0.22),
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 140),
              height: 36,
              margin: const EdgeInsets.symmetric(vertical: 1),
              padding: EdgeInsets.symmetric(
                horizontal: widget.expanded ? 8 : 4,
              ),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(8),
                color: isSelected
                    ? activeBg
                    : (hovering ? hoverBg : Colors.transparent),
                border: Border.all(
                  color: isSelected ? activeBorder : Colors.transparent,
                  width: 1.0,
                ),
              ),
              child: widget.expanded
                  ? Row(
                      children: [
                        Container(
                          width: 24,
                          height: 24,
                          alignment: Alignment.center,
                          child: OmniAnimatedIcon(
                            icon: widget.item.icon,
                            color: iconColor,
                            size: OmniIconSize.nav,
                            animationType: widget.item.animationType,
                            isHovered: hovering,
                            isSelected: isSelected,
                            useDuotone: isSelected,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            widget.item.label,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              color: textColor,
                              fontSize: 13,
                              fontWeight: isSelected
                                  ? FontWeight.w600
                                  : FontWeight.w500,
                              letterSpacing: -0.1,
                            ),
                          ),
                        ),
                        if (isSelected)
                          Container(
                            width: 6,
                            height: 6,
                            decoration: const BoxDecoration(
                              shape: BoxShape.circle,
                              color: OmniSellerBrand.orange,
                            ),
                          ),
                      ],
                    )
                  : Center(
                      child: Container(
                        width: 32,
                        height: 32,
                        decoration: BoxDecoration(
                          color: isSelected ? activeBg : Colors.transparent,
                          borderRadius: BorderRadius.circular(7),
                        ),
                        child: Center(
                          child: OmniAnimatedIcon(
                            icon: widget.item.icon,
                            color: iconColor,
                            size: OmniIconSize.nav,
                            animationType: widget.item.animationType,
                            isHovered: hovering,
                            isSelected: isSelected,
                            useDuotone: isSelected,
                          ),
                        ),
                      ),
                    ),
            ),
          ),
        ),
      ),
    );
  }
}
