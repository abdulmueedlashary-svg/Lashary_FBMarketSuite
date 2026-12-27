part of 'lashary_app.dart';

class _Content extends StatefulWidget {
  const _Content({
    required this.controller,
    required this.selected,
    required this.onNavigate,
  });
  final AppController controller;
  final int selected;
  final ValueChanged<int> onNavigate;
  @override
  State<_Content> createState() => _ContentState();
}

class _ContentState extends State<_Content> {
  final Set<int> _loadedTabs = <int>{};
  @override
  void initState() {
    super.initState();
    _loadedTabs.add(widget.selected.clamp(0, _navigation.length - 1));
  }

  @override
  void didUpdateWidget(_Content oldWidget) {
    super.didUpdateWidget(oldWidget);
    _loadedTabs.add(widget.selected.clamp(0, _navigation.length - 1));
  }

  Widget _buildPageForIndex(
    int index,
    AppSnapshot snapshot,
    AppController controller,
    ValueChanged<int> onNavigate,
  ) {
    return switch (index) {
      AppNavRoutes.dashboard => DashboardPage(
        snapshot: snapshot,
        onNavigate: onNavigate,
        automationListenable: controller.automationNotifier,
      ),
      AppNavRoutes.accounts => AccountsPage(
        accounts: snapshot.accounts,
        groups: snapshot.accountGroups,
        busy: controller.commandBusy,
        message: controller.commandMessage,
        backend: controller.backend,
        onRefresh: controller.refresh,
        onSave: controller.saveAccount,
        onDelete: controller.deleteAccount,
        onOpenAccount: controller.openAccount,
        onApplySession: controller.applyAccountSession,
        onCreateGroup: controller.createAccountGroup,
        onDuplicateAccount: controller.duplicateAccount,
        onTestProxy: controller.backend.testAccountProxy,
        onNavigate: onNavigate,
      ),
      AppNavRoutes.itemListings => ItemListingsPage(
        workspace: snapshot.listingWorkspace,
        accounts: snapshot.accounts,
        automation: snapshot.dashboard.automation,
        automationListenable: controller.automationNotifier,
        system: snapshot.dashboard.system,
        busy: controller.commandBusy,
        commandMessage: controller.commandMessage,
        onSave: controller.saveListingGroup,
        onStart: controller.startAutomation,
        onValidate: controller.validateAutomation,
        onCommand: controller.automationCommand,
        onImproveWithAi: controller.improveListing,
        onBulkImproveAi: controller.bulkImproveListings,
        onShuffleImages: controller.shuffleImages,
        onGenerateTitle: controller.generateTitle,
        onGenerateDescription: controller.generateDescription,
        onGenerateTags: controller.generateTags,
        onGenerateImages: controller.generateListingImages,
        onGenerateScratch: controller.generateListingFromScratch,
        onGenerate20Variations: controller.generate20Variations,
        onFulfillAllFromFirst: controller.fulfillAllFromFirst,
        onGenerateTitles: controller.generateSeoTitles,
        onGenerateLocations: controller.generateAiLocations,
        onGenerateFullPreview: controller.generateFullListingPreview,
        backend: controller.backend,
      ),
      AppNavRoutes.vehicleListings => SpecializedListingsPage(
        kind: 'vehicle',
        accounts: snapshot.accounts,
        settings: snapshot.settings,
        busy: controller.commandBusy,
        message: controller.commandMessage,
        onRun: controller.runTool,
        onValidate: controller.validateAutomation,
      ),
      AppNavRoutes.propertyListings => SpecializedListingsPage(
        kind: 'property',
        accounts: snapshot.accounts,
        settings: snapshot.settings,
        busy: controller.commandBusy,
        message: controller.commandMessage,
        onRun: controller.runTool,
        onValidate: controller.validateAutomation,
      ),
      AppNavRoutes.inventory => InventoryPage(
        workspace: snapshot.listingWorkspace,
        busy: controller.commandBusy,
        commandMessage: controller.commandMessage,
        onSaveGroup: controller.saveListingGroup,
        onDeleteGroup: controller.deleteListingGroup,
      ),
      AppNavRoutes.campaigns => CampaignsPage(
        campaigns: snapshot.campaigns,
        schedules: snapshot.schedules,
        accounts: snapshot.accounts,
        listingGroups: snapshot.listingWorkspace.groups
            .map((g) => g.name)
            .toList(),
        busy: controller.commandBusy,
        message: controller.commandMessage,
        onSaveCampaign: controller.saveCampaign,
        onDeleteCampaign: controller.deleteCampaign,
        onRunCampaign: controller.runCampaign,
        onSaveSchedule: controller.saveSchedule,
        onDeleteSchedule: controller.deleteSchedule,
        onRunSchedule: controller.runSchedule,
        onValidate: controller.validateAutomation,
        backend: controller.backend,
      ),
      AppNavRoutes.fbIdCreator => FbIdCreationPage(
        backend: controller.backend,
        onNavigate: onNavigate,
      ),
      AppNavRoutes.autoClicker => AutoClickerPage(backend: controller.backend),
      AppNavRoutes.smsVerification => SmsVerificationPage(
        backend: controller.backend,
      ),
      AppNavRoutes.likeAndComment => EngagementPage(
        accounts: snapshot.accounts,
        busy: controller.commandBusy,
        onStart: controller.startAutomation,
        onGenerateComments: controller.generateComments,
      ),
      AppNavRoutes.scrapeData => ScrapeDataPage(
        accounts: snapshot.accounts,
        busy: controller.commandBusy,
        onStart: controller.startAutomation,
      ),
      AppNavRoutes.idWarmup => WarmupPage(
        accounts: snapshot.accounts,
        busy: controller.commandBusy || snapshot.dashboard.automation.running,
        onStart: controller.startAutomation,
        onCommand: controller.automationCommand,
        onGenerateComments: controller.backend.generateComments,
      ),
      AppNavRoutes.autoReply => AutoReplyPage(
        accounts: snapshot.accounts,
        busy: controller.commandBusy,
        message: controller.commandMessage,
        onLoadSnapshot: controller.loadAutoReplySnapshot,
        onStart: controller.startAutoReply,
        onStop: controller.stopAutoReply,
        onSaveSettings: controller.saveAutoReplySettings,
        onSaveProfile: controller.saveAccountBusinessProfile,
        onUpdateLead: controller.updateLead,
        onUpdateConversation: controller.updateConversation,
        onClearHistory: controller.clearAutoReplyHistory,
        onTestVoice: controller.backend.testAutoReplyVoice,
        onTestRentalVoice: controller.backend.testRentalVoice,
        onGetRentalVoiceScript: controller.backend.getRentalVoiceScript,
        onTestModel: controller.backend.testAutoReplyModel,
      ),
      AppNavRoutes.ultraAiTools => SellerToolsPage(
        busy: controller.commandBusy,
        backend: controller.backend,
        onGenerateImageVariations: controller.generateImageVariations,
        onScanDuplicateImages: controller.scanDuplicateImages,
        onSpinSpintax: controller.spinSpintax,
        onGenerateFancyFonts: controller.generateFancyFonts,
        onTestProxies: controller.testProxiesList,
        onScoreListing: controller.scoreListingContent,
        onGetFingerprint: controller.getFingerprint,
        onRotateFingerprint: controller.rotateFingerprint,
      ),
      AppNavRoutes.jobHistory => JobsPage(jobs: snapshot.jobs),
      AppNavRoutes.analytics => AnalyticsPage(
        dashboard: snapshot.dashboard,
        jobs: snapshot.jobs,
        campaigns: snapshot.campaigns,
        onLoad30DayAnalytics: controller.load30DayAnalytics,
      ),
      AppNavRoutes.logs => LogsPage(
        onLoad: controller.loadLogs,
        onOpenFolder: () => UrlLauncherService.openLogsFolder(),
      ),
      AppNavRoutes.diagnostics => DiagnosticsPage(
        snapshot: snapshot,
        busy: controller.commandBusy,
        onRefresh: controller.refresh,
        onOpenReportFolder: controller.isDiagnosticMode
            ? controller.openTestReportFolder
            : null,
        onExportReportZip: controller.isDiagnosticMode
            ? controller.exportDiagnosticZip
            : null,
      ),
      AppNavRoutes.maintenance => MaintenancePage(
        busy: controller.commandBusy,
        commandMessage: controller.commandMessage,
        onCleanFiles: controller.cleanMaintenanceFiles,
        onSelfHeal: controller.selfHealSystem,
        onValidateStorage: controller.validateStorage,
      ),
      AppNavRoutes.help => const HelpPage(),
      AppNavRoutes.payPerCall => PayPerCallPage(backend: controller.backend),
      AppNavRoutes.groupSuite => GroupSuitePage(backend: controller.backend),
      AppNavRoutes.aiVideoStudio => AiVideoStudioPage(
        backend: controller.backend,
      ),
      _ => SettingsPage(
        settings: snapshot.settings,
        busy: controller.commandBusy,
        message: controller.commandMessage,
        onSave: controller.saveSettings,
        onTestAi: controller.testAi,
        onTestTts: controller.testTts,
        onTestWebhooks: controller.testWebhooks,
        onGetFingerprint: controller.getFingerprint,
        onRotateFingerprint: controller.rotateFingerprint,
        onThemeModeChanged: controller.setThemeMode,
        onSelfHeal: controller.selfHealSystem,
      ),
    };
  }

