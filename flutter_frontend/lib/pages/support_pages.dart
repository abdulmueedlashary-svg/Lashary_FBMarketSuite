import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../widgets/glass_card.dart';

class LogsPage extends StatefulWidget {
  const LogsPage({super.key, required this.onLoad, this.onOpenFolder});
  final Future<List<String>> Function() onLoad;
  final VoidCallback? onOpenFolder;

  @override
  State<LogsPage> createState() => _LogsPageState();
}

class _LogsPageState extends State<LogsPage> {
  List<String> lines = const [];
  bool loading = false;
  String error = '';
  String searchQuery = '';
  String filterLevel = 'all';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      error = '';
    });
    try {
      lines = await widget.onLoad();
    } catch (_) {
      error = 'Logs could not be loaded.';
    }
    if (mounted) setState(() => loading = false);
  }

  List<String> get _filteredLines {
    var result = lines;
    if (filterLevel == 'errors') {
      result = result
          .where(
            (line) =>
                line.toLowerCase().contains('error') ||
                line.toLowerCase().contains('fail') ||
                line.toLowerCase().contains('exception'),
          )
          .toList();
    } else if (filterLevel == 'warnings') {
      result = result
          .where(
            (line) =>
                line.toLowerCase().contains('warn') ||
                line.toLowerCase().contains('attention'),
          )
          .toList();
    } else if (filterLevel == 'automation') {
      result = result
          .where(
            (line) =>
                line.toLowerCase().contains('automation') ||
                line.toLowerCase().contains('marketplace') ||
                line.toLowerCase().contains('runner') ||
                line.toLowerCase().contains('draft'),
          )
          .toList();
    }

    if (searchQuery.isNotEmpty) {
      final q = searchQuery.toLowerCase();
      result = result.where((line) => line.toLowerCase().contains(q)).toList();
    }
    return result;
  }

  void _copyLogs() {
    final text = _filteredLines.join('\n');
    Clipboard.setData(ClipboardData(text: text));
    ScaffoldMessenger.of(context).hideCurrentSnackBar();
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Redacted logs copied to clipboard.'),
        backgroundColor: AppColors.success,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final displayed = _filteredLines;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(26),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Application Logs',
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const SizedBox(height: 7),
                    const Text(
                      'A bounded, automatically redacted support log stream. Passwords & tokens are strictly masked.',
                    ),
                  ],
                ),
              ),
              OutlinedButton.icon(
                onPressed: () => UrlLauncherService.openLogsFolder(),
                icon: const Icon(Icons.folder_open_rounded, size: 16),
                label: const Text('Open Logs Folder'),
              ),
              const SizedBox(width: 8),
              OutlinedButton.icon(
                onPressed: lines.isEmpty ? null : _copyLogs,
                icon: const Icon(Icons.copy_rounded, size: 16),
                label: const Text('Copy Logs'),
              ),
              const SizedBox(width: 8),
              IconButton(
                onPressed: loading ? null : _load,
                tooltip: 'Refresh logs',
                icon: const Icon(Icons.refresh_rounded),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: TextField(
                  decoration: InputDecoration(
                    hintText: 'Search logs...',
                    prefixIcon: const Icon(Icons.search_rounded),
                    suffixIcon: searchQuery.isNotEmpty
                        ? IconButton(
                            icon: const Icon(Icons.clear_rounded, size: 16),
                            onPressed: () => setState(() => searchQuery = ''),
                          )
                        : null,
                    isDense: true,
                  ),
                  onChanged: (v) => setState(() => searchQuery = v.trim()),
                ),
              ),
              const SizedBox(width: 12),
              Wrap(
                spacing: 8,
                children: [
                  ChoiceChip(
                    label: const Text('All'),
                    selected: filterLevel == 'all',
                    onSelected: (_) => setState(() => filterLevel = 'all'),
                  ),
                  ChoiceChip(
                    label: const Text('Automation'),
                    selected: filterLevel == 'automation',
                    onSelected: (_) =>
                        setState(() => filterLevel = 'automation'),
                  ),
                  ChoiceChip(
                    label: const Text('Warnings'),
                    selected: filterLevel == 'warnings',
                    onSelected: (_) => setState(() => filterLevel = 'warnings'),
                  ),
                  ChoiceChip(
                    label: const Text('Errors'),
                    selected: filterLevel == 'errors',
                    onSelected: (_) => setState(() => filterLevel = 'errors'),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 16),
          GlassCard(
            padding: const EdgeInsets.all(16),
            child: displayed.isEmpty
                ? const Padding(
                    padding: EdgeInsets.all(32),
                    child: Center(
                      child: Text('No log entries match the current filter.'),
                    ),
                  )
                : ListView.builder(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    itemCount: displayed.length,
                    itemBuilder: (context, index) {
                      final line = displayed[index];
                      Color color = AppColors.textSecondary;
                      final l = line.toLowerCase();
                      if (l.contains('error') || l.contains('fail') || l.contains('exception')) {
                        color = AppColors.danger;
                      } else if (l.contains('warn') || l.contains('attention')) {
                        color = AppColors.warning;
                      } else if (l.contains('success') || l.contains('connected')) {
                        color = AppColors.success;
                      }
                      return Padding(
                        padding: const EdgeInsets.symmetric(vertical: 2),
                        child: SelectableText(
                          line,
                          style: TextStyle(
                            fontFamily: 'Consolas',
                            fontSize: 12,
                            color: color,
                          ),
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}

class HelpPage extends StatelessWidget {
  const HelpPage({super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final headingColor = isLight ? AppColors.lightTextPrimary : AppColors.textPrimary;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(26),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 1000),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Help & Support Center',
              style: theme.textTheme.headlineLarge,
            ),
            const SizedBox(height: 7),
            const Text(
              'Official developer contact, documentation, troubleshooting, and official channels.',
            ),
            const SizedBox(height: 22),

            // Developer Info Card
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        width: 44,
                        height: 44,
                        decoration: BoxDecoration(
                          color: const Color(0xFF536DFF),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: const Icon(
                          Icons.support_agent_rounded,
                          size: 24,
                          color: Colors.white,
                        ),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Lashary Softwares Official Support',
                              style: TextStyle(
                                fontSize: 17,
                                fontWeight: FontWeight.w900,
                                color: headingColor,
                              ),
                            ),
                            Text(
                              'Developed by Abdul Mueed Lashary & Aswad Ammar Lashary',
                              style: TextStyle(
                                color: AppColors.textMuted,
                                fontSize: 12,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  const Divider(color: AppColors.border),
                  const SizedBox(height: 14),

                  // Developers Showcase Cards with Real Photos
                  Wrap(
                    spacing: 14,
                    runSpacing: 12,
                    children: [
                      _DevAvatarCard(
                        name: 'Abdul Mueed Lashary',
                        role: 'Lead Architect & Co-Founder',
                        imageAsset: 'assets/brand/abdul_avatar.jpg',
                        color: AppColors.cyan,
                      ),
                      _DevAvatarCard(
                        name: 'Aswad Ammar Lashary',
                        role: 'Co-Developer & Support Lead',
                        imageAsset: 'assets/brand/aswad_avatar.png',
                        color: AppColors.violet,
                      ),
                    ],
                  ),
                  const SizedBox(height: 18),

                  // Contact Actions Grid
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    children: [
                      _ContactActionChip(
                        icon: Icons.email_rounded,
                        label: 'abdulmueedlashary@gmail.com',
                        color: AppColors.cyan,
                        onTap: () => UrlLauncherService.openEmail(
                          'abdulmueedlashary@gmail.com',
                        ),
                      ),
                      _ContactActionChip(
                        icon: Icons.chat_rounded,
                        label: 'WhatsApp: +92 334 788 1924',
                        color: AppColors.success,
                        onTap: () =>
                            UrlLauncherService.openWhatsApp('923347881924'),
                      ),
                      _ContactActionChip(
                        icon: Icons.chat_outlined,
                        label: 'WhatsApp 2: +92 371 043 4552',
                        color: AppColors.success,
                        onTap: () =>
                            UrlLauncherService.openWhatsApp('923710434552'),
                      ),
                      _ContactActionChip(
                        icon: Icons.business_rounded,
                        label: 'Developer: lasharysoftwares.online',
                        color: AppColors.violet,
                        onTap: () => UrlLauncherService.openBrowser(
                          'https://lasharysoftwares.online',
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 20),

                  // Social Channels Row
                  Text(
                    'Follow Official Channels:',
                    style: TextStyle(
                      fontWeight: FontWeight.w800,
                      fontSize: 13,
                      color: headingColor,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 10,
                    runSpacing: 8,
                    children: [
                      OutlinedButton.icon(
                        onPressed: () => UrlLauncherService.openBrowser(
                          'https://lasharyfbmarketsuite.pages.dev',
                        ),
                        icon: const Icon(
                          Icons.language_rounded,
                          color: AppColors.cyan,
                          size: 18,
                        ),
                        label: const Text('Official Website'),
                      ),
                      OutlinedButton.icon(
                        onPressed: () => UrlLauncherService.openBrowser(
                          'https://lasharysoftwares.online',
                        ),
                        icon: const Icon(
                          Icons.business_rounded,
                          color: AppColors.violet,
                          size: 18,
                        ),
                        label: const Text('Developer Website'),
                      ),
                      OutlinedButton.icon(
                        onPressed: () => UrlLauncherService.openUrl(
                          'https://youtube.com/@lasharysoftwares',
                        ),
                        icon: const Icon(
                          Icons.play_circle_fill_rounded,
                          color: Color(0xFFFF0000),
                          size: 18,
                        ),
                        label: const Text('YouTube'),
                      ),
                      OutlinedButton.icon(
                        onPressed: () => UrlLauncherService.openUrl(
                          'https://www.facebook.com/share/1FKbh53VjD/',
                        ),
                        icon: const Icon(
                          Icons.facebook_rounded,
                          color: AppColors.primary,
                          size: 18,
                        ),
                        label: const Text('Facebook'),
                      ),
                      OutlinedButton.icon(
                        onPressed: () => UrlLauncherService.openUrl(
                          'https://www.instagram.com/lashary_softwares',
                        ),
                        icon: const Icon(
                          Icons.camera_alt_rounded,
                          color: Color(0xFFE4405F),
                          size: 18,
                        ),
                        label: const Text('Instagram'),
                      ),
                      OutlinedButton.icon(
                        onPressed: () => UrlLauncherService.openUrl(
                          'https://www.tiktok.com/@lashary_softwares',
                        ),
                        icon: const Icon(
                          Icons.music_note_rounded,
                          color: Color(0xFF00F2FE),
                          size: 18,
                        ),
                        label: const Text('TikTok'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // Operational Guide Card
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.menu_book_rounded, color: OmniSellerBrand.orange, size: 20),
                      const SizedBox(width: 10),
                      Text(
                        'OmniSeller Operational Manual & Speed Guide',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w900,
                          color: headingColor,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Text(
                    'Quick-Start 4-Step Listing Workflow:',
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w700,
                      color: headingColor,
                    ),
                  ),
                  const SizedBox(height: 6),
                  const Text(
                    '1. Accounts: Add your Facebook profiles in the Accounts tab. Each profile runs in its own isolated browser directory.\n'
                    '2. Product Folders: In Item Listings, enter your products or use the State Distributor to paste locations across folders.\n'
                    '3. Speed Engine: Choose "FB Thunder Blazing Fast Listings" or "FB Turbo Multi-Tab Direct Listing" for maximum speed.\n'
                    '4. Launch: Click Start Automation. The bot opens parallel tabs, saves drafts concurrently, sets locations, and publishes in ~1 minute per ID.',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      height: 1.6,
                      fontSize: 13,
                    ),
                  ),
                  const SizedBox(height: 14),
                  const Divider(color: AppColors.border),
                  const SizedBox(height: 12),
                  Text(
                    'Thunder Blast 50x Ultra-Speed Features:',
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w700,
                      color: headingColor,
                    ),
                  ),
                  const SizedBox(height: 6),
                  const Text(
                    '• Zero Typing Delays: Eliminates slow letter-by-letter typing. Text fields are filled instantly via direct DOM dispatch.\n'
                    '• 20-Tab Parallel Concurrency: Multi-tab worker pool launches and drafts up to 20 listings at once.\n'
                    '• Instantaneous Location Injection: Fast in-state geolocation resolution with 0.0s delay between tab advances.\n'
                    '• Anti-Stutter Resource Protection: Automatically blocks heavy background videos and tracking beacons to save 60% CPU and RAM.',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      height: 1.6,
                      fontSize: 13,
                    ),
                  ),
                  const SizedBox(height: 14),
                  const Divider(color: AppColors.border),
                  const SizedBox(height: 12),
                  Text(
                    'Safe Operation & Account Protection:',
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w700,
                      color: headingColor,
                    ),
                  ),
                  const SizedBox(height: 6),
                  const Text(
                    '• Isolated Containers: Passwords and session cookies are secured with Windows DPAPI encryption inside independent containers.\n'
                    '• Proxy Separation: Assign unique proxies to each Facebook account to prevent cross-account association.\n'
                    '• Checkpoints: If Facebook triggers a security verification or CAPTCHA, solve it directly in the open browser container.\n'
                    '• Full Manual: Read the comprehensive User Manual and setup guides in docs/USER_MANUAL_GUIDE.md.',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      height: 1.6,
                      fontSize: 13,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ContactActionChip extends StatelessWidget {
  const _ContactActionChip({
    required this.icon,
    required this.label,
    required this.color,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final Color color;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => InkWell(
    onTap: onTap,
    borderRadius: BorderRadius.circular(12),
    child: Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 16, color: color),
          const SizedBox(width: 8),
          Text(
            label,
            style: TextStyle(
              color: color,
              fontSize: 12,
              fontWeight: FontWeight.w700,
            ),
          ),
        ],
      ),
    ),
  );
}

class _DevAvatarCard extends StatelessWidget {
  const _DevAvatarCard({
    required this.name,
    required this.role,
    required this.imageAsset,
    required this.color,
  });

  final String name;
  final String role;
  final String imageAsset;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: isLight ? OmniSellerLightTokens.surfaceInset : Colors.white.withValues(alpha: 0.04),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: isLight ? OmniSellerLightTokens.border : color.withValues(alpha: 0.35)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              border: Border.all(color: color, width: 2),
              boxShadow: [
                BoxShadow(
                  color: color.withValues(alpha: isLight ? 0.15 : 0.3),
                  blurRadius: 10,
                ),
              ],
            ),
            child: ClipOval(
              child: Image.asset(
                imageAsset,
                fit: BoxFit.cover,
                errorBuilder: (_, _, _) => CircleAvatar(
                  backgroundColor: color.withValues(alpha: 0.2),
                  child: Text(
                    name.split(' ').map((w) => w[0]).take(2).join(),
                    style: TextStyle(color: color, fontWeight: FontWeight.w800),
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                name,
                style: TextStyle(
                  color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                  fontSize: 13,
                  fontWeight: FontWeight.w800,
                ),
              ),
              Text(
                role,
                style: TextStyle(
                  color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                  fontSize: 11,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

