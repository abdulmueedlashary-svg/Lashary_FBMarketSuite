import re

file_path = r'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/campaigns_page.dart'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace _tabButton
old_tab_button = """  Widget _tabButton(int index, String label, IconData icon) {
    final active = _activeTab == index;
    return InkWell(
      onTap: () => setState(() => _activeTab = index),
      borderRadius: BorderRadius.circular(12),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 10),
        decoration: BoxDecoration(
          color: active
              ? AppColors.indigo.withValues(alpha: 0.25)
              : AppColors.surface.withValues(alpha: 0.3),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: active ? AppColors.cyan : AppColors.border),
        ),
        child: Row(
          children: [
            Icon(
              icon,
              size: 18,
              color: active ? AppColors.cyan : AppColors.textMuted,
            ),
            const SizedBox(width: 8),
            Text(
              label,
              style: TextStyle(
                fontWeight: active ? FontWeight.w900 : FontWeight.w600,
                color: active ? Colors.white : AppColors.textMuted,
              ),
            ),
          ],
        ),
      ),
    );
  }"""

new_tab_button = """  Widget _tabButton(int index, String label, IconData icon) {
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
  }"""

if old_tab_button in content:
    content = content.replace(old_tab_button, new_tab_button)

old_tab_header = """          Row(
            children: [
              _tabButton(
                0,
                'Campaigns (${widget.campaigns.length})',
                Icons.campaign_rounded,
              ),
              const SizedBox(width: 12),
              _tabButton(
                1,
                'Schedules (${widget.schedules.length})',
                Icons.schedule_rounded,
              ),
              const Spacer(),
              if (_activeTab == 0)
                FilledButton.icon(
                  onPressed: widget.busy ? null : () => _showCampaignDialog(),
                  icon: const Icon(Icons.add_rounded),
                  label: const Text('New Campaign'),
                )
              else
                FilledButton.icon(
                  onPressed: widget.busy ? null : () => _showScheduleDialog(),
                  icon: const Icon(Icons.add_rounded),
                  label: const Text('New Schedule'),
                ),
            ],
          ),"""

new_tab_header = """          Row(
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
          ),"""

if old_tab_header in content:
    content = content.replace(old_tab_header, new_tab_header)

# Replace the inner campaign item card:
old_camp_card = """            child: GlassCard(
              padding: const EdgeInsets.all(18),
              child: Row(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      color: camp.enabled
                          ? AppColors.success.withValues(alpha: 0.15)
                          : AppColors.textMuted.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Icon(
                      Icons.campaign_rounded,
                      color: camp.enabled
                          ? AppColors.success
                          : AppColors.textMuted,
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Text(
                              camp.name,
                              style: const TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w900,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 8,
                                vertical: 3,
                              ),
                              decoration: BoxDecoration(
                                color: AppColors.cyan.withValues(alpha: 0.15),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                camp.mode,
                                style: const TextStyle(
                                  color: AppColors.cyan,
                                  fontSize: 11,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                            const SizedBox(width: 6),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 8,
                                vertical: 3,
                              ),
                              decoration: BoxDecoration(
                                color: camp.enabled
                                    ? AppColors.success.withValues(alpha: 0.15)
                                    : AppColors.warning.withValues(alpha: 0.15),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                camp.enabled ? 'Enabled' : 'Disabled',
                                style: TextStyle(
                                  color: camp.enabled
                                      ? AppColors.success
                                      : AppColors.warning,
                                  fontSize: 11,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Group: ${camp.groupName} • ${camp.accountIds.length} account(s) • ${camp.locations.length} location(s)',
                          style: const TextStyle(
                            color: AppColors.textMuted,
                            fontSize: 12,
                          ),
                        ),
                        if (camp.lastRun.isNotEmpty)
                          Text(
                            'Last run: ${camp.lastRun}',
                            style: const TextStyle(
                              color: AppColors.textMuted,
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
                    icon: const Icon(
                      Icons.rule_rounded,
                      size: 16,
                      color: AppColors.cyan,
                    ),
                    label: const Text('Dry Run'),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.icon(
                    onPressed: widget.busy
                        ? null
                        : () => widget.onRunCampaign(camp.id),
                    icon: const Icon(Icons.play_arrow_rounded, size: 18),
                    label: const Text('Run Now'),
                  ),
                  const SizedBox(width: 8),
                  IconButton(
                    icon: const Icon(Icons.edit_rounded, size: 18),
                    onPressed: widget.busy
                        ? null
                        : () => _showCampaignDialog(camp),
                  ),
                  IconButton(
                    icon: const Icon(
                      Icons.delete_outline_rounded,
                      size: 18,
                      color: AppColors.danger,
                    ),
                    onPressed: widget.busy
                        ? null
                        : () => _confirmDeleteCampaign(camp),
                  ),
                ],
              ),
            ),"""

