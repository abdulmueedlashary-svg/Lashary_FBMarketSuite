import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../constants/app_nav_routes.dart';
import '../models/app_snapshot.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../theme/theme_tokens.dart';
import '../constants/app_strings.dart';
import '../services/url_launcher_service.dart';

class CommandPaletteItem {
  const CommandPaletteItem({
    required this.title,
    required this.subtitle,
    required this.category,
    required this.icon,
    this.iconColor,
    this.badge,
    this.badgeColor,
    required this.onSelect,
  });

  final String title;
  final String subtitle;
  final String category;
  final IconData icon;
  final Color? iconColor;
  final String? badge;
  final Color? badgeColor;
  final VoidCallback onSelect;
}

class CommandPaletteDialog extends StatefulWidget {
  const CommandPaletteDialog({
    super.key,
    required this.snapshot,
    required this.onNavigate,
    required this.onExecuteAction,
  });

  final AppSnapshot snapshot;
  final ValueChanged<int> onNavigate;
  final ValueChanged<String> onExecuteAction;

  static Future<void> show(
    BuildContext context, {
    required AppSnapshot snapshot,
    required ValueChanged<int> onNavigate,
    required ValueChanged<String> onExecuteAction,
  }) =>
      showDialog<void>(
        context: context,
        barrierDismissible: true,
        barrierColor: Colors.black.withValues(alpha: 0.65),
        builder: (_) => CommandPaletteDialog(
          snapshot: snapshot,
          onNavigate: onNavigate,
          onExecuteAction: onExecuteAction,
        ),
      );

  @override
  State<CommandPaletteDialog> createState() => _CommandPaletteDialogState();
}

class _CommandPaletteDialogState extends State<CommandPaletteDialog> {
  final TextEditingController _searchCtrl = TextEditingController();
  final FocusNode _focusNode = FocusNode();
  final FocusNode _keyFocusNode = FocusNode();
  final ScrollController _scrollController = ScrollController();
  int _selectedIndex = 0;
  String _query = '';
  late List<CommandPaletteItem> _allItems;

  @override
  void initState() {
    super.initState();
    _allItems = _buildAllItems();
    _searchCtrl.addListener(() {
      final q = _searchCtrl.text.trim().toLowerCase();
      if (_query != q) {
        setState(() {
          _query = q;
          _selectedIndex = 0;
        });
      }
    });
  }

