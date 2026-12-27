import re

file_path = r'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/item_listings_page.dart'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add omni_icons import if missing
if "import '../theme/omni_icons.dart';" not in content:
    content = content.replace("import '../theme/app_theme.dart';", "import '../theme/app_theme.dart';\nimport '../theme/omni_icons.dart';")

# 2. Replace _accountsCard, _workspaceCard, _infoBadge, _statusCard, and _ListingSystemStrip
pattern = r'  Widget _accountsCard\(\) \{.*'
match = re.search(pattern, content, re.DOTALL)
if not match:
    pattern = r'  Widget _accountsCard\(\) => GlassCard\(.*'
    match = re.search(pattern, content, re.DOTALL)
assert match, "Could not find _accountsCard pattern!"

replacement = """  Widget _accountsCard() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;
    final readyAccounts = widget.accounts.where((a) => a.ready).toList();

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 24,
                height: 24,
                decoration: BoxDecoration(
                  color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: const Icon(PhosphorIcons.users, size: 13, color: OmniSellerBrand.orange),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Accounts Selection',
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                  ),
                ),
              ),
              InkWell(
                onTap: () {
                  setState(() {
                    if (selectedAccounts.length == readyAccounts.length) {
                      selectedAccounts.clear();
                    } else {
                      selectedAccounts.addAll(readyAccounts.map((a) => a.id));
                    }
                  });
                },
                borderRadius: BorderRadius.circular(4),
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                  child: Text(
                    selectedAccounts.length == readyAccounts.length ? 'Deselect All' : 'Select All',
                    style: const TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      color: OmniSellerBrand.orange,
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
              color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
              borderRadius: BorderRadius.circular(5),
              border: Border.all(color: borderColor, width: 0.8),
            ),
            child: Row(
              children: [
                const Icon(PhosphorIcons.checkCircle, size: 13, color: OmniSellerDarkTokens.success),
                const SizedBox(width: 6),
                Text(
                  '${selectedAccounts.length} selected for batch execution',
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
          for (final account in widget.accounts)
            Container(
              margin: const EdgeInsets.symmetric(vertical: 2.5),
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
              decoration: BoxDecoration(
                color: selectedAccounts.contains(account.id)
                    ? OmniSellerBrand.orange.withValues(alpha: 0.08)
                    : (isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset),
                borderRadius: BorderRadius.circular(6),
                border: Border.all(
                  color: selectedAccounts.contains(account.id)
                      ? OmniSellerBrand.orange.withValues(alpha: 0.4)
                      : borderColor,
                  width: 0.8,
                ),
              ),
              child: Row(
                children: [
                  SizedBox(
                    width: 20,
                    height: 20,
                    child: Checkbox(
                      value: selectedAccounts.contains(account.id),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
                      onChanged: (account.ready && !widget.automation.running)
                          ? (value) => setState(() {
                                if (value == true) {
                                  selectedAccounts.add(account.id);
                                } else {
                                  selectedAccounts.remove(account.id);
                                }
                              })
                          : null,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          '${account.name}${account.proxy.isNotEmpty ? " • Proxy" : ""}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                            color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                          ),
                        ),
                        Text(
                          account.blocked
                              ? 'Listing restriction saved'
                              : account.ready
                                  ? 'Ready • ${account.group}'
                                  : 'Sign-in required',
                          style: TextStyle(
                            fontSize: 10.5,
                            color: account.blocked
                                ? OmniSellerDarkTokens.danger
                                : (account.ready ? OmniSellerDarkTokens.success : textMuted),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }

  Widget _workspaceCard() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final surfaceInset = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final isProductsMode = originalGroup['mode'] == 'products';
    final productList = isProductsMode && originalGroup['products'] is List
        ? originalGroup['products'] as List
        : [];
    final titleList = titles.text.split('\\n').where((s) => s.trim().isNotEmpty).toList();
    final itemCount = isProductsMode ? productList.length : (titleList.isNotEmpty ? titleList.length : 1);
    final photoCount = isProductsMode
        ? productList.fold<int>(0, (sum, p) => sum + ((p is Map && p['images'] is List) ? (p['images'] as List).length : 0))
        : images.length;
    final locationCount = locations.text.split('\\n').where((s) => s.trim().isNotEmpty).length;

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 24,
                height: 24,
                decoration: BoxDecoration(
                  color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: const Icon(PhosphorIcons.lightning, size: 13, color: OmniSellerBrand.orange),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Listing Group & Automation Workflow',
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                  ),
                ),
              ),
              FilledButton.icon(
                onPressed: widget.busy ? null : _openItemDataDialog,
                style: FilledButton.styleFrom(
                  backgroundColor: OmniSellerBrand.orange,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
                icon: const Icon(Icons.edit_note_rounded, size: 16),
                label: const Text('Edit Listing Data', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Group Selector & Controls
          Wrap(
            spacing: 10,
            runSpacing: 10,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              SizedBox(width: 210, child: _groupSelector()),
              SizedBox(width: 240, child: _automationSelector()),
              if (_isCreationEngine(automationKey)) ...[
                SizedBox(width: 170, child: _modeSelector()),
                SizedBox(width: 170, child: _strategySelector()),
              ],
            ],
          ),
          const SizedBox(height: 14),

          // Active Group Overview Inspector Panel
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: surfaceInset,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: borderColor, width: 1.0),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2.5),
                      decoration: BoxDecoration(
                        color: isLight ? Colors.white : OmniSellerDarkTokens.surface,
                        borderRadius: BorderRadius.circular(5),
                        border: Border.all(color: borderColor, width: 0.8),
                      ),
                      child: const Text(
                        'Listing Group Overview',
                        style: TextStyle(
                          color: OmniSellerBrand.orange,
                          fontWeight: FontWeight.w700,
                          fontSize: 10.5,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Group: "$selectedGroup" • $itemCount Item Draft${itemCount == 1 ? "" : "s"} • $photoCount Photos',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontWeight: FontWeight.w600,
                          fontSize: 12,
                          color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),

                // Data Metrics Summary Grid
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    _infoBadge(PhosphorIcons.bag, 'Category', category),
                    _infoBadge(PhosphorIcons.sparkle, 'Condition', condition),
                    _infoBadge(PhosphorIcons.chartLineUp, 'Price', price.text.isNotEmpty ? '\\$${price.text}' : 'Flexible'),
                    _infoBadge(PhosphorIcons.globe, 'USA Locations', locationCount > 0 ? '$locationCount rotated' : 'Default US'),
                    _infoBadge(PhosphorIcons.sparkle, 'Tags', tags.text.isNotEmpty ? 'Active' : 'AI Auto'),
                  ],
                ),
                const SizedBox(height: 12),

                // Quick Action Toolbar
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    OutlinedButton.icon(
                      onPressed: widget.busy ? null : _openItemDataDialog,
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                      ),
                      icon: const Icon(PhosphorIcons.squaresFour, size: 14),
                      label: const Text('Open Full Editor', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                    ),
                    OutlinedButton.icon(
                      onPressed: widget.busy ? null : _importCsv,
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                      ),
                      icon: const Icon(PhosphorIcons.downloadSimple, size: 14),
                      label: const Text('CSV Bulk Import', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                    ),
                    OutlinedButton.icon(
                      onPressed: widget.busy ? null : _openItemDataDialog,
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                      ),
                      icon: const Icon(PhosphorIcons.package, size: 14),
                      label: const Text('Import Product Folders', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // Execution Buttons Row
          Wrap(
            spacing: 10,
            runSpacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              OutlinedButton.icon(
                onPressed: widget.busy || widget.automation.running ? null : _save,
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
                icon: const Icon(PhosphorIcons.database, size: 15),
                label: const Text('Save Listing Group', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
              ),
              OutlinedButton.icon(
                onPressed: widget.busy || widget.automation.running || widget.onValidate == null ? null : _dryRun,
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
                icon: const Icon(PhosphorIcons.shieldCheck, color: OmniSellerDarkTokens.success, size: 15),
                label: const Text('Check Setup', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
              ),
              widget.automation.running || widget.busy
                  ? FilledButton.icon(
                      onPressed: () async {
                        await widget.onCommand('stop');
                        if (mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                              content: Text('Stopping automation safely...'),
                              backgroundColor: AppColors.danger,
                            ),
                          );
                        }
                      },
                      style: FilledButton.styleFrom(
                        backgroundColor: OmniSellerDarkTokens.danger,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 9),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      ),
                      icon: const Icon(PhosphorIcons.stopCircle, size: 15, color: Colors.white),
                      label: const Text('Stop Automation', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: Colors.white)),
                    )
                  : FilledButton.icon(
                      onPressed: _start,
                      style: FilledButton.styleFrom(
                        backgroundColor: OmniSellerDarkTokens.success,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 9),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      ),
                      icon: const Icon(PhosphorIcons.playCircle, size: 15),
                      label: const Text('Start Automation', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                    ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _infoBadge(IconData icon, String label, String value) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final cardBg = isLight ? Colors.white : OmniSellerDarkTokens.surface;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: cardBg,
        borderRadius: BorderRadius.circular(6),
        border: Border.all(color: borderColor, width: 0.8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 13, color: OmniSellerBrand.orange),
          const SizedBox(width: 5),
          Text(
            '$label: ',
            style: TextStyle(
              color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
              fontSize: 10.5,
            ),
          ),
          Text(
            value,
            style: TextStyle(
              fontWeight: FontWeight.w600,
              fontSize: 10.5,
              color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
            ),
          ),
        ],
      ),
    );
  }

  Widget _statusCard() {
    final state = widget.automation;
    final isLight = Theme.of(context).brightness == Brightness.light;
    final progress = state.total <= 0
        ? 0.0
        : (state.current / state.total).clamp(0.0, 1.0);
    final hasFailed = state.failed > 0 || state.needsAttention > 0;
    final statusColor = state.paused
        ? OmniSellerDarkTokens.warning
        : (state.running
            ? OmniSellerBrand.orange
            : (hasFailed
                ? (state.published > 0 ? OmniSellerDarkTokens.warning : OmniSellerDarkTokens.danger)
                : OmniSellerDarkTokens.success));

    String displayStage = state.stage;
    if (!state.running) {
      if (state.published > 0 && !hasFailed) {
        displayStage = 'Completed (${state.published} Published)';
      } else if (state.published > 0 && hasFailed) {
        displayStage = 'Completed (${state.published} Published, ${state.failed + state.needsAttention} Needs Attention)';
      } else if (state.stage == 'Failed' || state.stage == 'failed') {
        displayStage = 'Failed (${state.current}/${state.total} Attempted)';
      }
    }

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  state.running
                      ? '${state.stage} • ${state.currentAccount}'
                      : displayStage,
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                  ),
                ),
              ),
              StatusPill(
                label: state.paused
                    ? 'PAUSED'
                    : (state.running ? 'RUNNING' : (hasFailed ? (state.published > 0 ? 'PARTIAL' : 'ATTENTION') : 'READY')),
                color: statusColor,
                icon: state.paused
                    ? PhosphorIcons.pauseCircle
                    : (state.running
                          ? PhosphorIcons.arrowsClockwise
                          : (hasFailed ? PhosphorIcons.warningCircle : PhosphorIcons.checkCircle)),
              ),
            ],
          ),
          const SizedBox(height: 10),
          ClipRRect(
            borderRadius: BorderRadius.circular(3),
            child: LinearProgressIndicator(
              value: progress,
              minHeight: 4,
              backgroundColor: isLight ? const Color(0xFFE2E8F0) : OmniSellerDarkTokens.surfaceInset,
              valueColor: AlwaysStoppedAnimation<Color>(statusColor),
            ),
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Text(
                'Progress: ${state.current} / ${state.total} (${(progress * 100).toStringAsFixed(0)}%)',
                style: TextStyle(
                  color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                  fontSize: 11.5,
                ),
              ),
              if (state.published > 0 || state.draftsSaved > 0) ...[
                const SizedBox(width: 8),
                Text(
                  '• ${state.published} published • ${state.draftsSaved} drafts',
                  style: TextStyle(
                    color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                    fontSize: 11.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
              const Spacer(),
              if (state.running)
                OutlinedButton.icon(
                  onPressed: () => widget.onCommand('stop'),
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                  ),
                  icon: const Icon(PhosphorIcons.stopCircle, size: 14, color: AppColors.danger),
                  label: const Text('Stop', style: TextStyle(color: AppColors.danger, fontSize: 11)),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _groupSelector() => AppDropdown<String>(
    label: 'Listing Group',
    value: selectedGroup,
    items: widget.workspace.groups
        .map((g) => DropdownItem(value: g.name, label: g.name))
        .toList(),
    onChanged: (v) {
      if (v != null) {
        _loadGroup(v);
      }
    },
  );

  bool _isCreationEngine(String key) =>
      const {'thunder_fast_listings', 'turbo_parallel_multitab', 'smart_draft_publisher', 'old_listings', 'new_id_slow_listings', 'ai_fast_listings', 'create_drafts', 'delete_and_relist'}.contains(key);

  Widget _automationSelector() => AppDropdown<String>(
    label: 'Automation Engine',
    value: automationKey,
    items: widget.workspace.automations
        .where((a) => a.key != 'warm_up')
        .map((a) => DropdownItem(value: a.key, label: a.name))
        .toList(),
    onChanged: (v) => setState(() => automationKey = v ?? automationKey),
  );

  Widget _modeSelector() => AppDropdown<String>(
    label: 'Execution Mode',
    value: executionMode,
    items: const [
      DropdownItem(value: 'DRAFT_PUBLISH', label: 'Full Automatic Draft Publish'),
      DropdownItem(value: 'AUTOMATIC', label: 'Direct Automatic Publish'),
      DropdownItem(value: 'DRAFTS', label: 'Drafts Only (No Publish)'),
      DropdownItem(value: 'REVIEW', label: 'Interactive Review & Manual Publish'),
      DropdownItem(value: 'DRY_RUN', label: 'Dry Run Diagnostic'),
    ],
    onChanged: (v) => setState(() => executionMode = v ?? executionMode),
  );

  Widget _strategySelector() => AppDropdown<String>(
    label: 'Publish Strategy',
    value: publishStrategy,
    items: const [
      DropdownItem(value: 'batch', label: 'Batch Publish (Fast)'),
      DropdownItem(value: 'sequential', label: 'Sequential (Safe)'),
    ],
    onChanged: (v) => setState(() => publishStrategy = v ?? publishStrategy),
  );
}

class _ListingSystemStrip extends StatelessWidget {
  const _ListingSystemStrip({required this.system});
  final SystemMetrics system;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
      decoration: BoxDecoration(
        color: surfaceColor,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: borderColor, width: 1.0),
      ),
      child: Row(
        children: [
          const Icon(PhosphorIcons.terminal, size: 15, color: OmniSellerBrand.orange),
          const SizedBox(width: 8),
          Text(
            'RAM: ${system.ramPercent.toStringAsFixed(0)}% • Engine: ${system.backendStatus}',
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
            ),
          ),
          const Spacer(),
          const Icon(PhosphorIcons.shieldCheck, size: 15, color: OmniSellerDarkTokens.success),
          const SizedBox(width: 6),
          const Text(
            'Anti-Ban Guard Active',
            style: TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w700,
              color: OmniSellerDarkTokens.success,
            ),
          ),
        ],
      ),
    );
  }
}
"""

content = content[:match.start()] + replacement

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated item_listings_page.dart successfully!")