  @override
  Widget build(BuildContext context) {
    if (widget.controller.loading && widget.controller.snapshot == null) {
      return const Center(child: CircularProgressIndicator());
    }
    if (widget.controller.error.isNotEmpty &&
        widget.controller.snapshot == null) {
      return Center(
        child: SizedBox(
          width: 520,
          child: GlassCard(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(
                  Icons.cloud_off_rounded,
                  color: AppColors.danger,
                  size: 40,
                ),
                const SizedBox(height: 14),
                const Text(
                  'Python backend did not connect',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900),
                ),
                const SizedBox(height: 8),
                Text(widget.controller.error, textAlign: TextAlign.center),
                const SizedBox(height: 18),
                FilledButton.icon(
                  onPressed: widget.controller.refresh,
                  icon: const Icon(Icons.refresh),
                  label: const Text('Try again'),
                ),
              ],
            ),
          ),
        ),
      );
    }
    final snapshot = widget.controller.snapshot!;
    final safeSelected = widget.selected.clamp(0, _navigation.length - 1);
    _loadedTabs.add(safeSelected);
    final children = List<Widget>.generate(_navigation.length, (index) {
      if (!_loadedTabs.contains(index)) {
        return const SizedBox.shrink();
      }
      return KeyedSubtree(
        key: ValueKey(index),
        child: SizedBox.expand(
          child: _buildPageForIndex(
            index,
            snapshot,
            widget.controller,
            widget.onNavigate,
          ),
        ),
      );
    });
    final indexedStack = IndexedStack(index: safeSelected, children: children);
    return LayoutBuilder(
      builder: (context, constraints) {
        final mainView = constraints.maxWidth < 640
            ? SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: SizedBox(
                  width: 640,
                  height: constraints.maxHeight,
                  child: indexedStack,
                ),
              )
            : indexedStack;
        return ValueListenableBuilder<AutomationSummary>(
          valueListenable: widget.controller.automationNotifier,
          child: mainView,
          builder: (context, auto, child) {
            final showActivityDock =
                auto.running && safeSelected != AppNavRoutes.itemListings;
            if (!showActivityDock) {
              return child!;
            }
            final isLight = Theme.of(context).brightness == Brightness.light;
            final dockBg = isLight
                ? const Color(0xF5FFFFFF)
                : const Color(0xF2151921);
            final dockBorder = isLight
                ? OmniSellerLightTokens.border
                : OmniSellerDarkTokens.border;
            final textPrimary = isLight
                ? OmniSellerLightTokens.text
                : OmniSellerDarkTokens.text;
            final textMuted = isLight
                ? OmniSellerLightTokens.textMuted
                : OmniSellerDarkTokens.textMuted;
            return Stack(
              children: [
                Positioned.fill(child: child!),
                Positioned(
              right: 20,
              bottom: 16,
              child: Material(
                color: Colors.transparent,
                child: Container(
                  constraints: const BoxConstraints(maxWidth: 460),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 14,
                    vertical: 10,
                  ),
                  decoration: BoxDecoration(
                    color: dockBg,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: OmniSellerBrand.orange.withValues(alpha: 0.45),
                      width: 1.1,
                    ),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withValues(alpha: 0.25),
                        blurRadius: 18,
                        offset: const Offset(0, 6),
                      ),
                    ],
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const SizedBox(
                        width: 14,
                        height: 14,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: OmniSellerBrand.orange,
                        ),
                      ),
                      const SizedBox(width: 10),
                      Flexible(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(
                              '${auto.stage.isNotEmpty ? auto.stage : "Listing Active"} • ${auto.current}/${auto.total} (${auto.published} live)',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w700,
                                color: textPrimary,
                              ),
                            ),
                            Text(
                              'Data Saved: ${snapshot.dashboard.bandwidthSavedFormatted}${auto.currentAccount.isNotEmpty ? " • ${auto.currentAccount}" : ""}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                fontSize: 10.5,
                                color: textMuted,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 10),
                      OutlinedButton(
                        onPressed: () => widget.controller.automationCommand(
                          auto.paused ? 'resume' : 'pause',
                        ),
                        style: OutlinedButton.styleFrom(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 10,
                            vertical: 4,
                          ),
                          minimumSize: const Size(0, 28),
                          side: BorderSide(color: dockBorder),
                        ),
                        child: Text(
                          auto.paused ? 'Resume' : 'Pause',
                          style: const TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                      const SizedBox(width: 6),
                      FilledButton(
                        onPressed: () =>
                            widget.onNavigate(AppNavRoutes.itemListings),
                        style: FilledButton.styleFrom(
                          backgroundColor: OmniSellerBrand.orange,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(
                            horizontal: 10,
                            vertical: 4,
                          ),
                          minimumSize: const Size(0, 28),
                        ),
                        child: const Text(
                          'Open Live',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        );
          },
        );
      },
    );
  }
}