new_camp_card = """            child: GlassCard(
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
            ),"""

if old_camp_card in content:
    content = content.replace(old_camp_card, new_camp_card)

# Replace the inner schedule item card:
old_sched_card = """            child: GlassCard(
              padding: const EdgeInsets.all(18),
              child: Row(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      color: sched.enabled
                          ? AppColors.indigo.withValues(alpha: 0.15)
                          : AppColors.textMuted.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Icon(
                      Icons.schedule_rounded,
                      color: sched.enabled
                          ? AppColors.cyan
                          : AppColors.textMuted,
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Text(
                              sched.name,
                              style: const TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w900,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 8,
                                vertical: 3,
                              ),
                              decoration: BoxDecoration(
                                color: AppColors.indigo.withValues(alpha: 0.15),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                sched.scheduleType.toUpperCase(),
                                style: const TextStyle(
                                  color: AppColors.cyan,
                                  fontSize: 11,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                            const SizedBox(width: 6),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 8,
                                vertical: 3,
                              ),
                              decoration: BoxDecoration(
                                color: sched.enabled
                                    ? AppColors.success.withValues(alpha: 0.15)
                                    : AppColors.warning.withValues(alpha: 0.15),
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                sched.enabled ? 'Active' : 'Disabled',
                                style: TextStyle(
                                  color: sched.enabled
                                      ? AppColors.success
                                      : AppColors.warning,
                                  fontSize: 11,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Time: ${sched.targetTime} • Next run: ${sched.nextRun}',
                          style: const TextStyle(
                            color: AppColors.textMuted,
                            fontSize: 12,
                          ),
                        ),
                        if (sched.lastRun.isNotEmpty)
                          Text(
                            'Last run: ${sched.lastRun} (${sched.lastResult})',
                            style: const TextStyle(
                              color: AppColors.textMuted,
                              fontSize: 11,
                            ),
                          ),
                      ],
                    ),
                  ),
                  OutlinedButton.icon(
                    onPressed: widget.busy
                        ? null
                        : () => widget.onRunSchedule(sched.id),
                    icon: const Icon(Icons.play_arrow_rounded, size: 18),
                    label: const Text('Run Now'),
                  ),
                  const SizedBox(width: 8),
                  IconButton(
                    icon: const Icon(Icons.edit_rounded, size: 18),
                    onPressed: widget.busy
                        ? null
                        : () => _showScheduleDialog(sched),
                  ),
                  IconButton(
                    icon: const Icon(
                      Icons.delete_outline_rounded,
                      size: 18,
                      color: AppColors.danger,
                    ),
                    onPressed: widget.busy
                        ? null
                        : () => widget.onDeleteSchedule(sched.id),
                  ),
                ],
              ),
            ),"""

new_sched_card = """            child: GlassCard(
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
            ),"""

if old_sched_card in content:
    content = content.replace(old_sched_card, new_sched_card)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated campaigns_page.dart successfully!")
