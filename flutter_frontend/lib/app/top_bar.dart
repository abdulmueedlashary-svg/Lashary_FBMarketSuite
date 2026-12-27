part of 'lashary_app.dart';

class _TopBar extends StatelessWidget {
  const _TopBar({
    required this.category,
    required this.controller,
    required this.selectedItem,
    required this.onRefresh,
    required this.onNavigate,
  });
  final String category;
  final AppController controller;
  final _NavItem selectedItem;
  final Future<void> Function({bool silent}) onRefresh;
  final ValueChanged<int> onNavigate;
  @override
  Widget build(BuildContext context) {
    final auth = controller.snapshot?.auth;
    final displayName = auth?.displayName ?? 'Operator';
    final initial = displayName.isNotEmpty ? displayName[0].toUpperCase() : 'O';
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final surfaceColor = isLight
        ? OmniSellerLightTokens.surface
        : OmniSellerDarkTokens.surface;
    final borderColor = isLight
        ? OmniSellerLightTokens.border
        : OmniSellerDarkTokens.border;
    final textMuted = isLight
        ? OmniSellerLightTokens.textMuted
        : OmniSellerDarkTokens.textMuted;
    final textPrimary = isLight
        ? OmniSellerLightTokens.text
        : OmniSellerDarkTokens.text;
    return Container(
      height: 44,
      margin: EdgeInsets.zero,
      padding: const EdgeInsets.symmetric(horizontal: 16),
      decoration: BoxDecoration(
        color: surfaceColor,
        border: Border(bottom: BorderSide(color: borderColor, width: 1.0)),
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final isLarge = constraints.maxWidth >= 1200;
          final showSearch = constraints.maxWidth >= 1000;
          return Row(
            children: [
              // Left: Subtle Page Icon & Breadcrumb
              Container(
                width: 26,
                height: 26,
                decoration: BoxDecoration(
                  color: isLight
                      ? OmniSellerLightTokens.surfaceInset
                      : OmniSellerDarkTokens.surfaceInset,
                  borderRadius: BorderRadius.circular(6),
                  border: Border.all(color: borderColor, width: 1.0),
                ),
                child: Center(
                  child: PhosphorIcon(
                    selectedItem.icon,
                    size: 14,
                    color: selectedItem.color,
                  ),
                ),
              ),
              const SizedBox(width: 10),
              ConstrainedBox(
                constraints: BoxConstraints(maxWidth: isLarge ? 240 : 160),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      'OmniSeller',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: textMuted,
                      ),
                    ),
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 5),
                      child: Text(
                        '/',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w400,
                          color: isLight
                              ? OmniSellerLightTokens.divider
                              : OmniSellerDarkTokens.divider,
                        ),
                      ),
                    ),
                    Flexible(
                      child: Text(
                        selectedItem.label,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w600,
                          color: textPrimary,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const Spacer(),
              // Center: Command Palette Quick Search Pill
              if (showSearch) ...[
                InkWell(
                  onTap: () {
                    if (controller.snapshot != null) {
                      CommandPaletteDialog.show(
                        context,
                        snapshot: controller.snapshot!,
                        onNavigate: onNavigate,
                        onExecuteAction: (action) =>
                            _dispatchCommandPaletteAction(context, controller, action),
                      );
                    }
                  },
                  borderRadius: BorderRadius.circular(7),
                  child: Container(
                    width: 220,
                    height: 28,
                    padding: const EdgeInsets.symmetric(horizontal: 8),
                    decoration: BoxDecoration(
                      color: isLight
                          ? OmniSellerLightTokens.surfaceInset
                          : OmniSellerDarkTokens.surfaceInset,
                      borderRadius: BorderRadius.circular(7),
                      border: Border.all(color: borderColor, width: 1.0),
                    ),
                    child: Row(
                      children: [
                        PhosphorIcon(
                          PhosphorIcons.magnifyingGlass,
                          size: 13,
                          color: textMuted,
                        ),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            'Search actions, profiles...',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 11,
                              color: textMuted,
                              fontWeight: FontWeight.w400,
                            ),
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 4,
                            vertical: 1,
                          ),
                          decoration: BoxDecoration(
                            color: isLight
                                ? const Color(0xFFE2E8F0)
                                : Colors.white.withValues(alpha: 0.08),
                            borderRadius: BorderRadius.circular(3),
                          ),
                          child: Text(
                            'Ctrl+K',
                            style: TextStyle(
                              fontSize: 9,
                              fontWeight: FontWeight.w600,
                              color: isLight
                                  ? const Color(0xFF475569)
                                  : Colors.white60,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: 8),
              ],
              // Right: System & Quick Controls
              // Backend Status Chip
              StatusPill(
                label: controller.backend.connected
                    ? 'Backend OK'
                    : 'Connecting',
                color: controller.backend.connected
                    ? AppColors.success
                    : AppColors.warning,
                icon: controller.backend.connected
                    ? Icons.check_circle_rounded
                    : Icons.sync_rounded,
              ),
              const SizedBox(width: 6),
              // Live Automation Stop HUD (scoped listener — only rebuilds on ticks)
              ValueListenableBuilder<AutomationSummary>(
                valueListenable: controller.automationNotifier,
                builder: (context, auto, _) {
                  if (!auto.running) return const SizedBox.shrink();
                  return Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      EmergencyStopLiveHud(
                        auto: auto,
                        isCompact: !isLarge,
                        onStop: () => _showEmergencyStopConfirm(context, controller),
                      ),
                      const SizedBox(width: 6),
                    ],
                  );
                },
              ),
              // Diagnostic Mode Badge (Gated to Diagnostic Builds)
              if (controller.isDiagnosticMode) ...[
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 6,
                    vertical: 3,
                  ),
                  decoration: BoxDecoration(
                    color: const Color(0xFFF59E0B).withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(
                      color: const Color(0xFFF59E0B).withValues(alpha: 0.4),
                    ),
                  ),
                  child: const Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        Icons.bug_report_rounded,
                        size: 12,
                        color: Color(0xFFF59E0B),
                      ),
                      SizedBox(width: 4),
                      Text(
                        'Diagnostic Mode',
                        style: TextStyle(
                          color: Color(0xFFF59E0B),
                          fontSize: 9.5,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 4),
                IconButton(
                  onPressed: () async {
                    controller.backend.logSemanticAction(
                      'Clicked Open Test Report Folder',
                    );
                    await controller.openTestReportFolder();
                  },
                  tooltip: 'Open Test Report Folder',
                  icon: const Icon(Icons.folder_open_rounded, size: 16),
                ),
                IconButton(
                  onPressed: () async {
                    controller.backend.logSemanticAction(
                      'Clicked Export Diagnostic Report',
                    );
                    final zip = await controller.exportDiagnosticZip();
                    if (context.mounted && zip != null) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                          content: Text('Diagnostic report exported to:\n$zip'),
                          behavior: SnackBarBehavior.floating,
                        ),
                      );
                    }
                  },
                  tooltip: 'Export Current Diagnostic Report',
                  icon: const Icon(Icons.archive_rounded, size: 16),
                ),
                const SizedBox(width: 4),
              ],
              // Web Portals Dropdown Menu (Official Portal + Developer Website)
              _WebsitesMenuButton(isLight: isLight),
              const SizedBox(width: 2),
              // Contact Support Button
              IconButton(
                onPressed: () => ContactSupportDialog.show(
                  context,
                  contact: controller.snapshot?.contact,
                ),
                tooltip: 'Support & Helpdesk',
                icon: PhosphorIcon(
                  PhosphorIcons.headset,
                  size: 16,
                  color: textMuted,
                ),
              ),
              const SizedBox(width: 2),
              // Theme Switcher Button
              IconButton(
                onPressed: () => controller.toggleTheme(theme.brightness),
                tooltip: isLight
                    ? 'Switch to Dark Mode'
                    : 'Switch to Light Mode',
                icon: Icon(
                  isLight ? Icons.dark_mode_rounded : Icons.light_mode_rounded,
                  size: 16,
                  color: textMuted,
                ),
              ),
              // Refresh Button
              IconButton(
                onPressed: controller.refresh,
                tooltip: 'Refresh Snapshot',
                icon: PhosphorIcon(
                  PhosphorIcons.arrowsClockwise,
                  size: 16,
                  color: textMuted,
                ),
              ),
              const SizedBox(width: 4),
              // Account Expiry Timer Badge (if applicable)
              if (auth != null && auth.expiresAt.isNotEmpty) ...[
                AccountTimerBadge(
                  expiresAt: auth.expiresAt,
                  status: auth.status,
                  onTap: () => UserProfileDialog.show(
                    context,
                    auth: auth,
                    onSignIn: controller.signIn,
                    onSignOut: controller.signOut,
                    onActivateDemo: controller.activateDemo,
                  ),
                  onExpired: () =>
                      controller.refreshAccountStatus(silent: false),
                ),
                const SizedBox(width: 4),
              ],
              // User Avatar Pill
              InkWell(
                onTap: () => UserProfileDialog.show(
                  context,
                  auth: auth,
                  onSignIn: controller.signIn,
                  onSignOut: controller.signOut,
                  onActivateDemo: controller.activateDemo,
                ),
                borderRadius: BorderRadius.circular(16),
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 7,
                    vertical: 3.5,
                  ),
                  decoration: BoxDecoration(
                    color: isLight
                        ? OmniSellerLightTokens.surfaceInset
                        : OmniSellerDarkTokens.surfaceInset,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: borderColor, width: 1.0),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      CircleAvatar(
                        radius: 10,
                        backgroundColor: OmniSellerBrand.orange,
                        child: Text(
                          initial,
                          style: const TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w700,
                            color: Colors.white,
                          ),
                        ),
                      ),
                      if (isLarge) ...[
                        const SizedBox(width: 6),
                        Text(
                          displayName,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                            color: textPrimary,
                          ),
                        ),
                        const SizedBox(width: 4),
                        Icon(
                          Icons.keyboard_arrow_down_rounded,
                          size: 14,
                          color: textMuted,
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}

