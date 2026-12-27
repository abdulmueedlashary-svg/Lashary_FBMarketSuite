import re

file_path = r'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/auto_reply_page.dart'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add omni_icons import if missing
if "import '../theme/omni_icons.dart';" not in content:
    content = content.replace("import '../theme/app_theme.dart';", "import '../theme/app_theme.dart';\nimport '../theme/omni_icons.dart';")

# 2. Replace Hero Card & TabBar
old_hero_and_tabs = """                  Row(
                    children: [
                      Container(
                        width: 44,
                        height: 44,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: AppColors.cyan.withValues(alpha: 0.14),
                          border: Border.all(color: AppColors.cyan.withValues(alpha: 0.3)),
                        ),
                        child: const Icon(Icons.smart_toy_rounded, color: AppColors.cyan, size: 24),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'AI Auto Reply & Lead Intelligence',
                              style: TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.w900,
                                color: isLight ? AppColors.lightTextPrimary : AppColors.textPrimary,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              'Context-aware conversational AI assistant with structured lead CRM pipeline & anti-ban safety.',
                              style: TextStyle(
                                fontSize: 11,
                                color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
                              ),
                            ),
                          ],
                        ),
                      ),
                      Wrap(
                        spacing: 10,
                        children: [
                          FilledButton.icon(
                            onPressed: widget.busy || _serviceRunning
                                ? null
                                : () async {
                                    final ok = await widget.onStart();
                                    if (ok) _loadData();
                                  },
                            style: FilledButton.styleFrom(
                              backgroundColor: AppColors.cyan,
                              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                            ),
                            icon: const Icon(Icons.play_arrow_rounded, size: 18, color: Colors.black),
                            label: const Text(
                              'Start AI Auto Reply',
                              style: TextStyle(fontWeight: FontWeight.w800, color: Colors.black),
                            ),
                          ),
                          OutlinedButton.icon(
                            onPressed: widget.busy || !_serviceRunning
                                ? null
                                : () async {
                                    final ok = await widget.onStop();
                                    if (ok) _loadData();
                                  },
                            style: OutlinedButton.styleFrom(
                              side: BorderSide(
                                color: _serviceRunning ? AppColors.danger : Colors.white24,
                              ),
                              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                            ),
                            icon: const Icon(Icons.stop_rounded, size: 18, color: AppColors.danger),
                            label: const Text(
                              'Stop Service',
                              style: TextStyle(fontWeight: FontWeight.w700, color: AppColors.danger),
                            ),
                          ),
                          IconButton(
                            onPressed: _loadData,
                            icon: const Icon(Icons.refresh_rounded),
                            tooltip: 'Refresh Workspace Feed',
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  const Divider(height: 1, color: AppColors.border),
                  const SizedBox(height: 12),
                  // Live Telemetry KPI Chips
                  Wrap(
                    spacing: 18,
                    runSpacing: 8,
                    children: [
                      _statusPill(
                        'Service Status',
                        _serviceRunning ? 'Active Polling' : 'Idle',
                        _serviceRunning ? AppColors.success : AppColors.textMuted,
                      ),
                      _statusPill(
                        'Replies Today',
                        '$_todayReplies',
                        AppColors.cyan,
                      ),
                      _statusPill(
                        'Active Profiles',
                        '${widget.accounts.length}',
                        AppColors.warning,
                      ),
                      _statusPill(
                        'AI Engine',
                        'Gemini 1.5 Flash (Free Tier)',
                        const Color(0xFFFCD34D),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Tabs Navigation Header
            Container(
              decoration: BoxDecoration(
                color: isLight ? Colors.white : AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
              ),
              child: TabBar(
                controller: _tabController,
                indicatorColor: AppColors.cyan,
                labelColor: AppColors.cyan,
                unselectedLabelColor: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
                labelStyle: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12),
                tabs: const [
                  Tab(icon: Icon(Icons.dashboard_rounded, size: 16), text: 'Dashboard & Feed'),
                  Tab(icon: Icon(Icons.chat_bubble_outline_rounded, size: 16), text: 'Conversations & Review'),
                  Tab(icon: Icon(Icons.filter_alt_rounded, size: 16), text: 'Lead Pipeline (CRM)'),
                  Tab(icon: Icon(Icons.storefront_rounded, size: 16), text: 'Account Profiles & Rules'),
                  Tab(icon: Icon(Icons.shield_rounded, size: 16), text: 'Safety & Settings'),
                ],
              ),
            ),"""

