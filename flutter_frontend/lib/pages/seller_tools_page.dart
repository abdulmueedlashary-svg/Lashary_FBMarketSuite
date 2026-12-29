import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../theme/app_theme.dart';
import '../widgets/auto_clicker_view.dart';
import '../widgets/glass_card.dart';
import '../services/backend_service.dart';

/// Ultra AI Tools Hub for OmniSeller.
/// 1. Image Studio (1-to-N Unique Variation Generator & Duplicate Image Finder)
/// 2. Content Spinner (Spintax Generator, Fancy Unicode Fonts, Hashtag Generator)
/// 3. Proxy Gateway (Multi-threaded latency tester & IP egress verifier)
/// 4. Quality & Policy Scorer (Pre-flight listing health & shadowban policy checker)
/// 5. Anti-Detect Studio (Hardware fingerprint inspection & live rotation)
/// 6. Auto Clicker Studio (Precision ctypes mouse clicker with human jitter)
class SellerToolsPage extends StatefulWidget {
  const SellerToolsPage({
    super.key,
    required this.busy,
    this.backend,
    required this.onGenerateImageVariations,
    required this.onScanDuplicateImages,
    required this.onSpinSpintax,
    required this.onGenerateFancyFonts,
    required this.onTestProxies,
    required this.onScoreListing,
    required this.onGetFingerprint,
    required this.onRotateFingerprint,
  });

  final bool busy;
  final BackendClient? backend;
  final Future<Map<String, dynamic>> Function({required String sourceImage, int count, String? outputDir}) onGenerateImageVariations;
  final Future<Map<String, dynamic>> Function(String folderPath) onScanDuplicateImages;
  final Future<Map<String, dynamic>> Function({required String template, int count}) onSpinSpintax;
  final Future<Map<String, dynamic>> Function(String text) onGenerateFancyFonts;
  final Future<Map<String, dynamic>> Function(List<String> proxies) onTestProxies;
  final Future<Map<String, dynamic>> Function(Map<String, dynamic> listing) onScoreListing;
  final Future<Map<String, dynamic>> Function() onGetFingerprint;
  final Future<Map<String, dynamic>> Function([String accountId]) onRotateFingerprint;

  @override
  State<SellerToolsPage> createState() => _SellerToolsPageState();
}

class _SellerToolsPageState extends State<SellerToolsPage> with SingleTickerProviderStateMixin {
  late TabController _tabController;

  // TAB 1: Image Studio
  final TextEditingController _imgSourceCtrl = TextEditingController();
  final TextEditingController _imgCountCtrl = TextEditingController(text: '20');
  String _imgStatusText = '';
  bool _imgGenerating = false;
  final TextEditingController _dupFolderCtrl = TextEditingController();
  String _dupResultsText = '';
  bool _dupScanning = false;

  // TAB 2: Content Spinner
  final TextEditingController _spintaxInputCtrl = TextEditingController(
    text: '{Brand New|Mint Condition|High Quality} {Sofa|Couch|Living Room Set} available for {immediate pickup|fast local delivery}!',
  );
  String _spintaxOutputText = '';
  final TextEditingController _fontInputCtrl = TextEditingController();
  String _fontBold = '', _fontItalic = '', _fontMono = '';

  // TAB 3: Proxy Gateway
  final TextEditingController _proxiesInputCtrl = TextEditingController();
  List<Map<String, dynamic>> _proxyResults = [];
  bool _proxyTesting = false;

  // TAB 4: Quality & Policy Scorer
  final TextEditingController _scoreTitleCtrl = TextEditingController();
  final TextEditingController _scorePriceCtrl = TextEditingController();
  final TextEditingController _scoreDescCtrl = TextEditingController();
  Map<String, dynamic>? _scoreResult;
  bool _scoring = false;

  // TAB 5: Anti-Detect Studio
  Map<String, dynamic>? _fingerprint;
  bool _loadingFp = false;

  // TAB 7: Shadowban Radar
  final TextEditingController _radarQueryCtrl = TextEditingController();
  List<Map<String, dynamic>> _radarAudits = [];
  Map<String, dynamic>? _radarSummary;
  bool _radarRunning = false;
  String? _radarError;