class _WebsitesMenuButton extends StatelessWidget {
  const _WebsitesMenuButton({required this.isLight});
  final bool isLight;
  @override
  Widget build(BuildContext context) {
    final textMuted = isLight
        ? OmniSellerLightTokens.textMuted
        : OmniSellerDarkTokens.textMuted;
    final textPrimary = isLight
        ? OmniSellerLightTokens.text
        : OmniSellerDarkTokens.text;
    final surface = isLight
        ? OmniSellerLightTokens.surface
        : OmniSellerDarkTokens.surface;
    final border = isLight
        ? OmniSellerLightTokens.border
        : OmniSellerDarkTokens.border;
    return PopupMenuButton<String>(
      tooltip: 'Official & Developer Portals',
      icon: PhosphorIcon(PhosphorIcons.globe, size: 16, color: textMuted),
      color: surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(8),
        side: BorderSide(color: border, width: 1.0),
      ),
      onSelected: (url) {
        if (url.startsWith('http')) {
          UrlLauncherService.openBrowser(url);
        }
      },
      itemBuilder: (ctx) => [
        PopupMenuItem(
          value: AppStrings.officialWebsiteUrl,
          height: 38,
          child: Row(
            children: [
              PhosphorIcon(
                PhosphorIcons.globe,
                size: 15,
                color: OmniSellerBrand.orange,
              ),
              const SizedBox(width: 10),
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'Official Portal',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: textPrimary,
                    ),
                  ),
                  Text(
                    'lasharyfbmarketsuite.pages.dev',
                    style: TextStyle(fontSize: 10, color: textMuted),
                  ),
                ],
              ),
            ],
          ),
        ),
        const PopupMenuDivider(height: 1),
        PopupMenuItem(
          value: AppStrings.developerWebsiteUrl,
          height: 38,
          child: Row(
            children: [
              PhosphorIcon(
                PhosphorIcons.buildings,
                size: 15,
                color: const Color(0xFFA78BFA),
              ),
              const SizedBox(width: 10),
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'Developer Website',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: textPrimary,
                    ),
                  ),
                  Text(
                    'lasharysoftwares.online',
                    style: TextStyle(fontSize: 10, color: textMuted),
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

Future<void> _showEmergencyStopConfirm(
  BuildContext context,
  AppController controller,
) async {
  final auto = controller.automationNotifier.value.runId.isNotEmpty
      ? controller.automationNotifier.value
      : controller.snapshot?.dashboard.automation;
  final confirmed = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: AppColors.danger.withValues(alpha: 0.5)),
      ),
      title: const Row(
        children: [
          Icon(Icons.warning_amber_rounded, color: AppColors.danger, size: 28),
          SizedBox(width: 10),
          Text('Emergency Stop Automation?'),
        ],
      ),
      content: Text(
        'This will immediately halt all running marketplace operations${(auto != null && auto.currentAccount.isNotEmpty) ? ' on "${auto.currentAccount}"' : ''}, close active browser sessions, and preserve your current queue progress.',
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(ctx, false),
          child: const Text(
            'Keep Running',
            style: TextStyle(color: AppColors.textMuted),
          ),
        ),
        FilledButton.icon(
          style: FilledButton.styleFrom(backgroundColor: AppColors.danger),
          onPressed: () => Navigator.pop(ctx, true),
          icon: const Icon(Icons.stop_rounded, size: 18),
          label: const Text(
            'STOP NOW',
            style: TextStyle(fontWeight: FontWeight.w800),
          ),
        ),
      ],
    ),
  );
  if (confirmed == true) {
    await controller.automationCommand('stop');
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Emergency Stop sent. Halting all automation...'),
          backgroundColor: AppColors.danger,
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
  }
}