new_hero_and_tabs = """                  Row(
                    children: [
                      Container(
                        width: 30,
                        height: 30,
                        decoration: BoxDecoration(
                          color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: const Icon(PhosphorIcons.robot, color: OmniSellerBrand.orange, size: 16),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'AI Auto Reply & Lead Intelligence',
                              style: TextStyle(
                                fontSize: 14.5,
                                fontWeight: FontWeight.w700,
                                color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              'Context-aware conversational AI assistant with structured lead CRM pipeline & anti-ban safety.',
                              style: TextStyle(
                                fontSize: 11,
                                color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                              ),
                            ),
                          ],
                        ),
                      ),
                      Wrap(
                        spacing: 8,
                        children: [
                          FilledButton.icon(
                            onPressed: widget.busy || _serviceRunning
                                ? null
                                : () async {
                                    final ok = await widget.onStart();
                                    if (ok) _loadData();
                                  },
                            style: FilledButton.styleFrom(
                              backgroundColor: OmniSellerBrand.orange,
                              foregroundColor: Colors.white,
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                            icon: const Icon(PhosphorIcons.playCircle, size: 15),
                            label: const Text(
                              'Start AI Auto Reply',
                              style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12),
                            ),
                          ),
                          OutlinedButton.icon(
                            onPressed: widget.busy || !_serviceRunning
                                ? null
                                : () async {
                                    final ok = await widget.onStop();
                                    if (ok) _loadData();
                                  },
                            style: OutlinedButton.styleFrom(
                              side: BorderSide(
                                color: _serviceRunning ? OmniSellerDarkTokens.danger : (isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
                              ),
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                            icon: const Icon(PhosphorIcons.stopCircle, size: 15, color: OmniSellerDarkTokens.danger),
                            label: const Text(
                              'Stop Service',
                              style: TextStyle(fontWeight: FontWeight.w600, color: OmniSellerDarkTokens.danger, fontSize: 12),
                            ),
                          ),
                          IconButton(
                            onPressed: _loadData,
                            icon: const Icon(PhosphorIcons.arrowsClockwise, size: 16),
                            tooltip: 'Refresh Workspace Feed',
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Divider(height: 1, color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
                  const SizedBox(height: 10),
                  // Live Telemetry KPI Chips
                  Wrap(
                    spacing: 16,
                    runSpacing: 6,
                    children: [
                      _statusPill(
                        'Service Status',
                        _serviceRunning ? 'Active Polling' : 'Idle',
                        _serviceRunning ? OmniSellerDarkTokens.success : (isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted),
                      ),
                      _statusPill(
                        'Replies Today',
                        '$_todayReplies',
                        OmniSellerBrand.orange,
                      ),
                      _statusPill(
                        'Active Profiles',
                        '${widget.accounts.length}',
                        OmniSellerDarkTokens.warning,
                      ),
                      _statusPill(
                        'AI Engine',
                        'Gemini 1.5 Flash (Free Tier)',
                        const Color(0xFF60A5FA),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Tabs Navigation Header
            Container(
              decoration: BoxDecoration(
                color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surface,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
              ),
              child: TabBar(
                controller: _tabController,
                indicatorColor: OmniSellerBrand.orange,
                labelColor: OmniSellerBrand.orange,
                unselectedLabelColor: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                labelStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12),
                tabs: const [
                  Tab(icon: Icon(PhosphorIcons.squaresFour, size: 15), text: 'Dashboard & Feed'),
                  Tab(icon: Icon(PhosphorIcons.phoneCall, size: 15), text: 'Conversations & Review'),
                  Tab(icon: Icon(PhosphorIcons.users, size: 15), text: 'Lead Pipeline (CRM)'),
                  Tab(icon: Icon(PhosphorIcons.userCircle, size: 15), text: 'Account Profiles & Rules'),
                  Tab(icon: Icon(PhosphorIcons.shieldCheck, size: 15), text: 'Safety & Settings'),
                ],
              ),
            ),"""

assert old_hero_and_tabs in content, "old_hero_and_tabs not found!"
content = content.replace(old_hero_and_tabs, new_hero_and_tabs)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated auto_reply_page.dart successfully!")