  // TAB 8: Lead Recovery
  List<Map<String, dynamic>> _recoveryThreads = [];
  bool _recoveryRunning = false;
  String? _recoveryError;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: widget.backend != null ? 8 : 5, vsync: this);
    _loadFingerprint();
    if (widget.backend != null) {
      _loadGhostingAudits();
      _loadRecoveryThreads();
    }
  }

  @override
  void dispose() {
    _tabController.dispose();
    _imgSourceCtrl.dispose();
    _imgCountCtrl.dispose();
    _dupFolderCtrl.dispose();
    _spintaxInputCtrl.dispose();
    _fontInputCtrl.dispose();
    _proxiesInputCtrl.dispose();
    _scoreTitleCtrl.dispose();
    _scorePriceCtrl.dispose();
    _scoreDescCtrl.dispose();
    _radarQueryCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadFingerprint() async {
    setState(() => _loadingFp = true);
    try {
      final res = await widget.onGetFingerprint();
      if (mounted) {
        setState(() {
          _loadingFp = false;
          _fingerprint = res['fingerprint'] is Map ? Map<String, dynamic>.from(res['fingerprint']) : null;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _loadingFp = false);
    }
  }


  Future<void> _loadGhostingAudits() async {
    if (widget.backend == null) return;
    if (mounted) setState(() => _radarError = null);
    try {
      final res = await widget.backend!.get('/v1/ghosting/audits');
      final sum = await widget.backend!.get('/v1/ghosting/summary');
      if (mounted) {
        setState(() {
          _radarAudits = (res['audits'] as List?)?.map((e) => Map<String, dynamic>.from(e as Map)).toList() ?? [];
          _radarSummary = sum['summary'] is Map ? Map<String, dynamic>.from(sum['summary']) : null;
          _radarError = null;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() => _radarError = 'Failed to load shadowban audits: $e');
      }
    }
  }

  Future<void> _runLiveShadowbanAudit() async {
    if (widget.backend == null) return;
    setState(() => _radarRunning = true);
    try {
      final res = await widget.backend!.postTask('/v1/ghosting/audit-live', {
        'search_query': _radarQueryCtrl.text.trim(),
        'max_check': 5,
      });
      if (res['ok'] == false) {
        throw StateError(
          res['message']?.toString() ?? res['error']?.toString() ?? 'Audit failed',
        );
      }
      if (mounted) {
        if (res['audits'] is List) {
          _radarAudits = (res['audits'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
        }
        if (res['summary'] is Map) {
          _radarSummary = Map<String, dynamic>.from(res['summary']);
        }
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(res['message']?.toString() ?? 'Shadowban diagnostic finished successfully.'),
            backgroundColor: AppColors.success,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Audit failed: $e'), backgroundColor: AppColors.danger),
        );
      }
    } finally {
      if (mounted) setState(() => _radarRunning = false);
    }
  }

  Future<void> _remediateGhosted(String listingId) async {
    if (widget.backend == null) return;
    try {
      final res = await widget.backend!.post('/v1/ghosting/remediate', {'listing_id': listingId});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(res['message']?.toString() ?? 'Mutated clone created and scheduled for relist!'),
            backgroundColor: AppColors.success,
          ),
        );
        _loadGhostingAudits();
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Remediation error: $e'), backgroundColor: AppColors.danger),
        );
      }
    }
  }

  Future<void> _loadRecoveryThreads() async {
    if (widget.backend == null) return;
    if (mounted) setState(() => _recoveryError = null);
    try {
      final res = await widget.backend!.get('/v1/recovery/threads');
      if (mounted && res['threads'] is List) {
        setState(() {
          _recoveryThreads = (res['threads'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
          _recoveryError = null;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() => _recoveryError = 'Failed to load lead recovery queue: $e');
      }
    }
  }

  Future<void> _dispatchRecoveryTouchesLive() async {
    if (widget.backend == null) return;
    setState(() => _recoveryRunning = true);
    try {
      final res = await widget.backend!.postTask('/v1/recovery/dispatch-live', {'max_dispatches': 5});
      if (res['ok'] == false) {
        throw StateError(
          res['message']?.toString() ?? res['error']?.toString() ?? 'Dispatch failed',
        );
      }
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(res['message']?.toString() ?? 'Dispatched graduated re-engagement touches.'),
            backgroundColor: AppColors.success,
          ),
        );
        _loadRecoveryThreads();
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Touch dispatch error: $e'), backgroundColor: AppColors.danger),
        );
      }
    } finally {
      if (mounted) setState(() => _recoveryRunning = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Top Header Card
            GlassCard(
              child: Row(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: AppColors.primary.withValues(alpha: 0.14),
                      border: Border.all(color: AppColors.primary.withValues(alpha: 0.3)),
                    ),
                    child: const Icon(Icons.auto_awesome_rounded, color: AppColors.primary, size: 24),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Ultra AI Tools Hub',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w900,
                            color: isLight ? AppColors.lightTextPrimary : AppColors.textPrimary,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          'AI image variation synthesizer, duplicate hash detector, Spintax generator, proxy gateway, and policy health scorer.',
                          style: TextStyle(
                            fontSize: 11,
                            color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Tabs Header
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
                tabs: [
                  const Tab(icon: Icon(Icons.photo_library_rounded, size: 16), text: 'Image Studio'),
                  const Tab(icon: Icon(Icons.text_fields_rounded, size: 16), text: 'Content Spinner'),
                  const Tab(icon: Icon(Icons.language_rounded, size: 16), text: 'Proxy Gateway'),
                  const Tab(icon: Icon(Icons.fact_check_rounded, size: 16), text: 'Policy Scorer'),
                  const Tab(icon: Icon(Icons.security_rounded, size: 16), text: 'Anti-Detect'),
                  if (widget.backend != null) ...[
                    const Tab(icon: Icon(Icons.ads_click_rounded, size: 16), text: 'Auto Clicker'),
                    const Tab(icon: Icon(Icons.radar_rounded, size: 16), text: 'Shadowban Radar'),
                    const Tab(icon: Icon(Icons.mark_chat_unread_rounded, size: 16), text: 'Lead Recovery'),
                  ],
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Tabs Content
            SizedBox(
              height: 760,
              child: TabBarView(
                controller: _tabController,
                children: [
                  _buildImageStudioTab(isLight),
                  _buildContentSpinnerTab(isLight),
                  _buildProxyGatewayTab(isLight),
                  _buildPolicyScorerTab(isLight),
                  _buildAntiDetectTab(isLight),
                  if (widget.backend != null) ...[
                    AutoClickerView(backend: widget.backend!),
                    _buildShadowbanRadarTab(isLight),
                    _buildLeadRecoveryTab(isLight),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  // --- TAB 1: Image Studio ---
  Widget _buildImageStudioTab(bool isLight) {
    return ListView(
      children: [
        // 1-to-N Variation Generator Card
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                '1-to-N Unique Image Variation Generator',
                style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 4),
              const Text(
                'Generate up to 100 visually identical yet computationally unique variations from 1 photo. Strips all EXIF camera/GPS tracking and shifts micro-color hashes to defeat Facebook duplicate image blocks.',
                style: TextStyle(fontSize: 11, color: AppColors.textMuted),
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _imgSourceCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Source Image Path',
                        hintText: 'Select image (JPG, PNG, WebP)...',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  OutlinedButton.icon(
                    onPressed: () async {
                      final res = await FilePicker.pickFiles(
                        type: FileType.custom,
                        allowedExtensions: ['jpg', 'jpeg', 'png', 'webp'],
                      );
                      if (res.isNotEmpty && res.first.path != null) {
                        setState(() => _imgSourceCtrl.text = res.first.path!);
                      }
                    },
                    icon: const Icon(Icons.folder_open_rounded, size: 16),
                    label: const Text('Browse'),
                  ),
                  const SizedBox(width: 12),
                  SizedBox(
                    width: 100,
                    child: TextField(
                      controller: _imgCountCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(
                        labelText: 'Count',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              FilledButton.icon(
                onPressed: _imgGenerating
                    ? null
                    : () async {
                        final src = _imgSourceCtrl.text.trim();
                        if (src.isEmpty) return;
                        setState(() {
                          _imgGenerating = true;
                          _imgStatusText = 'Synthesizing unique image variations...';
                        });
                        try {
                          final count = int.tryParse(_imgCountCtrl.text) ?? 20;
                          final res = await widget.onGenerateImageVariations(sourceImage: src, count: count);
                          setState(() {
                            _imgGenerating = false;
                            final list = (res['variants'] as List?) ?? [];
                            _imgStatusText = 'Successfully created ${list.length} unique image variants in:\n${res['output_dir']}';
                          });
                        } catch (e) {
                          setState(() {
                            _imgGenerating = false;
                            _imgStatusText = 'Error generating variations: $e';
                          });
                        }
                      },
                icon: const Icon(Icons.auto_fix_high_rounded, size: 16),
                label: Text(_imgGenerating ? 'Generating...' : 'Generate Variations Now'),
              ),
              if (_imgStatusText.isNotEmpty) ...[
                const SizedBox(height: 8),
                Text(
                  _imgStatusText,
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    color: !_imgStatusText.startsWith('Error') ? AppColors.success : AppColors.cyan,
                  ),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 14),

        // Duplicate Image Detector Card
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Duplicate Image Detector (Perceptual dHash)',
                style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 4),
              const Text(
                'Scan a listing photos directory to discover duplicate or near-identical images before posting.',
                style: TextStyle(fontSize: 11, color: AppColors.textMuted),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _dupFolderCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Images Directory',
                        hintText: 'Select folder to scan...',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  OutlinedButton.icon(
                    onPressed: () async {
                      // ignore: deprecated_member_use
                      final path = await FilePicker.getDirectoryPath();
                      if (path != null) {
                        setState(() => _dupFolderCtrl.text = path);
                      }
                    },
                    icon: const Icon(Icons.folder_open_rounded, size: 16),
                    label: const Text('Select Folder'),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.icon(
                    onPressed: _dupScanning
                        ? null
                        : () async {
                            final folder = _dupFolderCtrl.text.trim();
                            if (folder.isEmpty) return;
                            setState(() {
                              _dupScanning = true;
                              _dupResultsText = 'Scanning image hashes...';
                            });
                            try {
                              final res = await widget.onScanDuplicateImages(folder);
                              final clusters = Map<String, dynamic>.from(res['clusters'] ?? {});
                              final scanned = res['scanned'] ?? 0;
                              setState(() {
                                _dupScanning = false;
                                if (clusters.isEmpty) {
                                  _dupResultsText = 'Clean Scan: Checked $scanned images. Zero duplicates detected.';
                                } else {
                                  _dupResultsText = 'Found ${clusters.length} duplicate cluster(s) among $scanned images.\n';
                                  clusters.forEach((k, v) {
                                    _dupResultsText += '• Cluster $k (${(v as List).length} matching items)\n';
                                  });
                                }
                              });
                            } catch (e) {
                              setState(() {
                                _dupScanning = false;
                                _dupResultsText = 'Error scanning duplicates: $e';
                              });
                            }
                          },
                    icon: const Icon(Icons.scanner_rounded, size: 16),
                    label: Text(_dupScanning ? 'Scanning...' : 'Scan Duplicates'),
                  ),
                ],
              ),
              if (_dupResultsText.isNotEmpty) ...[
                const SizedBox(height: 10),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: Colors.black26,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: AppColors.border),
                  ),
                  child: Text(_dupResultsText, style: const TextStyle(fontSize: 11, fontFamily: 'monospace')),
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }

  // --- TAB 2: Content Spinner ---
  Widget _buildContentSpinnerTab(bool isLight) {
    return ListView(
      children: [
        // Spintax Card
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Spintax Description & Title Spinner',
                style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 4),
              const Text(
                'Paste templates using standard {Option A|Option B|Option C} format to generate hundreds of distinct listings.',
                style: TextStyle(fontSize: 11, color: AppColors.textMuted),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: _spintaxInputCtrl,
                maxLines: 3,
                decoration: const InputDecoration(border: OutlineInputBorder()),
              ),
              const SizedBox(height: 10),
              FilledButton.icon(
                onPressed: () async {
                  final tmpl = _spintaxInputCtrl.text.trim();
                  if (tmpl.isEmpty) return;
                  final res = await widget.onSpinSpintax(template: tmpl, count: 10);
                  final list = (res['variations'] as List?) ?? [];
                  setState(() {
                    _spintaxOutputText = list.map((v) => '• $v').join('\n\n');
                  });
                },
                icon: const Icon(Icons.shuffle_rounded, size: 16),
                label: const Text('Spin 10 Variations'),
              ),
              if (_spintaxOutputText.isNotEmpty) ...[
                const SizedBox(height: 10),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: Colors.black26,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: AppColors.border),
                  ),
                  child: Text(_spintaxOutputText, style: const TextStyle(fontSize: 11)),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 14),

        // Fancy Unicode Styler Card
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Fancy Unicode Font Styler',
                style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 4),
              const Text(
                'Generate attention-grabbing Marketplace title styles (𝗕𝗼𝗹𝗱, 𝘐𝘵𝘢𝘭𝘪𝘤, 𝙼𝚘𝚗𝚘𝚜𝚙𝚊𝚌𝚎) that bypass filter flags.',
                style: TextStyle(fontSize: 11, color: AppColors.textMuted),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: _fontInputCtrl,
                decoration: const InputDecoration(
                  labelText: 'Text to style (e.g. Free Local Delivery / 50% Off)',
                  border: OutlineInputBorder(),
                ),
                onChanged: (val) async {
                  if (val.trim().isEmpty) {
                    setState(() {
                      _fontBold = '';
                      _fontItalic = '';
                      _fontMono = '';
                    });
                    return;
                  }
                  final res = await widget.onGenerateFancyFonts(val);
                  setState(() {
                    _fontBold = res['bold'] ?? '';
                    _fontItalic = res['italic'] ?? '';
                    _fontMono = res['monospace'] ?? '';
                  });
                },
              ),
              if (_fontBold.isNotEmpty) ...[
                const SizedBox(height: 12),
                _fontCopyRow('𝗕𝗼𝗹𝗱 Style', _fontBold),
                const SizedBox(height: 6),
                _fontCopyRow('𝘐𝘵𝘢𝘭𝘪𝘤 Style', _fontItalic),
                const SizedBox(height: 6),
                _fontCopyRow('𝙼𝚘𝚗𝚘𝚜𝚙𝚊𝚌𝚎 Style', _fontMono),
              ],
            ],
          ),
        ),
      ],
    );
  }

  Widget _fontCopyRow(String label, String value) {
    return Row(
      children: [
        SizedBox(width: 110, child: Text(label, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700))),
        Expanded(child: Text(value, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: AppColors.cyan))),
        IconButton(
          onPressed: () {
            Clipboard.setData(ClipboardData(text: value));
            ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Copied: $value')));
          },
          icon: const Icon(Icons.copy_rounded, size: 16),
          tooltip: 'Copy to Clipboard',
        ),
      ],
    );
  }

  // --- TAB 3: Proxy Gateway ---
  Widget _buildProxyGatewayTab(bool isLight) {
    return ListView(
      children: [
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Multi-Threaded Proxy Latency Gateway',
                style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 4),
              const Text(
                'Verify HTTP, HTTPS, SOCKS4, and SOCKS5 proxies against live endpoints to test latency and confirm egress IP.',
                style: TextStyle(fontSize: 11, color: AppColors.textMuted),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: _proxiesInputCtrl,
                maxLines: 4,
                decoration: const InputDecoration(
                  labelText: 'Proxy List (one per line)',
                  hintText: 'host:port:user:pass\nsocks5://user:pass@host:port',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 10),
              FilledButton.icon(
                onPressed: _proxyTesting
                    ? null
                    : () async {
                        final lines = _proxiesInputCtrl.text
                            .split('\n')
                            .map((l) => l.trim())
                            .where((l) => l.isNotEmpty)
                            .toList();
                        if (lines.isEmpty) return;
                        setState(() => _proxyTesting = true);
                        try {
                          final res = await widget.onTestProxies(lines);
                          setState(() {
                            _proxyTesting = false;
                            _proxyResults = List<Map<String, dynamic>>.from(
                              (res['results'] as List?)?.map((x) => Map<String, dynamic>.from(x)) ?? [],
                            );
                          });
                        } catch (_) {
                          setState(() => _proxyTesting = false);
                        }
                      },
                icon: const Icon(Icons.network_check_rounded, size: 16),
                label: Text(_proxyTesting ? 'Testing Proxies...' : 'Test All Proxies'),
              ),
              const SizedBox(height: 14),
              if (_proxyResults.isNotEmpty)
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: DataTable(
                    columns: const [
                      DataColumn(label: Text('Status')),
                      DataColumn(label: Text('Protocol')),
                      DataColumn(label: Text('Host')),
                      DataColumn(label: Text('Port')),
                      DataColumn(label: Text('Latency')),
                      DataColumn(label: Text('Egress IP / Error')),
                    ],
                    rows: _proxyResults.map((r) {
                      final ok = r['is_working'] == true;
                      return DataRow(
                        cells: [
                          DataCell(Text(ok ? 'ONLINE' : 'OFFLINE', style: TextStyle(fontWeight: FontWeight.w800, color: ok ? AppColors.success : AppColors.danger, fontSize: 11))),
                          DataCell(Text('${r['protocol']}'.toUpperCase(), style: const TextStyle(fontSize: 11))),
                          DataCell(Text('${r['host']}', style: const TextStyle(fontSize: 11))),
                          DataCell(Text('${r['port']}', style: const TextStyle(fontSize: 11))),
                          DataCell(Text('${r['latency_ms'] ?? '--'} ms', style: const TextStyle(fontSize: 11))),
                          DataCell(Text(ok ? '${r['egress_ip']}' : '${r['error']}', style: const TextStyle(fontSize: 11))),
                        ],
                      );
                    }).toList(),
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }

  // --- TAB 4: Policy Scorer ---
  Widget _buildPolicyScorerTab(bool isLight) {
    return ListView(
      children: [
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Listing Quality & Policy Compliance Scorer',
                style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 4),
              const Text(
                'Pre-flight check your listing content against Facebook Marketplace algorithmic rules, spam words, and shadowban triggers.',
                style: TextStyle(fontSize: 11, color: AppColors.textMuted),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    flex: 3,
                    child: TextField(
                      controller: _scoreTitleCtrl,
                      decoration: const InputDecoration(labelText: 'Title', border: OutlineInputBorder()),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    flex: 1,
                    child: TextField(
                      controller: _scorePriceCtrl,
                      decoration: const InputDecoration(labelText: 'Price', border: OutlineInputBorder()),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              TextField(
                controller: _scoreDescCtrl,
                maxLines: 3,
                decoration: const InputDecoration(labelText: 'Product Description', border: OutlineInputBorder()),
              ),
              const SizedBox(height: 10),
              FilledButton.icon(
                onPressed: _scoring
                    ? null
                    : () async {
                        setState(() => _scoring = true);
                        try {
                          final res = await widget.onScoreListing({
                            'title': _scoreTitleCtrl.text,
                            'price': _scorePriceCtrl.text,
                            'description': _scoreDescCtrl.text,
                            'images': ['sample.jpg'],
                          });
                          setState(() {
                            _scoring = false;
                            _scoreResult = res;
                          });
                        } catch (_) {
                          setState(() => _scoring = false);
                        }
                      },
                icon: const Icon(Icons.analytics_rounded, size: 16),
                label: Text(_scoring ? 'Analyzing...' : 'Analyze Content Quality'),
              ),
              if (_scoreResult != null) ...[
                const SizedBox(height: 14),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: Colors.black26,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: AppColors.cyan.withValues(alpha: 0.3)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Overall Quality Score: ${_scoreResult!['score'] ?? 0}/100 — Status: ${_scoreResult!['status'] ?? 'UNKNOWN'}',
                        style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: AppColors.cyan),
                      ),
                      const SizedBox(height: 8),
                      if ((_scoreResult!['flags'] as List?)?.isNotEmpty == true) ...[
                        const Text('Flagged Triggers:', style: TextStyle(fontWeight: FontWeight.w800, color: AppColors.danger, fontSize: 12)),
                        ...(_scoreResult!['flags'] as List).map((f) => Text('• $f', style: const TextStyle(fontSize: 11))),
                        const SizedBox(height: 6),
                      ],
                      if ((_scoreResult!['suggestions'] as List?)?.isNotEmpty == true) ...[
                        const Text('Recommendations:', style: TextStyle(fontWeight: FontWeight.w800, color: AppColors.warning, fontSize: 12)),
                        ...(_scoreResult!['suggestions'] as List).map((s) => Text('• $s', style: const TextStyle(fontSize: 11))),
                      ],
                      if ((_scoreResult!['flags'] as List?)?.isEmpty == true && (_scoreResult!['suggestions'] as List?)?.isEmpty == true)
                        const Text('Flawless: Content adheres to all Facebook Marketplace algorithmic guidelines.', style: TextStyle(color: AppColors.success, fontWeight: FontWeight.w700)),
                    ],
                  ),
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }

  // --- TAB 5: Anti-Detect Studio ---
  Widget _buildAntiDetectTab(bool isLight) {
    if (_loadingFp) {
      return const Center(child: CircularProgressIndicator());
    }
    final fp = _fingerprint ?? {};
    return ListView(
      children: [
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    'Hardware & Browser Fingerprint Studio',
                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
                  ),
                  FilledButton.icon(
                    onPressed: () async {
                      final res = await widget.onRotateFingerprint();
                      if (res['fingerprint'] is Map) {
                        setState(() => _fingerprint = Map<String, dynamic>.from(res['fingerprint']));
                      }
                    },
                    icon: const Icon(Icons.casino_rounded, size: 16),
                    label: const Text('Generate Rotated Fingerprint'),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              const Text(
                'CDP hardware canvas perturbation, WebGL context spoofing, and randomized audio buffer noise to bypass Meta bot-detection heuristics.',
                style: TextStyle(fontSize: 11, color: AppColors.textMuted),
              ),
              const SizedBox(height: 14),
              Wrap(
                spacing: 12,
                runSpacing: 10,
                children: [
                  _fpItem('GPU Vendor', '${fp['webgl_vendor'] ?? 'Google Inc. (NVIDIA)'}'),
                  _fpItem('GPU Renderer', '${fp['webgl_renderer'] ?? 'ANGLE Direct3D11'}' ),
                  _fpItem('Screen Resolution', '${fp['viewport_width'] ?? 1920}x${fp['viewport_height'] ?? 1080}'),
                  _fpItem('CPU Cores / Concurrency', '${fp['hardware_concurrency'] ?? 8} Cores'),
                  _fpItem('Device Memory', '${fp['device_memory'] ?? 16} GB RAM'),
                  _fpItem('Canvas Noise Seed', '${fp['canvas_noise_seed'] ?? 0.81923}'),
                  _fpItem('AudioContext Seed', '${fp['audio_noise_seed'] ?? 0.19827}'),
                  _fpItem('WebRTC Shield', 'Active (IP Leaks Blocked)'),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _fpItem(String label, String value) {
    return Container(
      width: 250,
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: Colors.black26,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(fontSize: 10, color: AppColors.textMuted, fontWeight: FontWeight.w700)),
          const SizedBox(height: 3),
          Text(value, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: AppColors.cyan)),
        ],
      ),
    );
  }

  // --- TAB 7: Shadowban Radar ---
  Widget _buildShadowbanRadarTab(bool isLight) {
    final sum = _radarSummary ?? {};
    final total = sum['total_listings_audited'] ?? _radarAudits.length;
    final healthy = sum['healthy_indexed_count'] ?? _radarAudits.where((a) => a['is_indexed'] == true).length;
    final ghosted = sum['ghosted_shadowbanned_count'] ?? _radarAudits.where((a) => a['is_indexed'] == false).length;
    final score = sum['health_score_pct'] ?? (total > 0 ? (healthy / total * 100).round() : 100);

    return ListView(
      children: [
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    'Shadowban & Public Indexation Radar',
                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
                  ),
                  FilledButton.icon(
                    onPressed: _radarRunning ? null : _runLiveShadowbanAudit,
                    style: FilledButton.styleFrom(backgroundColor: AppColors.cyan, foregroundColor: Colors.black),
                    icon: _radarRunning
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.black))
                        : const Icon(Icons.radar_rounded, size: 16),
                    label: Text(_radarRunning ? 'Auditing...' : 'Run Public Index Diagnostic'),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              const Text(
                'Performs live unauthenticated queries against Facebook Marketplace search to verify if your listings are publicly indexed. Detects silent shadowbans (0 views) and triggers 1-click mutated relist.',
                style: TextStyle(fontSize: 11, color: AppColors.textMuted),
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _radarQueryCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Search Query or Specific Listing Title',
                        hintText: 'e.g. Living Room Sofa or leave blank to audit all active drafts...',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              // KPI Row
              Row(
                children: [
                  Expanded(child: _kpiBox('Total Audited', '$total', isLight)),
                  const SizedBox(width: 8),
                  Expanded(child: _kpiBox('Healthy (Indexed)', '$healthy', isLight, color: const Color(0xFF10B981))),
                  const SizedBox(width: 8),
                  Expanded(child: _kpiBox('Shadowbanned', '$ghosted', isLight, color: ghosted > 0 ? const Color(0xFFEF4444) : null)),
                  const SizedBox(width: 8),
                  Expanded(child: _kpiBox('Visibility Score', '$score%', isLight, color: AppColors.cyan)),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        // Audits List Card
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Listing Visibility Audit Results', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w800)),
              const SizedBox(height: 10),
              if (_radarError != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Text(_radarError!, style: const TextStyle(fontSize: 12, color: AppColors.danger)),
                ),
              if (_radarAudits.isEmpty)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 24),
                  child: Center(
                    child: Text('No audits yet. Click "Run Public Index Diagnostic" to verify active listings.', style: TextStyle(fontSize: 12, color: AppColors.textMuted)),
                  ),
                )
              else
                ..._radarAudits.map((audit) {
                  final bool indexed = audit['is_indexed'] == true;
                  final String title = audit['title']?.toString() ?? 'Listing';
                  final String lid = audit['listing_id']?.toString() ?? '';
                  final String loc = audit['location']?.toString() ?? 'Local';
                  final int views = (audit['organic_impressions'] as num?)?.toInt() ?? 0;
                  final bool remediated = audit['remediation_status'] == 'mutated_relisted';

                  return Container(
                    margin: const EdgeInsets.only(bottom: 8),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Colors.black12,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          indexed ? Icons.check_circle_rounded : Icons.warning_rounded,
                          color: indexed ? const Color(0xFF10B981) : const Color(0xFFEF4444),
                          size: 20,
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(title, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                              const SizedBox(height: 3),
                              Text('$loc • Public Views: $views', style: const TextStyle(fontSize: 10.5, color: AppColors.textMuted)),
                            ],
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                          decoration: BoxDecoration(
                            color: (indexed ? const Color(0xFF10B981) : const Color(0xFFEF4444)).withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(5),
                          ),
                          child: Text(
                            indexed ? 'INDEXED' : 'GHOSTED',
                            style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: indexed ? const Color(0xFF10B981) : const Color(0xFFEF4444)),
                          ),
                        ),
                        if (!indexed) ...[
                          const SizedBox(width: 8),
                          FilledButton.icon(
                            onPressed: remediated ? null : () => _remediateGhosted(lid),
                            style: FilledButton.styleFrom(
                              backgroundColor: OmniSellerBrand.orange,
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                            ),
                            icon: const Icon(Icons.auto_fix_high_rounded, size: 14),
                            label: Text(remediated ? 'Relisted' : '1-Click Clone Recovery', style: const TextStyle(fontSize: 10.5)),
                          ),
                        ],
                      ],
                    ),
                  );
                }),
            ],
          ),
        ),
      ],
    );
  }

  // --- TAB 8: Lead Recovery ---
  Widget _buildLeadRecoveryTab(bool isLight) {
    return ListView(
      children: [
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    '3-Touch Cold Lead Recovery Retargeter',
                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800),
                  ),
                  FilledButton.icon(
                    onPressed: _recoveryRunning ? null : _dispatchRecoveryTouchesLive,
                    style: FilledButton.styleFrom(backgroundColor: OmniSellerBrand.orange),
                    icon: _recoveryRunning
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Icon(Icons.send_rounded, size: 16),
                    label: Text(_recoveryRunning ? 'Dispatching...' : 'Dispatch Pending Touches Now'),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              const Text(
                'Automatically revives cold marketplace buyer threads where leads ghosted after price quotes. Sends graduated touches at 2 hours (Friendly Check-in), 24 hours (Priority Hold), and 48 hours (Final Closing Call).',
                style: TextStyle(fontSize: 11, color: AppColors.textMuted),
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(child: _kpiBox('Monitored Leads', '${_recoveryThreads.length}', isLight)),
                  const SizedBox(width: 8),
                  Expanded(child: _kpiBox('Touch 1 (2h)', '${_recoveryThreads.where((t) => t['current_touch'] == 1).length}', isLight)),
                  const SizedBox(width: 8),
                  Expanded(child: _kpiBox('Touch 2 (24h)', '${_recoveryThreads.where((t) => t['current_touch'] == 2).length}', isLight)),
                  const SizedBox(width: 8),
                  Expanded(child: _kpiBox('Touch 3 (48h)', '${_recoveryThreads.where((t) => t['current_touch'] == 3).length}', isLight, color: OmniSellerBrand.orange)),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Active Re-Engagement Pipeline', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w800)),
              const SizedBox(height: 10),
              if (_recoveryError != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Text(_recoveryError!, style: const TextStyle(fontSize: 12, color: AppColors.danger)),
                ),
              if (_recoveryThreads.isEmpty)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 24),
                  child: Center(
                    child: Text('No cold lead threads currently queued for retargeting.', style: TextStyle(fontSize: 12, color: AppColors.textMuted)),
                  ),
                )
              else
                ..._recoveryThreads.map((thread) {
                  final String name = thread['buyer_name']?.toString() ?? 'Buyer';
                  final String product = thread['product_title']?.toString() ?? 'Item';
                  final int touch = (thread['current_touch'] as num?)?.toInt() ?? 0;
                  final String status = thread['status']?.toString() ?? 'pending';

                  final touchLabels = ['Due: Touch 1 (2h)', 'Sent: Touch 1 (2h)', 'Sent: Touch 2 (24h)', 'Sent: Touch 3 (Final)'];
                  final touchLabel = touch < touchLabels.length ? touchLabels[touch] : 'Completed';

                  return Container(
                    margin: const EdgeInsets.only(bottom: 8),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Colors.black12,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
                    ),
                    child: Row(
                      children: [
                        const Icon(Icons.mark_chat_unread_rounded, color: AppColors.cyan, size: 20),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(name, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                              const SizedBox(height: 2),
                              Text('Inquired on: $product', style: const TextStyle(fontSize: 10.5, color: AppColors.textMuted)),
                            ],
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                          decoration: BoxDecoration(
                            color: AppColors.cyan.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(5),
                          ),
                          child: Text(touchLabel, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: AppColors.cyan)),
                        ),
                        const SizedBox(width: 8),
                        Text(status.toUpperCase(), style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: AppColors.textMuted)),
                      ],
                    ),
                  );
                }),
            ],
          ),
        ),
      ],
    );
  }

  Widget _kpiBox(String title, String value, bool isLight, {Color? color}) {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 12),
      decoration: BoxDecoration(
        color: isLight ? Colors.white70 : Colors.black26,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: const TextStyle(fontSize: 10, color: AppColors.textMuted, fontWeight: FontWeight.w600)),
          const SizedBox(height: 4),
          Text(value, style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: color ?? (isLight ? AppColors.lightTextPrimary : AppColors.textPrimary))),
        ],
      ),
    );
  }

}
