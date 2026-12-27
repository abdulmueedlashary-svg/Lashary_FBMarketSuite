import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../services/backend_service.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/app_dropdown.dart';
import '../widgets/dry_run_result_dialog.dart';
import '../widgets/empty_state_view.dart';
import '../widgets/glass_card.dart';
import '../widgets/lashary_context_menu.dart';
import '../widgets/location_selector_widget.dart';
import '../widgets/sms_verification_settings_dialog.dart';

typedef SaveCampaignCallback =
    Future<bool> Function(Map<String, dynamic> campaign);
typedef DeleteCampaignCallback = Future<bool> Function(String id);
typedef RunCampaignCallback = Future<bool> Function(String id);
typedef SaveScheduleCallback =
    Future<bool> Function(Map<String, dynamic> schedule);
typedef DeleteScheduleCallback = Future<bool> Function(String id);
typedef RunScheduleCallback = Future<bool> Function(String id);

class CampaignsPage extends StatefulWidget {
  const CampaignsPage({
    super.key,
    required this.campaigns,
    required this.schedules,
    required this.accounts,
    required this.listingGroups,
    required this.busy,
    required this.message,
    required this.onSaveCampaign,
    required this.onDeleteCampaign,
    required this.onRunCampaign,
    required this.onSaveSchedule,
    required this.onDeleteSchedule,
    required this.onRunSchedule,
    this.onValidate,
    this.backend,
  });

  final List<CampaignRecord> campaigns;
  final List<ScheduleRecord> schedules;
  final List<AccountSummary> accounts;
  final List<String> listingGroups;
  final bool busy;
  final String message;
  final SaveCampaignCallback onSaveCampaign;
  final DeleteCampaignCallback onDeleteCampaign;
  final RunCampaignCallback onRunCampaign;
  final SaveScheduleCallback onSaveSchedule;
  final DeleteScheduleCallback onDeleteSchedule;
  final RunScheduleCallback onRunSchedule;
  final Future<Map<String, dynamic>?> Function(Map<String, dynamic> command)?
  onValidate;
  final BackendClient? backend;

  @override
  State<CampaignsPage> createState() => _CampaignsPageState();
}

class _CampaignsPageState extends State<CampaignsPage> {
  int _activeTab = 0; // 0 = Campaigns, 1 = Schedules