  @override
  void didUpdateWidget(covariant CommandPaletteDialog oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.snapshot != widget.snapshot) {
      _allItems = _buildAllItems();
    }
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    _focusNode.dispose();
    _keyFocusNode.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  List<CommandPaletteItem> _buildAllItems() {
    final items = <CommandPaletteItem>[];

    // 1. Operational Actions (No emojis, crisp Phosphor icons, distinct solid accent colors)
    final isRunning = widget.snapshot.dashboard.automation.running;
    if (isRunning) {
      items.add(
        CommandPaletteItem(
          title: 'Emergency Stop Automation',
          subtitle: 'Immediately halt active Playwright browser routines',
          category: 'Actions',
          icon: PhosphorIconsRegular.stopCircle,
          iconColor: OmniIconColors.dangerRed,
          badge: 'RUNNING',
          badgeColor: OmniIconColors.dangerRed,
          onSelect: () => widget.onExecuteAction('stop'),
        ),
      );
    } else {
      items.add(
        CommandPaletteItem(
          title: 'Start Marketplace Listing',
          subtitle: 'Launch active listing automation with review-first durability',
          category: 'Actions',
          icon: PhosphorIconsRegular.playCircle,
          iconColor: OmniIconColors.mintGreen,
          badge: 'READY',
          badgeColor: OmniIconColors.mintGreen,
          onSelect: () => widget.onExecuteAction('start'),
        ),
      );
    }

    items.addAll([
      CommandPaletteItem(
        title: 'Ping All Proxies',
        subtitle: 'Fleet-wide batch latency and egress diagnostic test',
        category: 'Actions',
        icon: PhosphorIconsRegular.lightning,
        iconColor: OmniIconColors.brandOrange,
        badge: 'PROXY',
        badgeColor: OmniIconColors.brandOrange,
        onSelect: () {
          widget.onNavigate(AppNavRoutes.accounts);
          widget.onExecuteAction('ping_all_proxies');
        },
      ),
      CommandPaletteItem(
        title: 'Start Account Warm-Up Routine',
        subtitle: 'Natural human activity feed browsing and post interaction',
        category: 'Actions',
        icon: PhosphorIconsRegular.fire,
        iconColor: OmniIconColors.amber,
        badge: 'WARMUP',
        badgeColor: OmniIconColors.amber,
        onSelect: () => widget.onNavigate(AppNavRoutes.idWarmup),
      ),
      CommandPaletteItem(
        title: 'Add Facebook Account',
        subtitle: 'Register new isolated browser container profile',
        category: 'Actions',
        icon: PhosphorIconsRegular.userPlus,
        iconColor: OmniIconColors.skyBlue,
        onSelect: () => widget.onNavigate(AppNavRoutes.accounts),
      ),
      CommandPaletteItem(
        title: 'Bulk Import Accounts',
        subtitle: 'Import multi-account fleet from CSV or JSON format',
        category: 'Actions',
        icon: PhosphorIconsRegular.downloadSimple,
        iconColor: OmniIconColors.skyBlue,
        onSelect: () {
          widget.onNavigate(AppNavRoutes.accounts);
          widget.onExecuteAction('import_accounts');
        },
      ),
      CommandPaletteItem(
        title: 'Export Accounts',
        subtitle: 'Export account fleet for team backups or migration',
        category: 'Actions',
        icon: PhosphorIconsRegular.uploadSimple,
        iconColor: OmniIconColors.skyBlue,
        onSelect: () {
          widget.onNavigate(AppNavRoutes.accounts);
          widget.onExecuteAction('export_accounts');
        },
      ),
      CommandPaletteItem(
        title: 'Toggle Appearance / Theme',
        subtitle: 'Switch between Dark, Light, AMOLED, and High-Contrast modes',
        category: 'Actions',
        icon: PhosphorIconsRegular.palette,
        iconColor: OmniIconColors.purple,
        onSelect: () => widget.onExecuteAction('toggle_theme'),
      ),
      CommandPaletteItem(
        title: 'Auto-Buy OTP & Verification Hub',
        subtitle: 'Manage SMSOTPs balances, phone orders, and automated checkpoint solving',
        category: 'Actions',
        icon: PhosphorIconsRegular.shieldCheck,
        iconColor: OmniIconColors.mintGreen,
        badge: 'SMS OTP',
        badgeColor: OmniIconColors.mintGreen,
        onSelect: () => widget.onNavigate(AppNavRoutes.smsVerification),
      ),
      CommandPaletteItem(
        title: 'Precision Auto Clicker Studio',
        subtitle: 'Toggle native ctypes mouse clicker with human anti-detection jitter (F4)',
        category: 'Actions',
        icon: PhosphorIconsRegular.cursorClick,
        iconColor: OmniIconColors.amber,
        badge: 'F4',
        badgeColor: OmniIconColors.amber,
        onSelect: () => widget.onNavigate(AppNavRoutes.autoClicker),
      ),
      CommandPaletteItem(
        title: 'Automated Facebook Account Creator',
        subtitle: 'Auto-create FB accounts with localized identities and SMSOTPs numbers',
        category: 'Actions',
        icon: PhosphorIconsRegular.userCirclePlus,
        iconColor: OmniIconColors.skyBlue,
        badge: 'CREATOR',
        badgeColor: OmniIconColors.skyBlue,
        onSelect: () => widget.onNavigate(AppNavRoutes.fbIdCreator),
      ),
      CommandPaletteItem(
        title: 'Instant Marketplace Listing Renew',
        subtitle: 'Immediately trigger batch renewal on ready accounts (F2)',
        category: 'Actions',
        icon: PhosphorIconsRegular.arrowsClockwise,
        iconColor: OmniIconColors.mintGreen,
        badge: 'F2',
        badgeColor: OmniIconColors.mintGreen,
        onSelect: () => widget.onExecuteAction('instant_renew'),
      ),
      CommandPaletteItem(
        title: 'System Self-Heal & Cache Cleanup',
        subtitle: 'Verify storage integrity, clean stale locks, and optimize caches',
        category: 'Actions',
        icon: PhosphorIconsRegular.firstAidKit,
        iconColor: OmniIconColors.mintGreen,
        badge: 'HEAL',
        badgeColor: OmniIconColors.mintGreen,
        onSelect: () => widget.onExecuteAction('self_heal'),
      ),
      CommandPaletteItem(
        title: 'Keyboard Shortcuts Cheatsheet',
        subtitle: 'View all system navigation and automation hotkeys',
        category: 'Actions',
        icon: PhosphorIconsRegular.keyboard,
        iconColor: OmniIconColors.neutralGray,
        onSelect: () => widget.onExecuteAction('show_shortcuts'),
      ),
      CommandPaletteItem(
        title: 'Open Official Website',
        subtitle: 'Visit official product web portal: lasharyfbmarketsuite.pages.dev',
        category: 'Actions',
        icon: PhosphorIconsRegular.globe,
        iconColor: OmniIconColors.teal,
        onSelect: () => UrlLauncherService.openBrowser(AppStrings.officialWebsiteUrl),
      ),
      CommandPaletteItem(
        title: 'Open Developer Website',
        subtitle: 'Visit Lashary Softwares official developer website: lasharysoftwares.online',
        category: 'Actions',
        icon: PhosphorIconsRegular.buildings,
        iconColor: OmniIconColors.purple,
        onSelect: () => UrlLauncherService.openBrowser(AppStrings.developerWebsiteUrl),
      ),
    ]);

    // 2. Accounts (Filtered fleet records + 1-click Browser Launch & Session Sync)
    for (final acc in widget.snapshot.accounts) {
      final displayLabel = acc.name.isNotEmpty ? acc.name : acc.id;
      items.add(
        CommandPaletteItem(
          title: displayLabel,
          subtitle: 'Group: ${acc.group} • Proxy: ${acc.proxy.isNotEmpty ? acc.proxyType : "Direct"} • Status: ${acc.status}',
          category: 'Accounts',
          icon: PhosphorIconsRegular.userCircle,
          iconColor: acc.ready ? OmniIconColors.mintGreen : (acc.blocked ? OmniIconColors.dangerRed : OmniIconColors.amber),
          badge: acc.portOpen ? 'PORT WARM' : (acc.ready ? 'Ready' : (acc.blocked ? 'Blocked' : 'Pending')),
          badgeColor: acc.portOpen ? OmniIconColors.mintGreen : (acc.ready ? OmniIconColors.mintGreen : (acc.blocked ? OmniIconColors.dangerRed : OmniIconColors.amber)),
          onSelect: () => widget.onNavigate(AppNavRoutes.accounts),
        ),
      );
      items.add(
        CommandPaletteItem(
          title: 'Launch Browser Profile: $displayLabel',
          subtitle: 'Group: ${acc.group} • ${acc.portOpen ? "CDP Port Warm (0ms)" : "Isolated Profile"} • Proxy: ${acc.proxy.isNotEmpty ? acc.proxyType : "Direct"}',
          category: 'Accounts',
          icon: PhosphorIconsRegular.globe,
          iconColor: acc.ready ? OmniIconColors.mintGreen : OmniIconColors.brandOrange,
          badge: acc.portOpen ? 'PORT WARM' : 'OPEN',
          badgeColor: acc.portOpen ? OmniIconColors.mintGreen : OmniIconColors.brandOrange,
          onSelect: () => widget.onExecuteAction('open_account:${acc.id}'),
        ),
      );
      items.add(
        CommandPaletteItem(
          title: 'Sync Session Cookies: $displayLabel',
          subtitle: 'Inject saved cookies & verify Marketplace session for $displayLabel',
          category: 'Accounts',
          icon: PhosphorIconsRegular.arrowsClockwise,
          iconColor: OmniIconColors.skyBlue,
          badge: 'SYNC',
          badgeColor: OmniIconColors.skyBlue,
          onSelect: () => widget.onExecuteAction('sync_account:${acc.id}'),
        ),
      );
    }

    // 3. Listing Groups & Inventory
    for (final grp in widget.snapshot.listingWorkspace.groups) {
      items.add(
        CommandPaletteItem(
          title: grp.name,
          subtitle: 'Mode: ${grp.mode} • Listings: ${grp.listingCount}',
          category: 'Listing Groups',
          icon: PhosphorIconsRegular.package,
          iconColor: OmniIconColors.mintGreen,
          badge: grp.mode.toUpperCase(),
          badgeColor: OmniIconColors.brandOrange,
          onSelect: () => widget.onNavigate(AppNavRoutes.itemListings),
        ),
      );
    }

    // 4. Workspaces & Navigation (Clean labels, exact Phosphor icons)
    final pages = [
      (AppNavRoutes.dashboard, 'Dashboard', 'Real-time automation KPIs & system status', PhosphorIconsRegular.squaresFour, OmniIconColors.brandOrange),
      (AppNavRoutes.accounts, 'Facebook Accounts', 'Manage profile containers, proxies & cookies', PhosphorIconsRegular.users, OmniIconColors.skyBlue),
      (AppNavRoutes.itemListings, 'Item Listings', 'Create & automate marketplace listing batches', PhosphorIconsRegular.bag, OmniIconColors.amber),
      (AppNavRoutes.vehicleListings, 'Vehicle Listings', 'Automate vehicles & auto inventory', PhosphorIconsRegular.carProfile, OmniIconColors.teal),
      (AppNavRoutes.propertyListings, 'Property Rentals', 'Automate houses, apartments & rentals', PhosphorIconsRegular.buildings, OmniIconColors.purple),
      (AppNavRoutes.inventory, 'Inventory & Catalogs', 'Manage product templates & image folders', PhosphorIconsRegular.package, OmniIconColors.mintGreen),
      (AppNavRoutes.campaigns, 'Campaigns & Schedules', 'Orchestrate timed posting campaigns', PhosphorIconsRegular.megaphoneSimple, OmniIconColors.coral),
      (AppNavRoutes.fbIdCreator, 'FB ID Creator Studio', 'Auto-create FB accounts with SMS numbers', PhosphorIconsRegular.userCirclePlus, OmniIconColors.skyBlue),
      (AppNavRoutes.autoClicker, 'Precision Auto Clicker', 'Windows mouse clicker with human jitter (F4)', PhosphorIconsRegular.cursorClick, OmniIconColors.amber),
      (AppNavRoutes.smsVerification, 'SMS & OTP Verification Hub', 'SMSOTPs balance, number orders & solver', PhosphorIconsRegular.shieldCheck, OmniIconColors.mintGreen),
      (AppNavRoutes.likeAndComment, 'Group Engagement', 'Automate Facebook group engagement & comments', PhosphorIconsRegular.thumbsUp, OmniIconColors.pink),
      (AppNavRoutes.scrapeData, 'Market Scraper', 'Scrape pricing & listing intelligence', PhosphorIconsRegular.database, OmniIconColors.skyBlue),
      (AppNavRoutes.idWarmup, 'Account Warm-Up', 'Anti-ban feed browsing & warmup engine', PhosphorIconsRegular.fire, OmniIconColors.amber),
      (AppNavRoutes.autoReply, 'AI Auto-Reply & CRM', 'AI customer support, lead capture & voice notes', PhosphorIconsRegular.robot, OmniIconColors.purple),
      (AppNavRoutes.ultraAiTools, 'Ultra AI Tools', 'Image variations, duplicates, spintax & fonts', PhosphorIconsRegular.sparkle, OmniIconColors.purple),
      (AppNavRoutes.jobHistory, 'Job History', 'Recent background executions & logs', PhosphorIconsRegular.clockCounterClockwise, OmniIconColors.skyBlue),
      (AppNavRoutes.analytics, 'Analytics & Telemetry', 'Conversion metrics & 30-day performance', PhosphorIconsRegular.chartLineUp, OmniIconColors.skyBlue),
      (AppNavRoutes.logs, 'Diagnostic Logs', 'Support diagnostic logs & crash reports', PhosphorIconsRegular.terminal, OmniIconColors.teal),
      (AppNavRoutes.diagnostics, 'Diagnostics & Health', 'Inspect backend subsystem health & tests', PhosphorIconsRegular.firstAidKit, OmniIconColors.mintGreen),
      (AppNavRoutes.maintenance, 'Maintenance & Cleanup', 'Optimize storage & purge temporary files', PhosphorIconsRegular.broom, OmniIconColors.coral),
      (AppNavRoutes.help, 'Help & Support', 'Documentation & user guide resources', PhosphorIconsRegular.headset, OmniIconColors.skyBlue),
      (AppNavRoutes.settings, 'Settings & API Keys', 'Configure Gemini AI, voice & timeouts', PhosphorIconsRegular.gear, OmniIconColors.neutralGray),
      (AppNavRoutes.payPerCall, 'Pay-Per-Call OS', 'High-payout calls, group posting & ghosting radar', PhosphorIconsRegular.phoneCall, OmniIconColors.mintGreen),
      (AppNavRoutes.groupSuite, 'Facebook Group Suite', 'Auto group joining, 4h post bump & client radar', PhosphorIconsRegular.users, OmniIconColors.purple),
      (AppNavRoutes.aiVideoStudio, 'AI Video Studio', 'Veo 3 prompt generator, neural voiceover & 1-click video poster', PhosphorIconsRegular.playCircle, OmniIconColors.coral),
    ];

    for (final (idx, name, desc, icon, iconColor) in pages) {
      items.add(
        CommandPaletteItem(
          title: name,
          subtitle: desc,
          category: 'Navigation',
          icon: icon,
          iconColor: iconColor,
          onSelect: () => widget.onNavigate(idx),
        ),
      );
    }

    return items;
  }

