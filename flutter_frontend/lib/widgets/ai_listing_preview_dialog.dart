import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../theme/app_theme.dart';

enum AiListingPreviewMode {
  full,
  titles,
  description,
  tags,
  locations,
}

class AiListingPreviewResult {
  final List<String> selectedTitles;
  final String primaryTitle;
  final String description;
  final List<String> tags;
  final String tagsString;
  final List<String> locations;
  final String locationsString;
  final String price;
  final String model;
  final int latencyMs;

  const AiListingPreviewResult({
    this.selectedTitles = const [],
    this.primaryTitle = '',
    this.description = '',
    this.tags = const [],
    this.tagsString = '',
    this.locations = const [],
    this.locationsString = '',
    this.price = '',
    this.model = '',
    this.latencyMs = 0,
  });
}

class AiListingPreviewDialog extends StatefulWidget {
  const AiListingPreviewDialog({
    super.key,
    this.mode = AiListingPreviewMode.full,
    required this.seedTitle,
    this.category = 'Miscellaneous',
    this.condition = 'New',
    this.existingDesc = '',
    this.existingTags = '',
    this.existingLocations = '',
    this.targetCity = 'Dallas, TX',
    this.initialPrice = '',
    this.onGenerateFullPreview,
    this.onGenerateTitles,
    this.onGenerateLocations,
    this.onGenerateDescription,
    this.onGenerateTags,
  });

  final AiListingPreviewMode mode;
  final String seedTitle;
  final String category;
  final String condition;
  final String existingDesc;
  final String existingTags;
  final String existingLocations;
  final String targetCity;
  final String initialPrice;

  final Future<Map<String, dynamic>?> Function({
    required String subject,
    String category,
    String condition,
    String existingDesc,
    int count,
    String targetCity,
    String price,
  })? onGenerateFullPreview;

  final Future<Map<String, dynamic>?> Function(
    String seedTitle,
    String category, [
    int count,
    String targetCity,
  ])? onGenerateTitles;

  final Future<Map<String, dynamic>?> Function(
    String seedTitle,
    String category, [
    int count,
    String targetCity,
  ])? onGenerateLocations;

  final Future<String?> Function(
    String seedTitle,
    String category,
    String condition, [
    String existingDesc,
  ])? onGenerateDescription;

  final Future<String?> Function(
    String title,
    String category,
  )? onGenerateTags;

  static const categories = [
    'Tools',
    'Furniture',
    'Household',
    'Garden',
    'Appliances',
    'Video Games',
    'Books, Movies & Music',
    'Clothing & Accessories',
    'Electronics & Computers',
    'Cell Phones',
    'Toys & Games',
    'Baby & Kids',
    'Sports & Outdoors',
    'Auto Parts',
    'Musical Instruments',
    'Antiques & Collectibles',
    'Garage Sale',
    'Miscellaneous',
    'Housing / Rentals',
  ];

  static const conditions = [
    'New',
    'Used - Like New',
    'Used - Good',
    'Used - Fair',
  ];

  static const popularMetros = [
    'Dallas, TX',
    'Miami, FL',
    'Houston, TX',
    'Los Angeles, CA',
    'Chicago, IL',
    'Atlanta, GA',
    'Phoenix, AZ',
    'Orlando, FL',
    'Tampa, FL',
    'Charlotte, NC',
    'Las Vegas, NV',
    'Austin, TX',
    'New York, NY',
    'Seattle, WA',
    'Denver, CO',
    'San Antonio, TX',
    'San Diego, CA',
    'Nashville, TN',
    'Custom City...',
  ];

  @override
  State<AiListingPreviewDialog> createState() => _AiListingPreviewDialogState();
}