  Future<void> _showCampaignDialog([CampaignRecord? initial]) async {
    final nameCtrl = TextEditingController(text: initial?.name ?? '');
    final locationsCtrl = TextEditingController(
      text: initial?.locations.join('\n') ?? '',
    );
    String selectedMode = initial?.mode ?? 'thunder_fast_listings';
    String selectedGroup =
        initial?.groupName ??
        (widget.listingGroups.isNotEmpty
            ? widget.listingGroups.first
            : 'Default');
    final selectedAccounts = Set<String>.from(initial?.accountIds ?? []);
    bool enabled = initial?.enabled ?? true;

    LocationSettingsData locationSettings = LocationSettingsData(
      customLocationText: initial?.locations.join('\n') ?? '',
    );
    final activeBackend = widget.backend ?? BackendService.activeInstance;
    if (initial != null && activeBackend != null) {
      try {
        final saved = await activeBackend.getCampaignLocationSettings(initial.id);
        if (saved != null && saved.isNotEmpty) {
          locationSettings = LocationSettingsData.fromJson(saved);
        }
      } catch (e) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Could not load saved location rules, using campaign defaults: $e'),
              backgroundColor: AppColors.warning,
            ),
          );
        }
      }
    }
    if (!mounted) return;

    await showDialog(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: Text(
            initial == null ? 'Create New Campaign' : 'Edit Campaign',
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
          content: SizedBox(
            width: 640,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxHeight: 650),
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                  TextField(
                    controller: nameCtrl,
                    decoration: const InputDecoration(
                      labelText: 'Campaign Name',
                    ),
                  ),
                  const SizedBox(height: 14),
                  AppDropdown<String>(
                    label: 'Automation Mode',
                    value: selectedMode,
                    items: const [
                      DropdownItem(
                        value: 'thunder_fast_listings',
                        label: 'Thunder Fast (3-5 min)',
                      ),
                      DropdownItem(
                        value: 'old_listings',
                        label: 'Standard Draft & Publish',
                      ),
                      DropdownItem(
                        value: 'new_id_slow_listings',
                        label: 'Controlled Step Publishing',
                      ),
                      DropdownItem(
                        value: 'ai_fast_listings',
                        label: 'AI Optimized Fast Stream',
                      ),
                      DropdownItem(
                        value: 'ad_and_verify',
                        label: 'Ad + Auto-Verify (SMSOTPs Checkpoints)',
                      ),
                      DropdownItem(
                        value: 'verify_only',
                        label: 'Verify Only (Batch Account Checkpoints)',
                      ),
                      DropdownItem(
                        value: 'create_drafts',
                        label: 'Save Drafts Only',
                      ),
                      DropdownItem(
                        value: 'publish_drafts',
                        label: 'Publish Existing Drafts',
                      ),
                      DropdownItem(
                        value: 'renew',
                        label: 'Renew Eligible Listings',
                      ),
                      DropdownItem(
                        value: 'relist',
                        label: 'Relist Ended Listings',
                      ),
                      DropdownItem(
                        value: 'delete_and_relist',
                        label: 'FB Auto-Delete & Relist (Mutated)',
                      ),
                      DropdownItem(value: 'warm_up', label: 'Account Warm Up'),
                      DropdownItem(
                        value: 'delete_drafts',
                        label: 'Delete All Saved Drafts',
                      ),
                      DropdownItem(
                        value: 'delete_all',
                        label: 'Delete All Live Listings',
                      ),
                    ],
                    onChanged: (v) => setDialogState(
                      () => selectedMode = v ?? 'old_listings',
                    ),
                  ),
                  const SizedBox(height: 6),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        selectedMode == 'ad_and_verify' || selectedMode == 'verify_only'
                            ? 'Checkpoints will be auto-solved with SMS OTP'
                            : 'Standard listing mode',
                        style: TextStyle(
                          fontSize: 11,
                          color: selectedMode == 'ad_and_verify' || selectedMode == 'verify_only'
                              ? Colors.greenAccent
                              : AppColors.textSecondary,
                        ),
                      ),
                      TextButton.icon(
                        style: TextButton.styleFrom(
                          visualDensity: VisualDensity.compact,
                          padding: const EdgeInsets.symmetric(horizontal: 6),
                        ),
                        icon: const Icon(Icons.settings_outlined, size: 14),
                        label: const Text('SMS Settings', style: TextStyle(fontSize: 11)),
                        onPressed: () {
                          if (activeBackend != null) {
                            SmsVerificationSettingsDialog.show(dialogContext, activeBackend);
                          }
                        },
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  AppDropdown<String>(
                    label: 'Listing Group',
                    value: widget.listingGroups.contains(selectedGroup)
                        ? selectedGroup
                        : (widget.listingGroups.isNotEmpty
                              ? widget.listingGroups.first
                              : 'Default'),
                    items:
                        (widget.listingGroups.isEmpty
                                ? ['Default']
                                : widget.listingGroups)
                            .map((g) => DropdownItem(value: g, label: g))
                            .toList(),
                    onChanged: (v) =>
                        setDialogState(() => selectedGroup = v ?? 'Default'),
                  ),
                  const SizedBox(height: 14),
                  const Text(
                    'Assigned Accounts',
                    style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
                  ),
                  const SizedBox(height: 6),
                  Container(
                    height: 130,
                    decoration: BoxDecoration(
                      color: AppColors.background.withValues(alpha: 0.5),
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: AppColors.border),
                    ),
                    child: ListView(
                      children: [
                        for (final acc in widget.accounts)
                          Material(
                            type: MaterialType.transparency,
                            child: CheckboxListTile(
                              dense: true,
                              title: Text(
                                acc.name,
                                style: const TextStyle(fontSize: 13),
                              ),
                              subtitle: Text(
                                acc.ready ? 'Ready' : 'Sign-in required',
                                style: const TextStyle(fontSize: 11),
                              ),
                              value: selectedAccounts.contains(acc.id),
                              onChanged: (checked) => setDialogState(() {
                                if (checked == true) {
                                  selectedAccounts.add(acc.id);
                                } else {
                                  selectedAccounts.remove(acc.id);
                                }
                              }),
                            ),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 14),
                  if (activeBackend != null) ...[
                    LocationSelectorWidget(
                      backend: activeBackend,
                      initialData: locationSettings,
                      onChanged: (updated) {
                        locationSettings = updated;
                      },
                    ),
                  ] else ...[
                    TextField(
                      controller: locationsCtrl,
                      minLines: 2,
                      maxLines: 4,
                      decoration: const InputDecoration(
                        labelText: 'Locations (one per line)',
                        hintText: 'New York, NY\nLos Angeles, CA',
                      ),
                    ),
                  ],
                  const SizedBox(height: 10),
                  SwitchListTile(
                    title: const Text(
                      'Enabled',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 13,
                      ),
                    ),
                    value: enabled,
                    onChanged: (v) => setDialogState(() => enabled = v),
                    contentPadding: EdgeInsets.zero,
                  ),
                ],
              ),
            ),
          ),
        ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () async {
                final name = nameCtrl.text.trim();
                if (name.isEmpty) return;
                final customLocs = locationsCtrl.text
                    .split('\n')
                    .map((l) => l.trim())
                    .where((l) => l.isNotEmpty)
                    .toList();
                final effectiveLocs = locationSettings.targetLocations.isNotEmpty
                    ? locationSettings.targetLocations
                    : customLocs;
                final effectiveGroup = selectedGroup.trim().isNotEmpty
                    ? selectedGroup.trim()
                    : 'Default';
                final payload = {
                  if (initial != null) 'id': initial.id,
                  'name': name,
                  'mode': selectedMode,
                  'account_ids': selectedAccounts.toList(),
                  'accountIds': selectedAccounts.toList(),
                  'group_name': effectiveGroup,
                  'group': effectiveGroup,
                  'locations': effectiveLocs,
                  'enabled': enabled,
                  'status': initial?.status ?? 'Idle',
                  'location_settings': locationSettings.toJson(),
                  'location_mode': locationSettings.locationMode,
                  'state_id': locationSettings.stateId,
                  'city_targeting_mode': locationSettings.cityTargetingMode,
                  'selected_city_ids': locationSettings.selectedCityIds,
                  'custom_location_text': locationSettings.customLocationText,
                };
                final ok = await widget.onSaveCampaign(payload);
                if (ok && dialogContext.mounted) {
                  Navigator.of(dialogContext).pop();
                }
              },
              child: const Text('Save Campaign'),
            ),
          ],
        ),
      ),
    );
    nameCtrl.dispose();
    locationsCtrl.dispose();
  }

  Future<void> _showScheduleDialog([ScheduleRecord? initial]) async {
    final nameCtrl = TextEditingController(text: initial?.name ?? '');
    final timeCtrl = TextEditingController(
      text: initial?.targetTime ?? '09:00',
    );
    final dateCtrl = TextEditingController(text: initial?.targetDate ?? '');
    String selectedType = initial?.scheduleType ?? 'daily';
    String selectedCampaign =
        initial?.campaignId ??
        (widget.campaigns.isNotEmpty ? widget.campaigns.first.id : '');
    final selectedWeekdays = Set<int>.from(initial?.weekdays ?? [0]);
    bool enabled = initial?.enabled ?? true;

    await showDialog(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: Text(
            initial == null ? 'Create Automation Schedule' : 'Edit Schedule',
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
          content: SizedBox(
            width: 500,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  TextField(
                    controller: nameCtrl,
                    decoration: const InputDecoration(
                      labelText: 'Schedule Name',
                    ),
                  ),
                  const SizedBox(height: 14),
                  AppDropdown<String>(
                    label: 'Target Campaign',
                    value: widget.campaigns.any((c) => c.id == selectedCampaign)
                        ? selectedCampaign
                        : (widget.campaigns.isNotEmpty
                              ? widget.campaigns.first.id
                              : ''),
                    items: widget.campaigns
                        .map((c) => DropdownItem(value: c.id, label: c.name))
                        .toList(),
                    onChanged: (v) =>
                        setDialogState(() => selectedCampaign = v ?? ''),
                  ),
                  const SizedBox(height: 14),
                  AppDropdown<String>(
                    label: 'Frequency',
                    value: selectedType,
                    items: const [
                      DropdownItem(value: 'daily', label: 'Daily Recurring'),
                      DropdownItem(value: 'weekly', label: 'Weekly Recurring'),
                      DropdownItem(value: 'once', label: 'One-time Execution'),
                    ],
                    onChanged: (v) =>
                        setDialogState(() => selectedType = v ?? 'daily'),
                  ),
                  const SizedBox(height: 14),
                  if (selectedType == 'once') ...[
                    TextField(
                      controller: dateCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Execution Date (YYYY-MM-DD)',
                        hintText: '2026-09-01',
                      ),
                    ),
                    const SizedBox(height: 14),
                  ],
                  TextField(
                    controller: timeCtrl,
                    decoration: const InputDecoration(
                      labelText: 'Execution Time (HH:MM in UTC)',
                      hintText: '09:30',
                    ),
                  ),
                  if (selectedType == 'weekly') ...[
                    const SizedBox(height: 14),
                    const Text(
                      'Select Weekdays',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 13,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Wrap(
                      spacing: 6,
                      children: [
                        for (int i = 0; i < 7; i++)
                          FilterChip(
                            label: Text(
                              [
                                'Mon',
                                'Tue',
                                'Wed',
                                'Thu',
                                'Fri',
                                'Sat',
                                'Sun',
                              ][i],
                            ),
                            selected: selectedWeekdays.contains(i),
                            onSelected: (sel) => setDialogState(() {
                              if (sel) {
                                selectedWeekdays.add(i);
                              } else {
                                selectedWeekdays.remove(i);
                              }
                            }),
                          ),
                      ],
                    ),
                  ],
                  const SizedBox(height: 10),
                  SwitchListTile(
                    title: const Text(
                      'Enabled',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 13,
                      ),
                    ),
                    value: enabled,
                    onChanged: (v) => setDialogState(() => enabled = v),
                    contentPadding: EdgeInsets.zero,
                  ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () async {
                final name = nameCtrl.text.trim();
                if (name.isEmpty) return;
                final payload = {
                  if (initial != null) 'id': initial.id,
                  'name': name,
                  'campaign_id': selectedCampaign,
                  'schedule_type': selectedType,
                  'target_date': dateCtrl.text.trim(),
                  'target_time': timeCtrl.text.trim().isEmpty
                      ? '09:00'
                      : timeCtrl.text.trim(),
                  'weekdays': selectedWeekdays.toList(),
                  'enabled': enabled,
                };
                final ok = await widget.onSaveSchedule(payload);
                if (ok && dialogContext.mounted) {
                  Navigator.of(dialogContext).pop();
                }
              },
              child: const Text('Save Schedule'),
            ),
          ],
        ),
      ),
    );
    nameCtrl.dispose();
    timeCtrl.dispose();
    dateCtrl.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(3),
                decoration: BoxDecoration(
                  color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surface,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                    color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
                    width: 1.0,
                  ),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    _tabButton(
                      0,
                      'Campaigns (${widget.campaigns.length})',
                      PhosphorIcons.megaphoneSimple,
                    ),
                    const SizedBox(width: 4),
                    _tabButton(
                      1,
                      'Schedules (${widget.schedules.length})',
                      PhosphorIcons.calendarPlus,
                    ),
                  ],
                ),
              ),
              const Spacer(),
              if (_activeTab == 0)
                FilledButton.icon(
                  onPressed: widget.busy ? null : () => _showCampaignDialog(),
                  style: FilledButton.styleFrom(
                    backgroundColor: OmniSellerBrand.orange,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  icon: const Icon(PhosphorIcons.plus, size: 15),
                  label: const Text('New Campaign', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12.5)),
                )
              else
                FilledButton.icon(
                  onPressed: widget.busy ? null : () => _showScheduleDialog(),
                  style: FilledButton.styleFrom(
                    backgroundColor: OmniSellerBrand.orange,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  icon: const Icon(PhosphorIcons.plus, size: 15),
                  label: const Text('New Schedule', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12.5)),
                ),
            ],
          ),
          const SizedBox(height: 20),
          if (widget.message.isNotEmpty) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppColors.indigo.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(
                  color: AppColors.indigo.withValues(alpha: 0.3),
                ),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.info_outline_rounded,
                    color: AppColors.cyan,
                    size: 20,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      widget.message,
                      style: const TextStyle(fontSize: 13),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),
          ],
          _buildAntiCollisionBanner(isLight),
          const SizedBox(height: 16),
          if (_activeTab == 0) _buildCampaignsList() else _buildSchedulesList(),
        ],
      ),
    );
  }

  Widget _buildAntiCollisionBanner(bool isLight) {
    final collisions = <String>[];
    final warnings = <String>[];

    // 1. Detect duplicate non-empty proxies across accounts
    final proxyToAccounts = <String, List<String>>{};
    for (final acc in widget.accounts) {
      final p = acc.proxy.trim();
      if (p.isNotEmpty) {
        proxyToAccounts.putIfAbsent(p, () => []).add(acc.name);
      }
    }
    for (final entry in proxyToAccounts.entries) {
      if (entry.value.length > 1) {
        warnings.add(
          'Shared Proxy (${entry.value.length} accounts): "${entry.value.join('", "')}" use ${entry.key}',
        );
      }
    }

    // 2. Detect identical target runtime among enabled schedules
    final enabledSchedules = widget.schedules.where((s) => s.enabled).toList();
    final timeToSchedules = <String, List<String>>{};
    for (final s in enabledSchedules) {
      final time = s.targetTime.trim();
      if (time.isNotEmpty) {
        timeToSchedules.putIfAbsent(time, () => []).add(s.name);
      }
    }
    for (final entry in timeToSchedules.entries) {
      if (entry.value.length > 1) {
        collisions.add(
          'Simultaneous Schedule Trigger (${entry.key}): "${entry.value.join('" and "')}" launch at the same time',
        );
      }
    }

    final hasIssues = collisions.isNotEmpty || warnings.isNotEmpty;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      decoration: BoxDecoration(
        color: hasIssues
            ? (isLight ? const Color(0xFFFFFBEB) : const Color(0x22F59E0B))
            : (isLight ? const Color(0xFFF0FDF4) : const Color(0x1810B981)),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: hasIssues
              ? const Color(0xFFF59E0B).withValues(alpha: isLight ? 0.6 : 0.4)
              : const Color(0xFF10B981).withValues(alpha: isLight ? 0.5 : 0.35),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                hasIssues ? Icons.warning_amber_rounded : Icons.verified_user_rounded,
                size: 18,
                color: hasIssues ? const Color(0xFFF59E0B) : const Color(0xFF10B981),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  hasIssues
                      ? 'Anti-Collision Alert: ${collisions.length + warnings.length} potential conflict(s) detected'
                      : 'Schedule Anti-Collision Telemetry: Safe',
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w800,
                    color: hasIssues
                        ? (isLight ? const Color(0xFFB45309) : const Color(0xFFFBBF24))
                        : (isLight ? const Color(0xFF15803D) : const Color(0xFF34D399)),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                decoration: BoxDecoration(
                  color: hasIssues
                      ? const Color(0xFFF59E0B).withValues(alpha: 0.2)
                      : const Color(0xFF10B981).withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  hasIssues ? 'ATTENTION' : 'OPTIMAL',
                  style: TextStyle(
                    fontSize: 9.5,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 0.5,
                    color: hasIssues ? const Color(0xFFF59E0B) : const Color(0xFF10B981),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            hasIssues
                ? 'Concurrent executions on shared proxies or identical runtimes may trigger Facebook rate limits or bot-detection flags. Consider staggering schedule runtimes by 15-30 minutes.'
                : 'All active schedules are staggered safely with zero concurrent runtime overlaps across ${enabledSchedules.length} enabled schedule(s).',
            style: TextStyle(
              fontSize: 11,
              color: isLight ? AppColors.lightTextSecondary : AppColors.textSecondary,
            ),
          ),
          if (hasIssues) ...[
            const SizedBox(height: 8),
            for (final col in collisions)
              Padding(
                padding: const EdgeInsets.only(top: 2),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('• ', style: TextStyle(color: Color(0xFFEF4444), fontWeight: FontWeight.bold)),
                    Expanded(
                      child: Text(
                        col,
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: isLight ? const Color(0xFF991B1B) : const Color(0xFFFCA5A5),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            for (final warn in warnings)
              Padding(
                padding: const EdgeInsets.only(top: 2),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('• ', style: TextStyle(color: Color(0xFFF59E0B), fontWeight: FontWeight.bold)),
                    Expanded(
                      child: Text(
                        warn,
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: isLight ? const Color(0xFFB45309) : const Color(0xFFFDE68A),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ],
      ),
    );
  }

  Widget _tabButton(int index, String label, IconData icon) {
    final active = _activeTab == index;
    final isLight = Theme.of(context).brightness == Brightness.light;
    final activeBg = isLight ? Colors.white : OmniSellerDarkTokens.surfaceInset;
    final activeBorder = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.controlBorder;
    final inactiveText = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;
    final activeText = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;

    return InkWell(
      onTap: () => setState(() => _activeTab = index),
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
        decoration: BoxDecoration(
          color: active ? activeBg : Colors.transparent,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: active ? activeBorder : Colors.transparent,
            width: 1.0,
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              icon,
              size: 16,
              color: active ? OmniSellerBrand.orange : inactiveText,
            ),
            const SizedBox(width: 7),
            Text(
              label,
              style: TextStyle(
                fontWeight: active ? FontWeight.w700 : FontWeight.w500,
                fontSize: 12.5,
                color: active ? activeText : inactiveText,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCampaignsList() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    if (widget.campaigns.isEmpty) {
      return EmptyStateView(
        icon: PhosphorIconsRegular.megaphoneSimple,
        iconColor: OmniIconColors.coral,
        title: 'No Campaigns Configured',
        message:
            'Create campaigns to orchestrate multi-account listing workflows and schedules.',
        actionLabel: 'Create First Campaign',
        onAction: () => _showCampaignDialog(),
      );
    }
    return Column(
      children: [
        for (final camp in widget.campaigns) ...[
          LasharyContextMenuRegion(
            items: [
              ContextMenuItem(
                label: 'Run Now',
                icon: Icons.play_arrow_rounded,
                onTap: widget.busy
                    ? () {}
                    : () => widget.onRunCampaign(camp.id),
              ),
              if (widget.onValidate != null)
                ContextMenuItem(
                  label: 'Dry Run / Validate',
                  icon: Icons.rule_rounded,
                  onTap: () => _validateCampaign(camp),
                ),
              ContextMenuItem(
                label: 'Edit Campaign',
                icon: Icons.edit_rounded,
                onTap: () => _showCampaignDialog(camp),
              ),
              ContextMenuItem(
                label: 'Copy Campaign ID',
                icon: Icons.fingerprint_rounded,
                onTap: () => UrlLauncherService.copyToClipboard(camp.id),
              ),
              ContextMenuItem(
                label: 'Copy Name',
                icon: Icons.text_fields_rounded,
                onTap: () => UrlLauncherService.copyToClipboard(camp.name),
              ),
              ContextMenuItem(
                label: 'Delete Campaign',
                icon: Icons.delete_forever_rounded,
                isDestructive: true,
                dividerBefore: true,
                onTap: () => _confirmDeleteCampaign(camp),
              ),
            ],
            child: GlassCard(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              child: Row(
                children: [
                  Container(
                    width: 30,
                    height: 30,
                    decoration: BoxDecoration(
                      color: camp.enabled
                          ? OmniSellerBrand.orange.withValues(alpha: 0.12)
                          : (isLight ? const Color(0xFFE2E8F0) : OmniSellerDarkTokens.surfaceInset),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Icon(
                      PhosphorIcons.megaphoneSimple,
                      size: 15,
                      color: camp.enabled
                          ? OmniSellerBrand.orange
                          : (isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Text(
                              camp.name,
                              style: TextStyle(
                                fontSize: 13.5,
                                fontWeight: FontWeight.w700,
                                color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                              ),
                            ),
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 6,
                                vertical: 2,
                              ),
                              decoration: BoxDecoration(
                                color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                                borderRadius: BorderRadius.circular(4),
                                border: Border.all(
                                  color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
                                  width: 0.8,
                                ),
                              ),
                              child: Text(
                                camp.mode,
                                style: TextStyle(
                                  color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                                  fontSize: 10.5,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                            const SizedBox(width: 6),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 6,
                                vertical: 2,
                              ),
                              decoration: BoxDecoration(
                                color: camp.enabled
                                    ? OmniSellerDarkTokens.success.withValues(alpha: 0.12)
                                    : (isLight ? const Color(0xFFF1F5F9) : OmniSellerDarkTokens.surfaceInset),
                                borderRadius: BorderRadius.circular(4),
                              ),
                              child: Text(
                                camp.enabled ? 'Enabled' : 'Disabled',
                                style: TextStyle(
                                  color: camp.enabled
                                      ? OmniSellerDarkTokens.success
                                      : (isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted),
                                  fontSize: 10.5,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 3),
                        Text(
                          'Group: ${camp.groupName} • ${camp.accountIds.length} account(s) • ${camp.locations.length} location(s)${camp.lastRun.isNotEmpty ? " • Last run: ${camp.lastRun}" : ""}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                            fontSize: 11,
                          ),
                        ),
                      ],
                    ),
                  ),
                  OutlinedButton.icon(
                    onPressed: widget.busy || widget.onValidate == null
                        ? null
                        : () => _validateCampaign(camp),
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    ),
                    icon: const Icon(
                      PhosphorIcons.shieldCheck,
                      size: 14,
                      color: OmniSellerDarkTokens.success,
                    ),
                    label: const Text('Dry Run', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                  ),
                  const SizedBox(width: 6),
                  FilledButton.icon(
                    onPressed: widget.busy
                        ? null
                        : () => widget.onRunCampaign(camp.id),
                    style: FilledButton.styleFrom(
                      backgroundColor: OmniSellerBrand.orange,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    ),
                    icon: const Icon(PhosphorIcons.playCircle, size: 15),
                    label: const Text('Run Now', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700)),
                  ),
                  const SizedBox(width: 4),
                  IconButton(
                    icon: const Icon(Icons.edit_rounded, size: 16),
                    tooltip: 'Edit Campaign',
                    onPressed: widget.busy
                        ? null
                        : () => _showCampaignDialog(camp),
                  ),
                  IconButton(
                    icon: const Icon(
                      Icons.delete_outline_rounded,
                      size: 16,
                      color: AppColors.danger,
                    ),
                    tooltip: 'Delete Campaign',
                    onPressed: widget.busy
                        ? null
                        : () => _confirmDeleteCampaign(camp),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
        ],
      ],
    );
  }

  Future<void> _validateCampaign(CampaignRecord camp) async {
    if (widget.onValidate == null) return;
    final report = await widget.onValidate!({
      'accountIds': camp.accountIds,
      'listingGroup': camp.groupName,
      'automationKey': camp.mode,
      'executionMode': 'DRAFT_PUBLISH',
      'publishStrategy': 'batch',
    });
    if (!mounted || report == null) return;
    DryRunResultDialog.show(
      context,
      report: report,
      onStartReal: () => widget.onRunCampaign(camp.id),
    );
  }

  Future<void> _confirmDeleteCampaign(CampaignRecord camp) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text(
          'Delete Campaign?',
          style: TextStyle(fontWeight: FontWeight.w700),
        ),
        content: Text(
          'Are you sure you want to delete campaign "${camp.name}"? This action cannot be undone.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppColors.danger),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Delete Campaign'),
          ),
        ],
      ),
    );
    if (confirmed == true && mounted) {
      await widget.onDeleteCampaign(camp.id);
    }
  }

  Widget _buildSchedulesList() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    if (widget.schedules.isEmpty) {
      return EmptyStateView(
        icon: PhosphorIconsRegular.calendarPlus,
        iconColor: OmniIconColors.purple,
        title: 'No Schedules Configured',
        message:
            'Set up automated schedules for unattended listing and synchronization.',
        actionLabel: 'Create First Schedule',
        onAction: () => _showScheduleDialog(),
      );
    }
    return Column(
      children: [
        for (final sched in widget.schedules) ...[
          LasharyContextMenuRegion(
            items: [
              ContextMenuItem(
                label: 'Trigger Now',
                icon: Icons.play_arrow_rounded,
                onTap: widget.busy
                    ? () {}
                    : () => widget.onRunSchedule(sched.id),
              ),
              ContextMenuItem(
                label: 'Edit Schedule',
                icon: Icons.edit_rounded,
                onTap: () => _showScheduleDialog(sched),
              ),
              ContextMenuItem(
                label: 'Copy Schedule ID',
                icon: Icons.fingerprint_rounded,
                onTap: () => UrlLauncherService.copyToClipboard(sched.id),
              ),
              ContextMenuItem(
                label: 'Delete Schedule',
                icon: Icons.delete_forever_rounded,
                isDestructive: true,
                dividerBefore: true,
                onTap: () => widget.onDeleteSchedule(sched.id),
              ),
            ],
            child: GlassCard(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              child: Row(
                children: [
                  Container(
                    width: 30,
                    height: 30,
                    decoration: BoxDecoration(
                      color: sched.enabled
                          ? OmniSellerBrand.orange.withValues(alpha: 0.12)
                          : (isLight ? const Color(0xFFE2E8F0) : OmniSellerDarkTokens.surfaceInset),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Icon(
                      PhosphorIcons.calendarPlus,
                      size: 15,
                      color: sched.enabled
                          ? OmniSellerBrand.orange
                          : (isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Text(
                              sched.name,
                              style: TextStyle(
                                fontSize: 13.5,
                                fontWeight: FontWeight.w700,
                                color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                              ),
                            ),
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 6,
                                vertical: 2,
                              ),
                              decoration: BoxDecoration(
                                color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                                borderRadius: BorderRadius.circular(4),
                                border: Border.all(
                                  color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
                                  width: 0.8,
                                ),
                              ),
                              child: Text(
                                sched.scheduleType.toUpperCase(),
                                style: TextStyle(
                                  color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                                  fontSize: 10.5,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                            const SizedBox(width: 6),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 6,
                                vertical: 2,
                              ),
                              decoration: BoxDecoration(
                                color: sched.enabled
                                    ? OmniSellerDarkTokens.success.withValues(alpha: 0.12)
                                    : (isLight ? const Color(0xFFF1F5F9) : OmniSellerDarkTokens.surfaceInset),
                                borderRadius: BorderRadius.circular(4),
                              ),
                              child: Text(
                                sched.enabled ? 'Active' : 'Disabled',
                                style: TextStyle(
                                  color: sched.enabled
                                      ? OmniSellerDarkTokens.success
                                      : (isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted),
                                  fontSize: 10.5,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 3),
                        Text(
                          'Time: ${sched.targetTime} • Next run: ${sched.nextRun}${sched.lastRun.isNotEmpty ? " • Last: ${sched.lastRun}" : ""}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                            fontSize: 11,
                          ),
                        ),
                      ],
                    ),
                  ),
                  FilledButton.icon(
                    onPressed: widget.busy
                        ? null
                        : () => widget.onRunSchedule(sched.id),
                    style: FilledButton.styleFrom(
                      backgroundColor: OmniSellerBrand.orange,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    ),
                    icon: const Icon(PhosphorIcons.playCircle, size: 15),
                    label: const Text('Run Now', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700)),
                  ),
                  const SizedBox(width: 4),
                  IconButton(
                    icon: const Icon(Icons.edit_rounded, size: 16),
                    tooltip: 'Edit Schedule',
                    onPressed: widget.busy
                        ? null
                        : () => _showScheduleDialog(sched),
                  ),
                  IconButton(
                    icon: const Icon(
                      Icons.delete_outline_rounded,
                      size: 16,
                      color: AppColors.danger,
                    ),
                    tooltip: 'Delete Schedule',
                    onPressed: widget.busy
                        ? null
                        : () => widget.onDeleteSchedule(sched.id),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
        ],
      ],
    );
  }
}