  List<CommandPaletteItem> _filteredItems() {
    if (_query.isEmpty) return _allItems;
    return _allItems.where((it) {
      final t = it.title.toLowerCase();
      final s = it.subtitle.toLowerCase();
      final c = it.category.toLowerCase();
      return t.contains(_query) || s.contains(_query) || c.contains(_query);
    }).toList();
  }

  void _handleKey(KeyEvent event) {
    if (event is! KeyDownEvent) return;
    final items = _filteredItems();
    if (items.isEmpty) return;

    if (event.logicalKey == LogicalKeyboardKey.arrowDown) {
      setState(() {
        _selectedIndex = (_selectedIndex + 1) % items.length;
      });
      _scrollToIndex(_selectedIndex);
    } else if (event.logicalKey == LogicalKeyboardKey.arrowUp) {
      setState(() {
        _selectedIndex = (_selectedIndex - 1 + items.length) % items.length;
      });
      _scrollToIndex(_selectedIndex);
    } else if (event.logicalKey == LogicalKeyboardKey.enter) {
      if (_selectedIndex >= 0 && _selectedIndex < items.length) {
        Navigator.pop(context);
        items[_selectedIndex].onSelect();
      }
    }
  }

  void _scrollToIndex(int index) {
    if (!_scrollController.hasClients) return;
    const itemHeight = 52.0;
    final target = index * itemHeight;
    _scrollController.animateTo(
      target.clamp(0.0, _scrollController.position.maxScrollExtent),
      duration: const Duration(milliseconds: 80),
      curve: Curves.easeOut,
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final items = _filteredItems();

    // Solid flat surface tokens - STRICT ZERO GRADIENTS
    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final selectedRowBg = isLight ? const Color(0xFFF1F5F9) : const Color(0xFF20242B);
    final selectedBorder = isLight ? const Color(0xFFCBD5E1) : const Color(0xFF363B45);

    return KeyboardListener(
      focusNode: _keyFocusNode,
      onKeyEvent: _handleKey,
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 620, maxHeight: 540),
          child: Material(
            color: Colors.transparent,
            child: Container(
              decoration: BoxDecoration(
                color: surfaceColor,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: borderColor, width: 1.0),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.35),
                    blurRadius: 28,
                    offset: const Offset(0, 12),
                  ),
                ],
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  // Search Header
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
                    child: Row(
                      children: [
                        PhosphorIcon(
                          PhosphorIconsRegular.magnifyingGlass,
                          size: OmniIconSize.palette,
                          color: OmniIconColors.brandOrange,
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: TextField(
                            controller: _searchCtrl,
                            focusNode: _focusNode,
                            autofocus: true,
                            style: TextStyle(
                              fontSize: 14,
                              fontWeight: FontWeight.w600,
                              color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                            ),
                            decoration: InputDecoration(
                              hintText: 'Type a command, account, group, or page…',
                              hintStyle: TextStyle(
                                fontSize: 13,
                                color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                              ),
                              border: InputBorder.none,
                              isDense: true,
                              contentPadding: EdgeInsets.zero,
                            ),
                          ),
                        ),
                        if (_searchCtrl.text.isNotEmpty) ...[
                          IconButton(
                            icon: PhosphorIcon(PhosphorIconsRegular.x, size: 14),
                            visualDensity: VisualDensity.compact,
                            splashRadius: 16,
                            onPressed: () => _searchCtrl.clear(),
                          ),
                          const SizedBox(width: 6),
                        ],
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                          decoration: BoxDecoration(
                            color: isLight ? const Color(0xFFE2E8F0) : const Color(0xFF292E36),
                            borderRadius: BorderRadius.circular(5),
                            border: Border.all(color: borderColor, width: 0.8),
                          ),
                          child: Text(
                            'ESC',
                            style: TextStyle(
                              fontSize: 10,
                              fontWeight: FontWeight.w700,
                              color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  Divider(height: 1, thickness: 1, color: borderColor),

                  // Results List
                  Expanded(
                    child: items.isEmpty
                        ? OmniEmptyState(
                            icon: PhosphorIconsRegular.magnifyingGlass,
                            iconColor: OmniIconColors.neutralGray,
                            title: 'No commands found',
                            subtitle: 'No commands, pages, or accounts match "$_query".',
                          )
                        : ListView.builder(
                            controller: _scrollController,
                            padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 8),
                            itemCount: items.length,
                            itemBuilder: (context, idx) {
                              final item = items[idx];
                              final isSelected = idx == _selectedIndex;
                              final iconColor = item.iconColor ?? OmniIconColors.brandOrange;

                              return InkWell(
                                onTap: () {
                                  Navigator.pop(context);
                                  item.onSelect();
                                },
                                borderRadius: BorderRadius.circular(8),
                                child: Container(
                                  constraints: const BoxConstraints(minHeight: 48),
                                  margin: const EdgeInsets.symmetric(vertical: 1.5),
                                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                                  decoration: BoxDecoration(
                                    color: isSelected ? selectedRowBg : Colors.transparent,
                                    borderRadius: BorderRadius.circular(8),
                                    border: isSelected
                                        ? Border.all(color: selectedBorder, width: 1.0)
                                        : null,
                                  ),
                                  child: Row(
                                    children: [
                                      // Indicator bar on selected item
                                      Container(
                                        width: 3,
                                        height: 24,
                                        margin: const EdgeInsets.only(right: 10),
                                        decoration: BoxDecoration(
                                          color: isSelected ? OmniIconColors.brandOrange : Colors.transparent,
                                          borderRadius: BorderRadius.circular(2),
                                        ),
                                      ),
                                      // Colorful Solid Icon Container
                                      Container(
                                        width: 32,
                                        height: 32,
                                        decoration: BoxDecoration(
                                          color: iconColor.withValues(alpha: 0.12),
                                          borderRadius: BorderRadius.circular(7),
                                          border: Border.all(
                                            color: iconColor.withValues(alpha: 0.28),
                                            width: 1.0,
                                          ),
                                        ),
                                        child: Center(
                                          child: PhosphorIcon(
                                            item.icon,
                                            size: 17,
                                            color: iconColor,
                                          ),
                                        ),
                                      ),
                                      const SizedBox(width: 12),
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          mainAxisAlignment: MainAxisAlignment.center,
                                          children: [
                                            Text(
                                              item.title,
                                              maxLines: 1,
                                              overflow: TextOverflow.ellipsis,
                                              style: TextStyle(
                                                fontSize: 13,
                                                fontWeight: isSelected ? FontWeight.w700 : FontWeight.w600,
                                                color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                                              ),
                                            ),
                                            const SizedBox(height: 1.5),
                                            Text(
                                              item.subtitle,
                                              maxLines: 1,
                                              overflow: TextOverflow.ellipsis,
                                              style: TextStyle(
                                                fontSize: 11,
                                                color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                                              ),
                                            ),
                                          ],
                                        ),
                                      ),
                                      if (item.badge != null) ...[
                                        const SizedBox(width: 8),
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                          decoration: BoxDecoration(
                                            color: (item.badgeColor ?? OmniIconColors.brandOrange).withValues(alpha: 0.14),
                                            borderRadius: BorderRadius.circular(5),
                                            border: Border.all(
                                              color: (item.badgeColor ?? OmniIconColors.brandOrange).withValues(alpha: 0.35),
                                              width: 0.8,
                                            ),
                                          ),
                                          child: Text(
                                            item.badge!,
                                            style: TextStyle(
                                              fontSize: 9.5,
                                              fontWeight: FontWeight.w700,
                                              color: item.badgeColor ?? OmniIconColors.brandOrange,
                                            ),
                                          ),
                                        ),
                                      ],
                                      const SizedBox(width: 10),
                                      Text(
                                        item.category,
                                        style: TextStyle(
                                          fontSize: 10,
                                          fontWeight: FontWeight.w500,
                                          color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
                  ),

                  // Footer Shortcuts Bar
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    decoration: BoxDecoration(
                      color: isLight ? const Color(0xFFF8FAFC) : const Color(0xFF16191F),
                      borderRadius: const BorderRadius.vertical(bottom: Radius.circular(16)),
                      border: Border(top: BorderSide(color: borderColor, width: 1.0)),
                    ),
                    child: Row(
                      children: [
                        Text(
                          'Navigate',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w600,
                            color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                          ),
                        ),
                        const SizedBox(width: 4),
                        _buildKeyPill('↑', isLight, borderColor),
                        const SizedBox(width: 2),
                        _buildKeyPill('↓', isLight, borderColor),
                        const SizedBox(width: 14),
                        Text(
                          'Execute',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w600,
                            color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                          ),
                        ),
                        const SizedBox(width: 4),
                        _buildKeyPill('↵ Enter', isLight, borderColor),
                        const Spacer(),
                        Text(
                          'Close',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w600,
                            color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                          ),
                        ),
                        const SizedBox(width: 4),
                        _buildKeyPill('Esc', isLight, borderColor),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  static Widget _buildKeyPill(String label, bool isLight, Color borderColor) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1.5),
        decoration: BoxDecoration(
          color: isLight ? const Color(0xFFE2E8F0) : const Color(0xFF292E36),
          borderRadius: BorderRadius.circular(4),
          border: Border.all(color: borderColor, width: 0.8),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 9.5,
            fontWeight: FontWeight.w700,
            color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
          ),
        ),
      );
}

void showKeyboardShortcutsModal(BuildContext context) {
  final isLight = Theme.of(context).brightness == Brightness.light;
  final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
  final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
  final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;

  showDialog<void>(
    context: context,
    builder: (dialogCtx) => AlertDialog(
      backgroundColor: surfaceColor,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: borderColor),
      ),
      titlePadding: const EdgeInsets.fromLTRB(24, 20, 24, 12),
      contentPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 8),
      actionsPadding: const EdgeInsets.fromLTRB(24, 12, 24, 20),
      title: Row(
        children: [
          PhosphorIcon(
            PhosphorIconsRegular.keyboard,
            color: OmniIconColors.brandOrange,
            size: 24,
          ),
          const SizedBox(width: 10),
          Text(
            'Keyboard Shortcuts Cheatsheet',
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w800,
              color: textColor,
            ),
          ),
        ],
      ),
      content: SizedBox(
        width: 480,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            _buildShortcutRow('Ctrl + K / Cmd + K', 'Open Command Palette (Global Search)', isLight, borderColor),
            _buildShortcutRow('F2', 'Trigger Instant Marketplace Renew', isLight, borderColor),
            _buildShortcutRow('F4', 'Toggle Precision Auto Clicker Studio', isLight, borderColor),
            _buildShortcutRow('Ctrl + D', 'Navigate to Dashboard', isLight, borderColor),
            _buildShortcutRow('Ctrl + B', 'Toggle Sidebar Collapse', isLight, borderColor),
            _buildShortcutRow('Ctrl + Shift + T', 'Toggle Theme Mode', isLight, borderColor),
            _buildShortcutRow('Shift + ?', 'Show Keyboard Shortcuts Cheatsheet', isLight, borderColor),
            _buildShortcutRow('Esc', 'Emergency Stop (When Running) / Dismiss Overlays', isLight, borderColor),
          ],
        ),
      ),
      actions: [
        FilledButton(
          onPressed: () => Navigator.pop(dialogCtx),
          style: FilledButton.styleFrom(
            backgroundColor: OmniIconColors.brandOrange,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
          ),
          child: const Text('Got it'),
        ),
      ],
    ),
  );
}

Widget _buildShortcutRow(String keyCombination, String description, bool isLight, Color borderColor) {
  return Padding(
    padding: const EdgeInsets.symmetric(vertical: 6),
    child: Row(
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
          decoration: BoxDecoration(
            color: isLight ? const Color(0xFFE2E8F0) : const Color(0xFF292E36),
            borderRadius: BorderRadius.circular(6),
            border: Border.all(color: borderColor, width: 0.8),
          ),
          child: Text(
            keyCombination,
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w700,
              fontFamily: 'monospace',
              color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
            ),
          ),
        ),
        const SizedBox(width: 14),
        Expanded(
          child: Text(
            description,
            style: TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w500,
              color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
            ),
          ),
        ),
      ],
    ),
  );
}
