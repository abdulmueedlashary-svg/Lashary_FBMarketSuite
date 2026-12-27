part of 'lashary_app.dart';

class AppShell extends StatefulWidget {
  const AppShell({super.key, required this.controller});
  final AppController controller;
  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  String _getCategoryForIndex(int index) {
    if (index < 0 || index >= _navigation.length) return 'MAIN';
    for (int i = index; i >= 0; i--) {
      if (_navigation[i].section.isNotEmpty) {
        return _navigation[i].section;
      }
    }
    return 'MAIN';
  }

  int selected = 0;
  bool _sidebarExpanded = true;
  bool _userManuallyToggledSidebar = false;
  bool _lastAutomationRunning = false;
  String _lastCompletedRunId = '';
  @override
  void initState() {
    super.initState();
    _lastAutomationRunning =
        widget.controller.snapshot?.dashboard.automation.running ?? false;
    widget.controller.addListener(_handleAutomationStateChange);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _checkEulaRequirement();
    });
  }

  bool _eulaChecked = false;
  void _checkEulaRequirement() {
    if (_eulaChecked) return;
    final settings = widget.controller.snapshot?.settings;
    if (settings != null && settings['eula_accepted'] == false) {
      _eulaChecked = true;
      LegalEulaModal.showIfRequired(
        context: context,
        eulaAccepted: false,
        onAccept: ({required bool telemetryOptIn}) async {
          await widget.controller.backend.saveEulaConsent(
            eulaAccepted: true,
            telemetryOptIn: telemetryOptIn,
          );
          await widget.controller.refresh();
        },
      );
    }
  }

  @override
  void dispose() {
    widget.controller.removeListener(_handleAutomationStateChange);
    super.dispose();
  }

  void _handleAutomationStateChange() {
    final auto = widget.controller.snapshot?.dashboard.automation;
    if (auto == null) return;
    if (_lastAutomationRunning && !auto.running) {
      final runId = auto.runId;
      if (runId.isNotEmpty && runId != _lastCompletedRunId) {
        _lastCompletedRunId = runId;
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (!mounted) return;
          AutomationCompletionDialog.show(
            context,
            automation: auto,
            onViewJobs: () {
              final jobIdx = _navigation.indexWhere(
                (n) => n.label == 'Job History',
              );
              if (jobIdx != -1) {
                setState(() => selected = jobIdx);
              }
            },
          );
        });
      }
    }
    _lastAutomationRunning = auto.running;
  }

  void _openCommandPalette(BuildContext context, AppController controller) {
    if (controller.snapshot == null) return;
    CommandPaletteDialog.show(
      context,
      snapshot: controller.snapshot!,
      onNavigate: (idx) {
        setState(() => selected = idx);
        controller.backend.logSemanticAction(
          'Opened ${_navigation[idx].label}',
          category: 'navigation',
        );
      },
      onExecuteAction: (action) =>
          _dispatchCommandPaletteAction(context, controller, action),
    );
  }

  Future<void> _triggerInstantRenew(
    BuildContext context,
    AppController controller,
  ) async {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('[F2] Triggering Instant Marketplace Listing Renew...'),
        duration: Duration(seconds: 2),
      ),
    );
    try {
      final res = await controller.backend.triggerInstantRenew();
      if (context.mounted) {
        final ok = res['ok'] == true;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              ok
                  ? 'Instant Renew job started for ready accounts!'
                  : 'Renew failed: ${res['message']}',
            ),
            backgroundColor: ok ? Colors.green : Colors.orange,
          ),
        );
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error triggering renew: $e'),
            backgroundColor: Colors.red,
          ),
        );
      }
    }
  }

  Future<void> _toggleAutoClickerShortcut(
    BuildContext context,
    AppController controller,
  ) async {
    try {
      final res = await controller.backend.toggleAutoClicker();
      if (context.mounted) {
        final active = res['status']?['active'] == true;
        ScaffoldMessenger.of(context).hideCurrentSnackBar();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              active ? '[F4] Auto Clicker Active' : '[F4] Auto Clicker Stopped',
            ),
            backgroundColor: active ? Colors.green : const Color(0xFF1E293B),
            duration: const Duration(seconds: 2),
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Could not toggle Auto Clicker: $e'),
            backgroundColor: AppColors.danger,
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: widget.controller,
    builder: (context, _) {
      final controller = widget.controller;
      return CallbackShortcuts(
        bindings: {
          const SingleActivator(LogicalKeyboardKey.escape): () {
            final auto = controller.snapshot?.dashboard.automation;
            if (auto != null && auto.running) {
              _showEmergencyStopConfirm(context, controller);
            }
          },
          const SingleActivator(LogicalKeyboardKey.f2): () =>
              _triggerInstantRenew(context, controller),
          const SingleActivator(LogicalKeyboardKey.f4): () =>
              _toggleAutoClickerShortcut(context, controller),
          const SingleActivator(LogicalKeyboardKey.keyK, control: true): () =>
              _openCommandPalette(context, controller),
          const SingleActivator(LogicalKeyboardKey.keyK, meta: true): () =>
              _openCommandPalette(context, controller),
          const SingleActivator(LogicalKeyboardKey.slash, shift: true): () =>
              showKeyboardShortcutsModal(context),
          const SingleActivator(LogicalKeyboardKey.keyD, control: true): () {
            setState(() => selected = 0);
          },
          const SingleActivator(LogicalKeyboardKey.keyT, control: true, shift: true): () =>
              controller.toggleTheme(),
          const SingleActivator(LogicalKeyboardKey.keyB, control: true): () {
            setState(() {
              _userManuallyToggledSidebar = true;
              _sidebarExpanded = !_sidebarExpanded;
            });
          },
        },
        child: Focus(
          autofocus: true,
          child: Scaffold(
            body: AmbientBackground(
              themeMode: controller.themeMode,
              child: LayoutBuilder(
                builder: (context, constraints) {
                  final isCompact = constraints.maxWidth < 1150;
                  final effectiveExpanded = _userManuallyToggledSidebar
                      ? _sidebarExpanded
                      : (!isCompact);
                  return Row(
                    children: [
                      _Sidebar(
                        expanded: effectiveExpanded,
                        selected: selected,
                        onToggleExpanded: () {
                          setState(() {
                            _userManuallyToggledSidebar = true;
                            _sidebarExpanded = !effectiveExpanded;
                          });
                        },
                        onSelected: (value) {
                          setState(() => selected = value);
                          controller.backend.logSemanticAction(
                            'Opened ${_navigation[value].label}',
                            category: 'navigation',
                          );
                        },
                      ),
                      Expanded(
                        child: Column(
                          children: [
                            _TopBar(
                              category: _getCategoryForIndex(selected),
                              controller: controller,
                              selectedItem: _navigation[selected],
                              onRefresh: controller.refresh,
                              onNavigate: (idx) {
                                setState(() => selected = idx);
                                controller.backend.logSemanticAction(
                                  'Opened ${_navigation[idx].label}',
                                  category: 'navigation',
                                );
                              },
                            ),
                            if (controller.snapshot?.broadcast != null &&
                                (controller.snapshot!.broadcast?.active ??
                                    false))
                              _BroadcastBanner(
                                broadcast: controller.snapshot!.broadcast!,
                              ),
                            Expanded(
                              child: _Content(
                                controller: controller,
                                selected: selected,
                                onNavigate: (idx) {
                                  setState(() => selected = idx);
                                  controller.backend.logSemanticAction(
                                    'Opened ${_navigation[idx].label}',
                                    category: 'navigation',
                                  );
                                },
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  );
                },
              ),
            ),
          ),
        ),
      );
    },
  );
}

class _BroadcastBanner extends StatefulWidget {
  const _BroadcastBanner({required this.broadcast});
  final BroadcastData broadcast;
  @override
  State<_BroadcastBanner> createState() => _BroadcastBannerState();
}

class _BroadcastBannerState extends State<_BroadcastBanner> {
  bool _dismissed = false;
  @override
  Widget build(BuildContext context) {
    if (_dismissed && !widget.broadcast.mandatory) {
      return const SizedBox.shrink();
    }
    Color accentColor;
    IconData icon;
    switch (widget.broadcast.type.toLowerCase()) {
      case 'maintenance':
        accentColor = const Color(0xFFF59E0B);
        icon = Icons.build_circle_rounded;
        break;
      case 'alert':
        accentColor = const Color(0xFFFB7185);
        icon = Icons.warning_rounded;
        break;
      case 'news':
        accentColor = const Color(0xFF06B6D4);
        icon = Icons.campaign_rounded;
        break;
      case 'update':
      default:
        accentColor = AppColors.accent;
        icon = Icons.system_update_rounded;
        break;
    }
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
      decoration: BoxDecoration(
        color: isLight
            ? Colors.white.withValues(alpha: 0.96)
            : const Color(0xFF0F172A).withValues(alpha: 0.95),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: accentColor.withValues(alpha: 0.35)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: isLight ? 0.08 : 0.2),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Row(
        children: [
          Icon(icon, color: accentColor, size: 22),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Row(
                  children: [
                    Text(
                      widget.broadcast.title,
                      style: TextStyle(
                        color: isLight ? OmniSellerLightTokens.text : Colors.white,
                        fontSize: 13,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    if (widget.broadcast.targetVersion.isNotEmpty) ...[
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 1,
                        ),
                        decoration: BoxDecoration(
                          color: accentColor.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          'v${widget.broadcast.targetVersion}',
                          style: TextStyle(
                            color: accentColor,
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  widget.broadcast.message,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    color: isLight
                        ? OmniSellerLightTokens.textSecondary
                        : const Color(0xFF94A3B8),
                    fontSize: 12,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 12),
          if (widget.broadcast.downloadUrl.isNotEmpty)
            ElevatedButton.icon(
              onPressed: () =>
                  UrlLauncherService.openUrl(widget.broadcast.downloadUrl),
              icon: const Icon(Icons.open_in_new, size: 14),
              label: Text(
                widget.broadcast.type == 'update' ? 'Download' : 'View Link',
                style: const TextStyle(fontSize: 12),
              ),
              style: ElevatedButton.styleFrom(
                backgroundColor: accentColor,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 8,
                ),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(6),
                ),
              ),
            ),
          if (!widget.broadcast.mandatory) ...[
            const SizedBox(width: 8),
            IconButton(
              icon: const Icon(Icons.close, size: 16, color: Color(0xFF64748B)),
              tooltip: 'Dismiss',
              onPressed: () => setState(() => _dismissed = true),
            ),
          ],
        ],
      ),
    );
  }
}

void _dispatchCommandPaletteAction(
  BuildContext context,
  AppController controller,
  String action,
) {
  if (action == 'stop') {
    controller.stopAutomation();
  } else if (action == 'start') {
    controller.startAutomation();
  } else if (action == 'toggle_theme') {
    controller.toggleTheme();
  } else if (action == 'show_shortcuts') {
    showKeyboardShortcutsModal(context);
  } else if (action == 'sms_settings') {
    if (controller.backend is BackendService) {
      SmsVerificationSettingsDialog.show(
        context,
        controller.backend as BackendService,
      );
    }
  } else if (action == 'instant_renew') {
    unawaited(_triggerInstantRenewAction(context, controller));
  } else if (action == 'self_heal') {
    controller.selfHealSystem();
  } else if (action == 'ping_all_proxies') {
    final proxies = (controller.snapshot?.accounts ?? const [])
        .map((a) => a.proxy.trim())
        .where((p) => p.isNotEmpty)
        .toList();
    if (proxies.isEmpty) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('No saved account proxies to ping.')),
        );
      }
      return;
    }
    unawaited(
      controller.backend.testProxiesList(proxies).then((res) {
        if (!context.mounted) return;
        final list = res['results'] as List? ?? const [];
        final healthy = list
            .where((item) => item is Map && item['is_working'] == true)
            .length;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Proxy check finished: $healthy/${proxies.length} working.'),
          ),
        );
      }).catchError((Object e) {
        if (!context.mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Proxy test failed: $e'),
            backgroundColor: AppColors.danger,
          ),
        );
      }),
    );
  } else if (action == 'import_accounts') {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Opened Accounts — click "Bulk Import" in the top bar to paste CSV or JSON accounts.'),
        ),
      );
    }
  } else if (action == 'export_accounts') {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Opened Accounts — click "Bulk Export" in the top bar to export account records.'),
        ),
      );
    }
  } else if (action.startsWith('open_account:')) {
    final accId = action.substring('open_account:'.length);
    if (accId.isNotEmpty) {
      controller.openAccount(accId);
    }
  } else if (action.startsWith('sync_account:')) {
    final accId = action.substring('sync_account:'.length);
    if (accId.isNotEmpty) {
      controller.applyAccountSession(accId);
    }
  }
}

Future<void> _triggerInstantRenewAction(
  BuildContext context,
  AppController controller,
) async {
  if (context.mounted) {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('[F2] Triggering Instant Marketplace Listing Renew...'),
        duration: Duration(seconds: 2),
      ),
    );
  }
  try {
    final res = await controller.backend.triggerInstantRenew();
    if (context.mounted) {
      final ok = res['ok'] == true;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            ok
                ? 'Instant Renew job started for ready accounts!'
                : 'Renew failed: ${res['message']}',
          ),
          backgroundColor: ok ? Colors.green : Colors.orange,
        ),
      );
    }
  } catch (e) {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Error triggering renew: $e'),
          backgroundColor: Colors.red,
        ),
      );
    }
  }
}