class _AiListingPreviewDialogState extends State<AiListingPreviewDialog>
    with SingleTickerProviderStateMixin {
  bool _loading = false;
  bool _hasGenerated = false;
  bool _showContextEditor = false;
  bool _priceSuggesting = false;
  String _statusText = 'Contacting Google Gemini AI...';
  String? _errorMessage;

  String _activeModel = '';
  int _latencyMs = 0;

  // Context input controllers & state
  late final TextEditingController _seedTitleCtrl;
  late String _selectedCategory;
  late String _selectedCondition;
  late final TextEditingController _seedNotesCtrl;
  late final TextEditingController _priceCtrl;
  late String _selectedMetro;
  late final TextEditingController _customMetroCtrl;
  int _selectedListingCount = 10;

  // Generated data lists & states
  final List<String> _titles = [];
  final Set<int> _selectedTitleIndices = {};
  int _primaryTitleIndex = 0;

  final TextEditingController _descCtrl = TextEditingController();
  final List<String> _tags = [];
  final List<String> _locations = [];
  final Set<int> _selectedLocationIndices = {};

  late TabController _tabController;

  @override
  void initState() {
    super.initState();
    final tabCount = widget.mode == AiListingPreviewMode.full ? 5 : 1;
    _tabController = TabController(length: tabCount, vsync: this);

    _seedTitleCtrl = TextEditingController(text: widget.seedTitle);
    _selectedCategory = widget.category.isNotEmpty ? widget.category : 'Miscellaneous';
    _selectedCondition = widget.condition.isNotEmpty ? widget.condition : 'New';
    _seedNotesCtrl = TextEditingController(text: widget.existingDesc);
    _priceCtrl = TextEditingController(text: widget.initialPrice);

    final rawTarget = widget.targetCity.trim();
    if (AiListingPreviewDialog.popularMetros.contains(rawTarget)) {
      _selectedMetro = rawTarget;
      _customMetroCtrl = TextEditingController();
    } else if (rawTarget.isNotEmpty) {
      _selectedMetro = 'Custom City...';
      _customMetroCtrl = TextEditingController(text: rawTarget);
    } else {
      _selectedMetro = 'Dallas, TX';
      _customMetroCtrl = TextEditingController();
    }

    final hasSeed = widget.seedTitle.trim().isNotEmpty &&
        widget.seedTitle.trim().toLowerCase() != widget.category.trim().toLowerCase() &&
        widget.seedTitle.trim().toLowerCase() != 'miscellaneous';

    if (hasSeed || widget.mode != AiListingPreviewMode.full) {
      _loading = true;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _executeGeneration();
      });
    } else {
      _loading = false;
      _hasGenerated = false;
      _showContextEditor = true;
    }
  }

  @override
  void dispose() {
    _tabController.dispose();
    _seedTitleCtrl.dispose();
    _seedNotesCtrl.dispose();
    _priceCtrl.dispose();
    _customMetroCtrl.dispose();
    _descCtrl.dispose();
    super.dispose();
  }

  String get _effectiveTargetCity {
    if (_selectedMetro == 'Custom City...') {
      final custom = _customMetroCtrl.text.trim();
      return custom.isNotEmpty ? custom : 'Dallas, TX';
    }
    return _selectedMetro;
  }

  Future<void> _suggestPriceWithAi() async {
    final effectiveSubject = _seedTitleCtrl.text.trim().isNotEmpty
        ? _seedTitleCtrl.text.trim()
        : _selectedCategory;
    if (widget.onGenerateFullPreview == null) return;
    setState(() => _priceSuggesting = true);
    try {
      final data = await widget.onGenerateFullPreview!(
        subject: effectiveSubject,
        category: _selectedCategory,
        condition: _selectedCondition,
        existingDesc: _seedNotesCtrl.text.trim(),
        count: 5,
        targetCity: _effectiveTargetCity,
      );
      if (mounted && data != null && data['price'] != null && data['price'].toString().isNotEmpty) {
        setState(() {
          _priceCtrl.text = data['price'].toString().replaceAll(RegExp(r'[^0-9]'), '');
        });
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Price suggestion failed: $e'), backgroundColor: AppColors.danger),
        );
      }
    } finally {
      if (mounted) setState(() => _priceSuggesting = false);
    }
  }

  Future<void> _executeGeneration() async {
    final effectiveSubject = _seedTitleCtrl.text.trim().isNotEmpty
        ? _seedTitleCtrl.text.trim()
        : _selectedCategory;
    final effectiveCity = _effectiveTargetCity;

    setState(() {
      _loading = true;
      _errorMessage = null;
      _statusText = 'Analyzing "$effectiveSubject" targeting $effectiveCity with Google Gemini...';
    });

    try {
      if (widget.mode == AiListingPreviewMode.full) {
        await _generateFull(
          subject: effectiveSubject,
          targetCity: effectiveCity,
          category: _selectedCategory,
          condition: _selectedCondition,
          notes: _seedNotesCtrl.text.trim(),
          price: _priceCtrl.text.trim(),
          count: _selectedListingCount,
        );
        _hasGenerated = true;
      } else if (widget.mode == AiListingPreviewMode.titles) {
        await _generateTitlesOnly();
        _hasGenerated = true;
      } else if (widget.mode == AiListingPreviewMode.description) {
        await _generateDescriptionOnly();
        _hasGenerated = true;
      } else if (widget.mode == AiListingPreviewMode.tags) {
        await _generateTagsOnly();
        _hasGenerated = true;
      } else if (widget.mode == AiListingPreviewMode.locations) {
        await _generateLocationsOnly(targetCity: effectiveCity);
        _hasGenerated = true;
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _errorMessage = e.toString().replaceFirst('Exception: ', '');
          _loading = false;
        });
      }
    }
  }

  Future<void> _generateFull({
    required String subject,
    required String targetCity,
    required String category,
    required String condition,
    required String notes,
    required String price,
    required int count,
  }) async {
    if (widget.onGenerateFullPreview == null) {
      throw Exception('Full AI preview handler is not wired in current context.');
    }

    setState(() => _statusText = 'Synthesizing high-CTR titles, bulleted copy, 20 tags & $targetCity suburbs...');
    final data = await widget.onGenerateFullPreview!(
      subject: subject,
      category: category,
      condition: condition,
      existingDesc: notes,
      count: count,
      targetCity: targetCity,
      price: price,
    );

    if (data == null || data['ok'] != true) {
      final msg = data?['message'] ?? data?['error'] ?? 'AI generation returned empty response.';
      throw Exception(msg);
    }

    final rawTitles = (data['titles'] as List? ?? []).map((e) => e.toString().trim()).where((e) => e.isNotEmpty).toList();
    final rawDesc = (data['description'] ?? '').toString().trim();
    final rawTagsList = (data['tags_list'] as List? ?? []).map((e) => e.toString().trim()).where((e) => e.isNotEmpty).toList();
    final rawLocsList = (data['locations_list'] as List? ?? []).map((e) => e.toString().trim()).where((e) => e.isNotEmpty).toList();
    final rawPrice = (data['price'] ?? (price.isNotEmpty ? price : '50')).toString().trim();

    if (mounted) {
      setState(() {
        _activeModel = (data['model'] ?? 'gemini-flash-lite-latest').toString();
        _latencyMs = int.tryParse('${data['latency_ms']}') ?? 0;

        _titles.clear();
        _titles.addAll(rawTitles);
        _selectedTitleIndices.clear();
        for (var i = 0; i < _titles.length; i++) {
          _selectedTitleIndices.add(i);
        }
        _primaryTitleIndex = 0;

        _descCtrl.text = rawDesc;

        _tags.clear();
        _tags.addAll(rawTagsList.take(20));

        _locations.clear();
        _locations.addAll(rawLocsList);
        _selectedLocationIndices.clear();
        for (var i = 0; i < _locations.length; i++) {
          _selectedLocationIndices.add(i);
        }

        if (rawPrice.isNotEmpty) {
          _priceCtrl.text = rawPrice;
        }

        _loading = false;
        _showContextEditor = false;
      });
    }
  }

  Future<void> _generateTitlesOnly() async {
    if (widget.onGenerateTitles == null) {
      throw Exception('Titles AI handler is not wired in current context.');
    }

    setState(() => _statusText = 'Generating 10 high-CTR Facebook Marketplace titles with Gemini...');
    final data = await widget.onGenerateTitles!(
      widget.seedTitle.isNotEmpty ? widget.seedTitle : widget.category,
      widget.category,
      10,
    );

    if (data == null || data['ok'] != true) {
      final msg = data?['message'] ?? data?['error'] ?? 'Failed to generate AI titles.';
      throw Exception(msg);
    }

    final rawTitles = (data['titles'] as List? ?? []).map((e) => e.toString().trim()).where((e) => e.isNotEmpty).toList();

    if (mounted) {
      setState(() {
        _activeModel = (data['model'] ?? 'gemini-flash-lite-latest').toString();
        _latencyMs = int.tryParse('${data['latency_ms']}') ?? 0;

        _titles.clear();
        _titles.addAll(rawTitles);
        _selectedTitleIndices.clear();
        for (var i = 0; i < _titles.length; i++) {
          _selectedTitleIndices.add(i);
        }
        _primaryTitleIndex = 0;
        _loading = false;
      });
    }
  }

  Future<void> _generateDescriptionOnly() async {
    if (widget.onGenerateDescription == null) {
      throw Exception('Description AI handler is not wired in current context.');
    }

    setState(() => _statusText = 'Drafting high-converting bulleted description with Gemini...');
    final stopwatch = Stopwatch()..start();
    final text = await widget.onGenerateDescription!(
      widget.seedTitle.isNotEmpty ? widget.seedTitle : widget.category,
      widget.category,
      widget.condition,
      widget.existingDesc,
    );
    stopwatch.stop();

    if (text == null || text.trim().isEmpty) {
      throw Exception('AI description generation failed or returned empty text.');
    }

    if (mounted) {
      setState(() {
        _activeModel = 'Google Gemini AI';
        _latencyMs = stopwatch.elapsedMilliseconds;
        _descCtrl.text = text.trim();
        _loading = false;
      });
    }
  }

  Future<void> _generateTagsOnly() async {
    if (widget.onGenerateTags == null) {
      throw Exception('Tags AI handler is not wired in current context.');
    }

    setState(() => _statusText = 'Generating 20 high-volume search tags with Gemini...');
    final stopwatch = Stopwatch()..start();
    final text = await widget.onGenerateTags!(
      widget.seedTitle.isNotEmpty ? widget.seedTitle : widget.category,
      widget.category,
    );
    stopwatch.stop();

    if (text == null || text.trim().isEmpty) {
      throw Exception('AI tag generation failed or returned empty text.');
    }

    final tagsList = text
        .split(RegExp(r'[,;\n]'))
        .map((t) => t.trim().replaceAll('#', '').toLowerCase())
        .where((t) => t.isNotEmpty)
        .toSet()
        .take(20)
        .toList();

    if (mounted) {
      setState(() {
        _activeModel = 'Google Gemini AI';
        _latencyMs = stopwatch.elapsedMilliseconds;
        _tags.clear();
        _tags.addAll(tagsList);
        _loading = false;
      });
    }
  }

  Future<void> _generateLocationsOnly({String? targetCity}) async {
    if (widget.onGenerateLocations == null) {
      throw Exception('Locations AI handler is not wired in current context.');
    }

    final effectiveCity = (targetCity != null && targetCity.trim().isNotEmpty)
        ? targetCity.trim()
        : _effectiveTargetCity;

    setState(() => _statusText = 'Analyzing demographic demand across $effectiveCity suburbs & metro areas...');
    final data = await widget.onGenerateLocations!(
      widget.seedTitle.isNotEmpty ? widget.seedTitle : widget.category,
      widget.category,
      10,
      effectiveCity,
    );

    if (data == null || data['ok'] != true) {
      final msg = data?['message'] ?? data?['error'] ?? 'Failed to generate target locations.';
      throw Exception(msg);
    }

    final rawLocs = (data['locations'] as List? ?? []).map((e) => e.toString().trim()).where((e) => e.isNotEmpty).toList();

    if (mounted) {
      setState(() {
        _activeModel = (data['model'] ?? 'gemini-flash-lite-latest').toString();
        _latencyMs = int.tryParse('${data['latency_ms']}') ?? 0;
        _locations.clear();
        _locations.addAll(rawLocs);
        _selectedLocationIndices.clear();
        for (var i = 0; i < _locations.length; i++) {
          _selectedLocationIndices.add(i);
        }
        _loading = false;
      });
    }
  }

  void _applyAndClose() {
    final chosenTitles = _titles.asMap().entries
        .where((e) => _selectedTitleIndices.contains(e.key))
        .map((e) => e.value)
        .toList();

    final primary = _titles.isNotEmpty && _primaryTitleIndex < _titles.length
        ? _titles[_primaryTitleIndex]
        : (chosenTitles.isNotEmpty ? chosenTitles.first : widget.seedTitle);

    final chosenLocs = _locations.asMap().entries
        .where((e) => _selectedLocationIndices.contains(e.key))
        .map((e) => e.value)
        .toList();

    final result = AiListingPreviewResult(
      selectedTitles: chosenTitles,
      primaryTitle: primary,
      description: _descCtrl.text.trim(),
      tags: List<String>.from(_tags),
      tagsString: _tags.join(', '),
      locations: chosenLocs,
      locationsString: chosenLocs.join('\n'),
      price: _priceCtrl.text.trim(),
      model: _activeModel,
      latencyMs: _latencyMs,
    );

    Navigator.of(context).pop(result);
  }

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final dialogBg = isDark ? AppColors.surface : AppColors.lightSurface;
    final borderColor = isDark ? AppColors.borderStrong : AppColors.lightBorderStrong;
    final textColor = isDark ? AppColors.textPrimary : AppColors.lightTextPrimary;
    final textMuted = isDark ? AppColors.textMuted : AppColors.lightTextMuted;

    final headerTitle = switch (widget.mode) {
      AiListingPreviewMode.full => 'Ultra AI Listing Studio',
      AiListingPreviewMode.titles => 'Real AI Titles Generator',
      AiListingPreviewMode.description => 'Real AI Formatted Description',
      AiListingPreviewMode.tags => 'Real AI 20 SEO Tags',
      AiListingPreviewMode.locations => 'Real AI Target Market Cities',
    };

    return Dialog(
      backgroundColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
      child: Container(
        width: 820,
        height: 680,
        decoration: BoxDecoration(
          color: dialogBg,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: borderColor, width: 1.5),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withValues(alpha: 0.35),
              blurRadius: 36,
              offset: const Offset(0, 16),
            ),
          ],
        ),
        child: Column(
          children: [
            // Top Header Bar with Live Telemetry
            _buildHeader(context, headerTitle, textColor, textMuted),

            const Divider(height: 1, color: AppColors.border),

            // Main Content Area
            Expanded(
              child: _loading
                  ? _buildLoadingView(textColor, textMuted)
                  : (_errorMessage != null
                      ? _buildErrorView(textColor, textMuted)
                      : _buildStudioView(textColor, textMuted, isDark)),
            ),

            const Divider(height: 1, color: AppColors.border),

            // Bottom Action Bar
            _buildBottomBar(textColor, textMuted),
          ],
        ),
      ),
    );
  }

  Widget _buildHeader(
    BuildContext context,
    String title,
    Color textColor,
    Color textMuted,
  ) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: OmniSellerBrand.orange,
              borderRadius: BorderRadius.circular(10),
            ),
            child: const Icon(Icons.auto_awesome_rounded, color: Colors.white, size: 20),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Row(
                  children: [
                    Text(
                      title,
                      style: TextStyle(
                        color: textColor,
                        fontSize: 16,
                        fontWeight: FontWeight.w800,
                        letterSpacing: -0.2,
                      ),
                    ),
                    const SizedBox(width: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                      decoration: BoxDecoration(
                        color: AppColors.success.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(6),
                        border: Border.all(color: AppColors.success.withValues(alpha: 0.3)),
                      ),
                      child: const Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.check_circle_rounded, color: AppColors.success, size: 12),
                          SizedBox(width: 4),
                          Text(
                            'LIVE GEMINI AI',
                            style: TextStyle(
                              color: AppColors.success,
                              fontSize: 10,
                              fontWeight: FontWeight.w900,
                              letterSpacing: 0.5,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  'Item: "${widget.seedTitle.isNotEmpty ? widget.seedTitle : widget.category}" • Category: ${widget.category}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(color: textMuted, fontSize: 12),
                ),
              ],
            ),
          ),
          if (!_loading && _activeModel.isNotEmpty) ...[
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.05),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: AppColors.border),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.psychology_rounded, size: 14, color: AppColors.cyan),
                  const SizedBox(width: 6),
                  Text(
                    _activeModel,
                    style: TextStyle(
                      color: textColor,
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  if (_latencyMs > 0) ...[
                    const SizedBox(width: 6),
                    Text(
                      '• ${_latencyMs}ms',
                      style: const TextStyle(
                        color: AppColors.success,
                        fontSize: 11,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ],
              ),
            ),
            const SizedBox(width: 10),
          ],
          IconButton(
            onPressed: () => Navigator.of(context).pop(),
            icon: const Icon(Icons.close_rounded, size: 20),
            color: textMuted,
            splashRadius: 20,
            tooltip: 'Close Studio',
          ),
        ],
      ),
    );
  }

  Widget _buildLoadingView(Color textColor, Color textMuted) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: AppColors.cyan.withValues(alpha: 0.08),
              shape: BoxShape.circle,
              border: Border.all(color: AppColors.cyan.withValues(alpha: 0.25), width: 2),
            ),
            child: const SizedBox(
              width: 44,
              height: 44,
              child: CircularProgressIndicator(
                strokeWidth: 3.5,
                valueColor: AlwaysStoppedAnimation<Color>(AppColors.cyan),
              ),
            ),
          ),
          const SizedBox(height: 24),
          Text(
            'Live Gemini AI Generation in Progress',
            style: TextStyle(
              color: textColor,
              fontSize: 16,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 8),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 40),
            child: Text(
              _statusText,
              textAlign: TextAlign.center,
              style: TextStyle(color: textMuted, fontSize: 13),
            ),
          ),
          const SizedBox(height: 20),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.04),
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: AppColors.border),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.flash_on_rounded, color: AppColors.warning, size: 16),
                const SizedBox(width: 8),
                Text(
                  'Querying Google Gemini Neural Model in Real-Time',
                  style: TextStyle(color: textMuted, fontSize: 12, fontWeight: FontWeight.w500),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildErrorView(Color textColor, Color textMuted) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.danger.withValues(alpha: 0.1),
                shape: BoxShape.circle,
              ),
              child: const Icon(Icons.error_outline_rounded, color: AppColors.danger, size: 40),
            ),
            const SizedBox(height: 18),
            Text(
              'AI Generation Failed',
              style: TextStyle(
                color: textColor,
                fontSize: 17,
                fontWeight: FontWeight.w800,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              _errorMessage ?? 'Unknown error occurred while communicating with Gemini API.',
              textAlign: TextAlign.center,
              style: const TextStyle(color: AppColors.danger, fontSize: 13),
            ),
            const SizedBox(height: 24),
            ElevatedButton.icon(
              onPressed: _executeGeneration,
              icon: const Icon(Icons.refresh_rounded, size: 18),
              label: const Text('Try Again with Gemini'),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppColors.cyan,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStudioView(Color textColor, Color textMuted, bool isDark) {
    if (widget.mode != AiListingPreviewMode.full) {
      return Padding(
        padding: const EdgeInsets.all(20),
        child: switch (widget.mode) {
          AiListingPreviewMode.titles => _buildTitlesTab(textColor, textMuted, isDark),
          AiListingPreviewMode.description => _buildDescriptionTab(textColor, textMuted, isDark),
          AiListingPreviewMode.tags => _buildTagsTab(textColor, textMuted, isDark),
          AiListingPreviewMode.locations => _buildLocationsTab(textColor, textMuted, isDark),
          AiListingPreviewMode.full => const SizedBox.shrink(),
        },
      );
    }

    if (!_hasGenerated || _showContextEditor) {
      return _buildContextSetupView(textColor, textMuted, isDark);
    }

    return Column(
      children: [
        // Compact Context & Metro summary banner
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
          decoration: BoxDecoration(
            color: isDark ? const Color(0xFF131B2C) : const Color(0xFFEFF6FF),
            border: Border(
              bottom: BorderSide(
                color: isDark ? AppColors.border : AppColors.lightBorder,
              ),
            ),
          ),
          child: Row(
            children: [
              const Icon(Icons.auto_fix_high_rounded, size: 16, color: AppColors.cyan),
              const SizedBox(width: 8),
              Expanded(
                child: Text.rich(
                  TextSpan(
                    children: [
                      TextSpan(
                        text: _seedTitleCtrl.text.trim().isNotEmpty ? _seedTitleCtrl.text.trim() : _selectedCategory,
                        style: TextStyle(fontWeight: FontWeight.w700, color: textColor, fontSize: 12),
                      ),
                      TextSpan(
                        text: ' • $_selectedCategory • $_selectedCondition • \$${_priceCtrl.text.trim().isNotEmpty ? _priceCtrl.text.trim() : '50'} • Metro: ',
                        style: TextStyle(color: textMuted, fontSize: 12),
                      ),
                      TextSpan(
                        text: _effectiveTargetCity,
                        style: const TextStyle(fontWeight: FontWeight.w800, color: AppColors.cyan, fontSize: 12),
                      ),
                    ],
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(width: 10),
              OutlinedButton.icon(
                onPressed: () => setState(() => _showContextEditor = true),
                icon: const Icon(Icons.tune_rounded, size: 14),
                label: const Text('Change Context / Metro', style: TextStyle(fontSize: 11)),
                style: OutlinedButton.styleFrom(
                  visualDensity: VisualDensity.compact,
                  foregroundColor: AppColors.cyan,
                  side: const BorderSide(color: AppColors.cyan),
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
              ),
            ],
          ),
        ),

        // Tab Navigation Bar
        Container(
          color: isDark ? AppColors.surfaceStrong : AppColors.lightSurfaceLayer,
          child: TabBar(
            controller: _tabController,
            isScrollable: true,
            tabAlignment: TabAlignment.start,
            indicatorColor: AppColors.cyan,
            indicatorWeight: 3,
            labelColor: AppColors.cyan,
            unselectedLabelColor: textMuted,
            labelStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
            tabs: [
              Tab(
                icon: const Icon(Icons.title_rounded, size: 16),
                text: 'Titles (${_titles.length})',
              ),
              const Tab(
                icon: Icon(Icons.description_rounded, size: 16),
                text: 'Formatted Description',
              ),
              Tab(
                icon: const Icon(Icons.tag_rounded, size: 16),
                text: '20 SEO Tags (${_tags.length})',
              ),
              Tab(
                icon: const Icon(Icons.location_on_rounded, size: 16),
                text: 'Target Cities (${_locations.length})',
              ),
              const Tab(
                icon: Icon(Icons.attach_money_rounded, size: 16),
                text: 'Price Recommendation',
              ),
            ],
          ),
        ),

        // Tab Content Views
        Expanded(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: TabBarView(
              controller: _tabController,
              children: [
                _buildTitlesTab(textColor, textMuted, isDark),
                _buildDescriptionTab(textColor, textMuted, isDark),
                _buildTagsTab(textColor, textMuted, isDark),
                _buildLocationsTab(textColor, textMuted, isDark),
                _buildPriceTab(textColor, textMuted, isDark),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildContextSetupView(Color textColor, Color textMuted, bool isDark) {
    final cardBg = isDark ? AppColors.surfaceStrong : AppColors.lightSurfaceLayer;
    final borderColor = isDark ? AppColors.border : AppColors.lightBorder;

    return SingleChildScrollView(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header Banner
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: isDark ? const Color(0xFF161B26) : const Color(0xFFF1F5F9),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppColors.cyan.withValues(alpha: 0.3)),
            ),
            child: Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: AppColors.cyan.withValues(alpha: 0.15),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(Icons.psychology_rounded, color: AppColors.cyan, size: 22),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'AI Listing Context & Target City Targeting',
                        style: TextStyle(
                          color: textColor,
                          fontSize: 14,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        'Provide your seed product info, target metro, and base price. Gemini AI will synthesize high-CTR titles, clean bulleted copy, 20 SEO tags, and distribute your listings across top suburban buying markets.',
                        style: TextStyle(color: textMuted, fontSize: 11),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // Seed Product Name / Title
          Text('Seed Item / What are you selling? *', style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w700)),
          const SizedBox(height: 6),
          TextField(
            controller: _seedTitleCtrl,
            style: TextStyle(color: textColor, fontSize: 13),
            decoration: InputDecoration(
              hintText: 'e.g. iPhone 13 Pro Max 128GB Sierra Blue Unlocked, Milwaukee M18 Drill Kit...',
              hintStyle: TextStyle(color: textMuted.withValues(alpha: 0.6), fontSize: 12),
              filled: true,
              fillColor: cardBg,
              contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
              enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
              focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.cyan, width: 1.5)),
              prefixIcon: const Icon(Icons.shopping_bag_outlined, size: 18, color: AppColors.cyan),
            ),
            onChanged: (_) => setState(() {}),
          ),
          const SizedBox(height: 14),

          // Category & Condition
          Row(
            children: [
              Expanded(
                flex: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Category', style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 6),
                    DropdownButtonFormField<String>(
                      initialValue: AiListingPreviewDialog.categories.contains(_selectedCategory) ? _selectedCategory : 'Miscellaneous',
                      dropdownColor: cardBg,
                      style: TextStyle(color: textColor, fontSize: 13),
                      decoration: InputDecoration(
                        filled: true,
                        fillColor: cardBg,
                        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.cyan, width: 1.5)),
                      ),
                      items: AiListingPreviewDialog.categories.map((c) => DropdownMenuItem(value: c, child: Text(c, overflow: TextOverflow.ellipsis))).toList(),
                      onChanged: (val) {
                        if (val != null) setState(() => _selectedCategory = val);
                      },
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                flex: 2,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Condition', style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 6),
                    DropdownButtonFormField<String>(
                      initialValue: AiListingPreviewDialog.conditions.contains(_selectedCondition) ? _selectedCondition : 'New',
                      dropdownColor: cardBg,
                      style: TextStyle(color: textColor, fontSize: 13),
                      decoration: InputDecoration(
                        filled: true,
                        fillColor: cardBg,
                        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.cyan, width: 1.5)),
                      ),
                      items: AiListingPreviewDialog.conditions.map((c) => DropdownMenuItem(value: c, child: Text(c))).toList(),
                      onChanged: (val) {
                        if (val != null) setState(() => _selectedCondition = val);
                      },
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Target Metro Area & Variations Count
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                flex: 3,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Target Metropolitan Market (Suburbs Auto-Mapped)', style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 6),
                    DropdownButtonFormField<String>(
                      initialValue: AiListingPreviewDialog.popularMetros.contains(_selectedMetro) ? _selectedMetro : 'Dallas, TX',
                      dropdownColor: cardBg,
                      style: TextStyle(color: textColor, fontSize: 13),
                      decoration: InputDecoration(
                        filled: true,
                        fillColor: cardBg,
                        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.cyan, width: 1.5)),
                        prefixIcon: const Icon(Icons.location_city_rounded, size: 18, color: AppColors.cyan),
                      ),
                      items: AiListingPreviewDialog.popularMetros.map((m) => DropdownMenuItem(value: m, child: Text(m))).toList(),
                      onChanged: (val) {
                        if (val != null) setState(() => _selectedMetro = val);
                      },
                    ),
                    if (_selectedMetro == 'Custom City...') ...[
                      const SizedBox(height: 8),
                      TextField(
                        controller: _customMetroCtrl,
                        style: TextStyle(color: textColor, fontSize: 13),
                        decoration: InputDecoration(
                          hintText: 'Enter custom city e.g. Sacramento, CA or Tampa, FL',
                          hintStyle: TextStyle(color: textMuted.withValues(alpha: 0.6), fontSize: 12),
                          filled: true,
                          fillColor: cardBg,
                          contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                          enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                          focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.cyan, width: 1.5)),
                        ),
                        onChanged: (_) => setState(() {}),
                      ),
                    ],
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                flex: 2,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Variations Count', style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 6),
                    DropdownButtonFormField<int>(
                      initialValue: _selectedListingCount,
                      dropdownColor: cardBg,
                      style: TextStyle(color: textColor, fontSize: 13),
                      decoration: InputDecoration(
                        filled: true,
                        fillColor: cardBg,
                        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.cyan, width: 1.5)),
                      ),
                      items: const [
                        DropdownMenuItem(value: 5, child: Text('5 Listings')),
                        DropdownMenuItem(value: 10, child: Text('10 Listings')),
                        DropdownMenuItem(value: 15, child: Text('15 Listings')),
                        DropdownMenuItem(value: 20, child: Text('20 Listings')),
                      ],
                      onChanged: (val) {
                        if (val != null) setState(() => _selectedListingCount = val);
                      },
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Price & AI Price Recommendation Button
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                flex: 2,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Base Price (\$)', style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 6),
                    TextField(
                      controller: _priceCtrl,
                      keyboardType: TextInputType.number,
                      style: TextStyle(color: textColor, fontSize: 14, fontWeight: FontWeight.w700),
                      decoration: InputDecoration(
                        hintText: '50',
                        hintStyle: TextStyle(color: textMuted.withValues(alpha: 0.6)),
                        prefixText: '\$ ',
                        prefixStyle: const TextStyle(fontWeight: FontWeight.bold, color: AppColors.success),
                        filled: true,
                        fillColor: cardBg,
                        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.cyan, width: 1.5)),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Padding(
                padding: const EdgeInsets.only(bottom: 2),
                child: OutlinedButton.icon(
                  onPressed: _priceSuggesting ? null : _suggestPriceWithAi,
                  icon: _priceSuggesting
                      ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.cyan))
                      : const Icon(Icons.lightbulb_outline_rounded, size: 16),
                  label: const Text('AI Price Recommendation', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AppColors.cyan,
                    side: const BorderSide(color: AppColors.cyan),
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Seed Description / Specific Notes
          Text('Product Specs / Seller Notes (Optional)', style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w700)),
          const SizedBox(height: 6),
          TextField(
            controller: _seedNotesCtrl,
            maxLines: 2,
            style: TextStyle(color: textColor, fontSize: 12),
            decoration: InputDecoration(
              hintText: 'Enter color, specs, included cables, pickup terms, or any key selling points to incorporate...',
              hintStyle: TextStyle(color: textMuted.withValues(alpha: 0.6), fontSize: 11),
              filled: true,
              fillColor: cardBg,
              contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
              enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
              focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.cyan, width: 1.5)),
            ),
          ),
          const SizedBox(height: 18),

          // Bottom Action Row
          Row(
            children: [
              if (_hasGenerated) ...[
                OutlinedButton.icon(
                  onPressed: () => setState(() => _showContextEditor = false),
                  icon: const Icon(Icons.arrow_back_rounded, size: 16),
                  label: const Text('Back to Results'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: textMuted,
                    side: BorderSide(color: borderColor),
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                ),
                const SizedBox(width: 12),
              ],
              Expanded(
                child: FilledButton.icon(
                  onPressed: _loading ? null : _executeGeneration,
                  icon: const Icon(Icons.auto_awesome_rounded, size: 18),
                  label: Text(
                    _hasGenerated
                        ? 'Re-Generate Listings & Suburbs for $_effectiveTargetCity'
                        : 'Generate High-CTR Listings & Suburbs for $_effectiveTargetCity',
                    style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13),
                  ),
                  style: FilledButton.styleFrom(
                    backgroundColor: AppColors.cyan,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 14),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                    elevation: 3,
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildTitlesTab(Color textColor, Color textMuted, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Text(
              'High-CTR Facebook Marketplace Titles',
              style: TextStyle(
                color: textColor,
                fontSize: 14,
                fontWeight: FontWeight.w700,
              ),
            ),
            const Spacer(),
            TextButton.icon(
              onPressed: () {
                setState(() {
                  if (_selectedTitleIndices.length == _titles.length) {
                    _selectedTitleIndices.clear();
                  } else {
                    _selectedTitleIndices.clear();
                    for (var i = 0; i < _titles.length; i++) {
                      _selectedTitleIndices.add(i);
                    }
                  }
                });
              },
              icon: Icon(
                _selectedTitleIndices.length == _titles.length
                    ? Icons.deselect_rounded
                    : Icons.select_all_rounded,
                size: 16,
                color: AppColors.cyan,
              ),
              label: Text(
                _selectedTitleIndices.length == _titles.length ? 'Deselect All' : 'Select All',
                style: const TextStyle(color: AppColors.cyan, fontSize: 12),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Expanded(
          child: ListView.separated(
            itemCount: _titles.length,
            separatorBuilder: (_, index) => const SizedBox(height: 8),
            itemBuilder: (ctx, idx) {
              final title = _titles[idx];
              final isSelected = _selectedTitleIndices.contains(idx);
              final isPrimary = _primaryTitleIndex == idx;

              return Container(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                decoration: BoxDecoration(
                  color: isSelected
                      ? (isDark ? const Color(0xFF1E2638) : const Color(0xFFEFF6FF))
                      : (isDark ? AppColors.surfaceStrong : AppColors.lightSurfaceLayer),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                    color: isPrimary
                        ? AppColors.cyan
                        : (isSelected
                            ? AppColors.cyan.withValues(alpha: 0.4)
                            : AppColors.border),
                    width: isPrimary ? 1.8 : 1.0,
                  ),
                ),
                child: Row(
                  children: [
                    Checkbox(
                      value: isSelected,
                      activeColor: AppColors.cyan,
                      onChanged: (val) {
                        setState(() {
                          if (val == true) {
                            _selectedTitleIndices.add(idx);
                          } else {
                            _selectedTitleIndices.remove(idx);
                          }
                        });
                      },
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            title,
                            style: TextStyle(
                              color: textColor,
                              fontSize: 13,
                              fontWeight: isPrimary ? FontWeight.w800 : FontWeight.w500,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
                                decoration: BoxDecoration(
                                  color: Colors.black.withValues(alpha: 0.1),
                                  borderRadius: BorderRadius.circular(4),
                                ),
                                child: Text(
                                  '${title.length} chars',
                                  style: TextStyle(color: textMuted, fontSize: 10),
                                ),
                              ),
                              if (isPrimary) ...[
                                const SizedBox(width: 8),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
                                  decoration: BoxDecoration(
                                    color: AppColors.cyan.withValues(alpha: 0.2),
                                    borderRadius: BorderRadius.circular(4),
                                  ),
                                  child: const Text(
                                    'PRIMARY TITLE',
                                    style: TextStyle(
                                      color: AppColors.cyan,
                                      fontSize: 10,
                                      fontWeight: FontWeight.bold,
                                    ),
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      icon: Icon(
                        isPrimary ? Icons.star_rounded : Icons.star_outline_rounded,
                        color: isPrimary ? Colors.amber : textMuted,
                        size: 20,
                      ),
                      tooltip: 'Set as primary title',
                      onPressed: () {
                        setState(() {
                          _primaryTitleIndex = idx;
                          _selectedTitleIndices.add(idx);
                        });
                      },
                    ),
                    IconButton(
                      icon: const Icon(Icons.copy_rounded, size: 18),
                      color: textMuted,
                      tooltip: 'Copy title',
                      onPressed: () {
                        Clipboard.setData(ClipboardData(text: title));
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text('Title copied to clipboard!'), duration: Duration(seconds: 1)),
                        );
                      },
                    ),
                  ],
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildDescriptionTab(Color textColor, Color textMuted, bool isDark) {
    final words = _descCtrl.text.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).length;
    final bullets = RegExp(r'^[•\-\*]', multiLine: true).allMatches(_descCtrl.text).length;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Text(
              'High-Converting Bulleted Description',
              style: TextStyle(
                color: textColor,
                fontSize: 14,
                fontWeight: FontWeight.w700,
              ),
            ),
            const Spacer(),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.05),
                borderRadius: BorderRadius.circular(6),
                border: Border.all(color: AppColors.border),
              ),
              child: Text(
                '$words words • $bullets bullet points • ${_descCtrl.text.length} chars',
                style: TextStyle(color: textMuted, fontSize: 11),
              ),
            ),
            const SizedBox(width: 8),
            IconButton(
              icon: const Icon(Icons.copy_rounded, size: 18),
              color: textMuted,
              tooltip: 'Copy description',
              onPressed: () {
                Clipboard.setData(ClipboardData(text: _descCtrl.text));
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Description copied!'), duration: Duration(seconds: 1)),
                );
              },
            ),
          ],
        ),
        const SizedBox(height: 8),
        Expanded(
          child: Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: isDark ? AppColors.surfaceStrong : AppColors.lightSurfaceLayer,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: AppColors.border),
            ),
            child: TextField(
              controller: _descCtrl,
              maxLines: null,
              expands: true,
              style: TextStyle(color: textColor, fontSize: 13, height: 1.45),
              decoration: const InputDecoration(
                border: InputBorder.none,
                hintText: 'AI generated bulleted description will appear here...',
              ),
              onChanged: (_) => setState(() {}),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildTagsTab(Color textColor, Color textMuted, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Text(
              '20 High-Volume Facebook Search Keywords',
              style: TextStyle(
                color: textColor,
                fontSize: 14,
                fontWeight: FontWeight.w700,
              ),
            ),
            const Spacer(),
            TextButton.icon(
              onPressed: () {
                Clipboard.setData(ClipboardData(text: _tags.join(', ')));
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('All 20 tags copied to clipboard!'), duration: Duration(seconds: 1)),
                );
              },
              icon: const Icon(Icons.copy_all_rounded, size: 16, color: AppColors.cyan),
              label: const Text('Copy All Tags', style: TextStyle(color: AppColors.cyan, fontSize: 12)),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Expanded(
          child: Container(
            padding: const EdgeInsets.all(16),
            width: double.infinity,
            decoration: BoxDecoration(
              color: isDark ? AppColors.surfaceStrong : AppColors.lightSurfaceLayer,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: AppColors.border),
            ),
            child: SingleChildScrollView(
              child: Wrap(
                spacing: 8,
                runSpacing: 8,
                children: _tags.map((tag) {
                  return Chip(
                    label: Text(
                      '# $tag',
                      style: TextStyle(
                        color: textColor,
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    backgroundColor: isDark ? const Color(0xFF263045) : const Color(0xFFE2E8F0),
                    deleteIcon: const Icon(Icons.close_rounded, size: 14),
                    onDeleted: () {
                      setState(() => _tags.remove(tag));
                    },
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                      side: BorderSide(color: AppColors.border.withValues(alpha: 0.5)),
                    ),
                  );
                }).toList(),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildLocationsTab(Color textColor, Color textMuted, bool isDark) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Text(
              'Top Demographic Buying U.S. Metro Markets',
              style: TextStyle(
                color: textColor,
                fontSize: 14,
                fontWeight: FontWeight.w700,
              ),
            ),
            const Spacer(),
            TextButton.icon(
              onPressed: () {
                setState(() {
                  if (_selectedLocationIndices.length == _locations.length) {
                    _selectedLocationIndices.clear();
                  } else {
                    _selectedLocationIndices.clear();
                    for (var i = 0; i < _locations.length; i++) {
                      _selectedLocationIndices.add(i);
                    }
                  }
                });
              },
              icon: Icon(
                _selectedLocationIndices.length == _locations.length
                    ? Icons.deselect_rounded
                    : Icons.select_all_rounded,
                size: 16,
                color: AppColors.cyan,
              ),
              label: Text(
                _selectedLocationIndices.length == _locations.length ? 'Deselect All' : 'Select All',
                style: const TextStyle(color: AppColors.cyan, fontSize: 12),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Expanded(
          child: GridView.builder(
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 2,
              childAspectRatio: 4.8,
              crossAxisSpacing: 10,
              mainAxisSpacing: 8,
            ),
            itemCount: _locations.length,
            itemBuilder: (ctx, idx) {
              final loc = _locations[idx];
              final isSelected = _selectedLocationIndices.contains(idx);

              final parts = loc.split(',');
              final city = parts[0].trim();
              final state = parts.length > 1 ? parts[1].trim() : '';

              return InkWell(
                onTap: () {
                  setState(() {
                    if (isSelected) {
                      _selectedLocationIndices.remove(idx);
                    } else {
                      _selectedLocationIndices.add(idx);
                    }
                  });
                },
                borderRadius: BorderRadius.circular(10),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  decoration: BoxDecoration(
                    color: isSelected
                        ? (isDark ? const Color(0xFF1E2638) : const Color(0xFFEFF6FF))
                        : (isDark ? AppColors.surfaceStrong : AppColors.lightSurfaceLayer),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: isSelected ? AppColors.cyan : AppColors.border,
                      width: isSelected ? 1.5 : 1.0,
                    ),
                  ),
                  child: Row(
                    children: [
                      Checkbox(
                        value: isSelected,
                        activeColor: AppColors.cyan,
                        onChanged: (val) {
                          setState(() {
                            if (val == true) {
                              _selectedLocationIndices.add(idx);
                            } else {
                              _selectedLocationIndices.remove(idx);
                            }
                          });
                        },
                      ),
                      const SizedBox(width: 4),
                      Expanded(
                        child: Text(
                          city,
                          style: TextStyle(
                            color: textColor,
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                      if (state.isNotEmpty)
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                          decoration: BoxDecoration(
                            color: AppColors.cyan.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(4),
                            border: Border.all(color: AppColors.cyan.withValues(alpha: 0.3)),
                          ),
                          child: Text(
                            state,
                            style: const TextStyle(
                              color: AppColors.cyan,
                              fontSize: 10,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildPriceTab(Color textColor, Color textMuted, bool isDark) {
    return Center(
      child: Container(
        width: 420,
        padding: const EdgeInsets.all(28),
        decoration: BoxDecoration(
          color: isDark ? AppColors.surfaceStrong : AppColors.lightSurfaceLayer,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: AppColors.border),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.success.withValues(alpha: 0.15),
                shape: BoxShape.circle,
              ),
              child: const Icon(Icons.attach_money_rounded, color: AppColors.success, size: 36),
            ),
            const SizedBox(height: 16),
            Text(
              'Gemini AI Price Recommendation',
              style: TextStyle(color: textColor, fontSize: 16, fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 6),
            Text(
              'Estimated competitive selling price for Facebook Marketplace:',
              textAlign: TextAlign.center,
              style: TextStyle(color: textMuted, fontSize: 12),
            ),
            const SizedBox(height: 20),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Text('\$', style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold, color: AppColors.success)),
                const SizedBox(width: 8),
                SizedBox(
                  width: 140,
                  child: TextField(
                    controller: _priceCtrl,
                    keyboardType: TextInputType.number,
                    textAlign: TextAlign.center,
                    style: TextStyle(color: textColor, fontSize: 26, fontWeight: FontWeight.w900),
                    decoration: InputDecoration(
                      contentPadding: const EdgeInsets.symmetric(vertical: 8, horizontal: 12),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(10),
                        borderSide: const BorderSide(color: AppColors.cyan),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildBottomBar(Color textColor, Color textMuted) {
    final isInContextSetup = widget.mode == AiListingPreviewMode.full && (!_hasGenerated || _showContextEditor);

    if (isInContextSetup) {
      return Padding(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        child: Row(
          children: [
            const Spacer(),
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: Text('Cancel', style: TextStyle(color: textMuted)),
            ),
            const SizedBox(width: 12),
            ElevatedButton.icon(
              onPressed: _loading ? null : _executeGeneration,
              icon: const Icon(Icons.auto_awesome_rounded, size: 18),
              label: Text(
                _hasGenerated
                    ? 'Re-Generate with Gemini AI'
                    : 'Generate Listing Package with Gemini AI',
              ),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppColors.cyan,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 12),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                elevation: 2,
              ),
            ),
          ],
        ),
      );
    }

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
      child: Row(
        children: [
          OutlinedButton.icon(
            onPressed: _loading ? null : _executeGeneration,
            icon: const Icon(Icons.refresh_rounded, size: 16),
            label: const Text('Regenerate with AI'),
            style: OutlinedButton.styleFrom(
              foregroundColor: AppColors.cyan,
              side: const BorderSide(color: AppColors.cyan),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
            ),
          ),
          const Spacer(),
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: Text('Cancel', style: TextStyle(color: textMuted)),
          ),
          const SizedBox(width: 12),
          ElevatedButton.icon(
            onPressed: _loading || _errorMessage != null ? null : _applyAndClose,
            icon: const Icon(Icons.check_circle_rounded, size: 18),
            label: Text(
              widget.mode == AiListingPreviewMode.full
                  ? 'Apply Entire Package to Listing'
                  : 'Apply Selection to Listing',
            ),
            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.cyan,
              foregroundColor: Colors.white,
              padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 12),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              elevation: 2,
            ),
          ),
        ],
      ),
    );
  }
}