class EmergencyStopLiveHud extends StatefulWidget {
  const EmergencyStopLiveHud({
    super.key,
    required this.auto,
    required this.onStop,
    this.isCompact = false,
  });
  final AutomationSummary auto;
  final VoidCallback onStop;
  final bool isCompact;
  @override
  State<EmergencyStopLiveHud> createState() => _EmergencyStopLiveHudState();
}

class _EmergencyStopLiveHudState extends State<EmergencyStopLiveHud>
    with SingleTickerProviderStateMixin {
  late final AnimationController _pulseController;
  late final Animation<double> _pulseAnimation;
  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1200),
    )..repeat(reverse: true);
    _pulseAnimation = Tween<double>(begin: 0.45, end: 1.0).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );
  }

  @override
  void dispose() {
    _pulseController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _pulseAnimation,
      builder: (context, child) {
        return Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
          decoration: BoxDecoration(
            color: AppColors.danger.withValues(
              alpha: 0.12 * _pulseAnimation.value,
            ),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: AppColors.danger.withValues(
                alpha: 0.4 + 0.35 * _pulseAnimation.value,
              ),
              width: 1.2,
            ),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 8,
                height: 8,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: AppColors.danger.withValues(
                    alpha: _pulseAnimation.value,
                  ),
                  boxShadow: [
                    BoxShadow(
                      color: AppColors.danger.withValues(
                        alpha: 0.6 * _pulseAnimation.value,
                      ),
                      blurRadius: 6,
                      spreadRadius: 1,
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              if (!widget.isCompact) ...[
                Text(
                  widget.auto.currentAccount.isNotEmpty
                      ? 'Posting: ${widget.auto.currentAccount}'
                      : 'Automation Active',
                  style: const TextStyle(
                    color: AppColors.danger,
                    fontWeight: FontWeight.w800,
                    fontSize: 11,
                  ),
                ),
                const SizedBox(width: 8),
              ],
              InkWell(
                onTap: widget.onStop,
                borderRadius: BorderRadius.circular(8),
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 3,
                  ),
                  decoration: BoxDecoration(
                    color: AppColors.danger,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: const Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.stop_rounded, size: 14, color: Colors.white),
                      SizedBox(width: 4),
                      Text(
                        'STOP (Esc)',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 10,
                          fontWeight: FontWeight.w900,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
