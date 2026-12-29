part of 'item_data_dialog.dart';

class _AiPhotoGeneratorDialog extends StatefulWidget {
  const _AiPhotoGeneratorDialog({
    required this.title,
    required this.category,
    required this.description,
    required this.location,
    required this.onGenerate,
    this.condition = 'New',
    this.availability = 'In Stock',
    this.price = '',
  });

  final String title;
  final String category;
  final String description;
  final String location;
  final GenerateImagesCallback onGenerate;
  final String condition;
  final String availability;
  final String price;

  @override
  State<_AiPhotoGeneratorDialog> createState() => _AiPhotoGeneratorDialogState();
}

class _AiPhotoGeneratorDialogState extends State<_AiPhotoGeneratorDialog> {
  String _selectedModel = 'nanobanana';
  String _visualStyle = 'default';
  final _customPromptCtrl = TextEditingController();
  bool _useCustomPrompt = false;
  int _count = 1;
  bool _generating = false;
  String _errorText = '';

  @override
  void dispose() {
    _customPromptCtrl.dispose();
    super.dispose();
  }

  Future<void> _handleGenerate() async {
    setState(() {
      _generating = true;
      _errorText = '';
    });
    try {
      final paths = await widget.onGenerate(
        title: widget.title,
        category: widget.category,
        description: widget.description,
        location: widget.location,
        customPrompt: _useCustomPrompt ? _customPromptCtrl.text.trim() : '',
        count: _count,
        model: _selectedModel,
        condition: widget.condition,
        availability: widget.availability,
        price: widget.price,
        visualStyle: _visualStyle,
      );
      if (mounted) {
        if (paths != null && paths.isNotEmpty) {
          Navigator.of(context).pop(paths);
        } else {
          setState(() {
            _errorText = 'No images were generated. Please verify your prompt or API key in Settings.';
          });
        }
      }
    } catch (e) {
      if (mounted) {
        final err = e.toString().replaceAll('Exception: ', '').replaceAll('AIServiceError: ', '');
        setState(() {
          _errorText = err.contains('quota')
              ? 'Image generation quota reached on your API key. Please verify your billing/plan at Google AI Studio or OpenAI.'
              : err;
        });
      }
    } finally {
      if (mounted) setState(() => _generating = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Dialog(
      backgroundColor: const Color(0xFF161A26),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: const BorderSide(color: AppColors.border),
      ),
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: 540,
          maxHeight: MediaQuery.of(context).size.height * 0.90,
        ),
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: AppColors.cyan.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(Icons.auto_awesome_rounded, color: AppColors.cyan, size: 20),
                  ),
                  const SizedBox(width: 12),
                  const Text(
                    'AI Realistic Photo Generator',
                    style: TextStyle(fontWeight: FontWeight.w900, fontSize: 16),
                  ),
                  const Spacer(),

                  IconButton(
                    icon: const Icon(Icons.close_rounded),
                    onPressed: _generating ? null : () => Navigator.of(context).pop(),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Text(
                'Item: "${widget.title}" (${widget.category})',
                style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: AppColors.cyan),
              ),
              const SizedBox(height: 14),

              // AI Model Selector via AppDropdown (Desktop hardened, cannot orphan)
              AppDropdown<String>(
                value: _selectedModel,
                label: 'Select AI Image Engine / Model',
                prefixIcon: Icons.hub_rounded,
                items: const [
                  DropdownItem(
                    value: 'nanobanana',
                    label: 'NanoBanana Free (Ultra 4K Realistic)',
                    badge: '100% Free & Fast',
                    badgeColor: AppColors.cyan,
                  ),
                  DropdownItem(
                    value: 'imagen3',
                    label: 'Google Imagen 3 HD',
                    badge: 'Google AI Studio',
                    badgeColor: AppColors.violet,
                  ),
                  DropdownItem(
                    value: 'imagen3_fast',
                    label: 'Google Imagen 3 Fast',
                    badge: 'Google AI Studio',
                    badgeColor: Colors.amber,
                  ),
                  DropdownItem(
                    value: 'dalle3',
                    label: 'OpenAI DALL-E 3',
                    badge: 'OpenAI Key',
                    badgeColor: Color(0xFF10B981),
                  ),
                  DropdownItem(
                    value: 'studio',
                    label: 'Local Studio Product Synthesizer',
                    badge: 'Offline',
                    badgeColor: AppColors.textMuted,
                  ),
                ],
                onChanged: (val) => setState(() => _selectedModel = val ?? 'nanobanana'),
              ),
              const SizedBox(height: 14),

              AppDropdown<String>(
                value: _visualStyle,
                label: 'Visual style',
                items: [
                  for (final style in creativeStyles.entries)
                    DropdownItem(value: style.key, label: style.value),
                ],
                onChanged: (value) {
                  if (value != null) setState(() => _visualStyle = value);
                },
              ),
              const SizedBox(height: 14),

            // Prompt Mode Switcher
            Row(
              children: [
                ChoiceChip(
                  selected: !_useCustomPrompt,
                  label: const Text('Automatic Photorealistic'),
                  onSelected: (v) => setState(() => _useCustomPrompt = false),
                ),
                const SizedBox(width: 10),
                ChoiceChip(
                  selected: _useCustomPrompt,
                  label: const Text('Custom Prompt'),
                  onSelected: (v) => setState(() => _useCustomPrompt = true),
                ),
              ],
            ),
            const SizedBox(height: 12),

            if (_useCustomPrompt) ...[
              TextField(
                controller: _customPromptCtrl,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: 'Custom Photo Description Prompt',
                  hintText: 'e.g. Modern leather sofa in warm living room with natural daylight, photorealistic 4k...',
                ),
              ),
            ] else ...[
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.03),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: AppColors.cyan.withValues(alpha: 0.3)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Row(
                      children: [
                        Icon(Icons.camera_enhance_rounded, size: 16, color: AppColors.cyan),
                        SizedBox(width: 8),
                        Text(
                          'Commercial E-Commerce Thumbnail Mode',
                          style: TextStyle(color: AppColors.cyan, fontWeight: FontWeight.w800, fontSize: 12),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'AI crafts an authoritative marketplace product hero shot: centered composition, realistic ${widget.condition.toLowerCase()} condition textures, clean studio lighting, 4K depth of field, and zero watermarks.',
                      style: const TextStyle(color: AppColors.textSecondary, fontSize: 12, height: 1.35),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: 14),

            // Image Count Selector
            Row(
              children: [
                const Text('Number of Photos to Generate:', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                const Spacer(),

                SegmentedButton<int>(
                  segments: const [
                    ButtonSegment(value: 1, label: Text('1')),
                    ButtonSegment(value: 2, label: Text('2')),
                    ButtonSegment(value: 3, label: Text('3')),
                    ButtonSegment(value: 4, label: Text('4')),
                  ],
                  selected: {_count},
                  onSelectionChanged: (val) => setState(() => _count = val.first),
                ),
              ],
            ),

            if (_errorText.isNotEmpty) ...[
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: AppColors.danger.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: AppColors.danger.withValues(alpha: 0.35)),
                ),
                child: Row(
                  children: [
                    const Icon(Icons.error_outline_rounded, color: AppColors.danger, size: 18),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(_errorText, style: const TextStyle(color: AppColors.danger, fontSize: 12)),
                    ),
                  ],
                ),
              ),
            ],

            const SizedBox(height: 20),
            SizedBox(
              width: double.infinity,
              height: 46,
              child: FilledButton.icon(
                onPressed: _generating ? null : _handleGenerate,
                style: FilledButton.styleFrom(
                  backgroundColor: AppColors.cyan,
                  foregroundColor: Colors.black,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
                icon: _generating
                    ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.black))
                    : const Icon(Icons.auto_awesome_rounded, size: 18),
                label: Text(
                  _generating ? 'Generating Realistic Photos...' : 'Generate $_count Realistic Photo${_count > 1 ? "s" : ""}',
                  style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13),
                ),
              ),
            ),
          ],
        ),
      ),
    ),
  );
  }
}


class _AiScratchGeneratorDialog extends StatefulWidget {
  const _AiScratchGeneratorDialog({
    required this.initialCategory,
    required this.initialCondition,
    required this.onGenerate,
    this.onGenerateTitle,
    this.onGenerateDescription,
    this.onGenerateTags,
    this.onGenerateLocations,
  });

  final String initialCategory;
  final String initialCondition;
  final GenerateFromScratchCallback onGenerate;
  final Future<String?> Function(String seedTitle, String category)? onGenerateTitle;
  final Future<String?> Function(String seedTitle, String category, String condition, [String existingDesc])? onGenerateDescription;
  final Future<String?> Function(String title, String category)? onGenerateTags;
  final Future<Map<String, dynamic>?> Function(String seedTitle, String category, [int count, String targetCity])? onGenerateLocations;

  @override
  State<_AiScratchGeneratorDialog> createState() => _AiScratchGeneratorDialogState();
}

class _AiScratchGeneratorDialogState extends State<_AiScratchGeneratorDialog> {
  late String _category = widget.initialCategory;
  late String _condition = widget.initialCondition;
  String _selectedMetro = 'Dallas, TX';
  final _customMetroCtrl = TextEditingController();
  final _countCtrl = TextEditingController(text: '20');
  final _keywordCtrl = TextEditingController();
  final _seedTitleCtrl = TextEditingController();
  final _seedDescCtrl = TextEditingController();
  final _priceCtrl = TextEditingController();
  final _locationsCtrl = TextEditingController();
  final _tagsCtrl = TextEditingController();
  final _folderCtrl = TextEditingController();

  bool _busy = false;
  bool _titleAiBusy = false;
  bool _descAiBusy = false;
  bool _tagsAiBusy = false;
  bool _locAiBusy = false;
  String _error = '';
  Map<String, dynamic>? _generatedResult;

  @override
  void dispose() {
    _countCtrl.dispose();
    _keywordCtrl.dispose();
    _seedTitleCtrl.dispose();
    _seedDescCtrl.dispose();
    _priceCtrl.dispose();
    _locationsCtrl.dispose();
    _tagsCtrl.dispose();
    _folderCtrl.dispose();
    _customMetroCtrl.dispose();
    super.dispose();
  }

  Future<void> _pickPhotosFolder() async {
    // ignore: deprecated_member_use
    final selectedDirectory = await FilePicker.getDirectoryPath(
      dialogTitle: 'Select Photos Folder for Generated Listings',
    );
    if (selectedDirectory != null) {
      setState(() => _folderCtrl.text = selectedDirectory);
    }
  }

  Future<void> _generateScratchTitle() async {
    setState(() => _titleAiBusy = true);
    try {
      final seed = _seedTitleCtrl.text.isNotEmpty
          ? _seedTitleCtrl.text
          : (_keywordCtrl.text.isNotEmpty ? _keywordCtrl.text : _category);
      if (widget.onGenerateTitle != null) {
        final res = await widget.onGenerateTitle!(seed, _category);
        if (mounted && res != null && res.isNotEmpty) {
          setState(() => _seedTitleCtrl.text = res.replaceAll('*', '').replaceAll('#', '').trim());
        }
      }
    } finally {
      if (mounted) setState(() => _titleAiBusy = false);
    }
  }

  Future<void> _generateScratchDescription() async {
    setState(() => _descAiBusy = true);
    try {
      final seed = _seedTitleCtrl.text.isNotEmpty
          ? _seedTitleCtrl.text
          : (_keywordCtrl.text.isNotEmpty ? _keywordCtrl.text : _category);
      if (widget.onGenerateDescription != null) {
        final res = await widget.onGenerateDescription!(seed, _category, _condition, _seedDescCtrl.text.trim());
        if (mounted && res != null && res.isNotEmpty) {
          setState(() => _seedDescCtrl.text = res.replaceAll('*', '').replaceAll('#', '').trim());
        }
      }
    } finally {
      if (mounted) setState(() => _descAiBusy = false);
    }
  }

  Future<void> _generateScratchTags() async {
    setState(() => _tagsAiBusy = true);
    try {
      final seed = _seedTitleCtrl.text.isNotEmpty
          ? _seedTitleCtrl.text
          : (_keywordCtrl.text.isNotEmpty ? _keywordCtrl.text : _category);
      if (widget.onGenerateTags != null) {
        final res = await widget.onGenerateTags!(seed, _category);
        if (mounted && res != null && res.isNotEmpty) {
          setState(() => _tagsCtrl.text = res);
        }
      }
    } finally {
      if (mounted) setState(() => _tagsAiBusy = false);
    }
  }

  String get _effectiveMetro {
    if (_selectedMetro == 'Custom City...') {
      final c = _customMetroCtrl.text.trim();
      return c.isNotEmpty ? c : 'Dallas, TX';
    }
    return _selectedMetro;
  }

  Future<void> _fillAiLocation() async {
    setState(() => _locAiBusy = true);
    try {
      final seed = _seedTitleCtrl.text.isNotEmpty
          ? _seedTitleCtrl.text
          : (_keywordCtrl.text.isNotEmpty ? _keywordCtrl.text : _category);
      if (widget.onGenerateLocations != null) {
        final cnt = int.tryParse(_countCtrl.text) ?? 10;
        final res = await widget.onGenerateLocations!(seed, _category, cnt, _effectiveMetro);
        if (!mounted) return;
        if (res != null && res['ok'] == true) {
          final locs = (res['locations'] as List? ?? []).map((e) => e.toString().trim()).where((e) => e.isNotEmpty).toList();
          if (locs.isNotEmpty) {
            setState(() {
              _locationsCtrl.text = locs.join('\n');
            });
            return;
          }
        }
      }
      final topRankedCities = [
        'Houston, TX', 'San Antonio, TX', 'Dallas, TX', 'Austin, TX',
        'Fort Worth, TX', 'El Paso, TX', 'Arlington, TX', 'Corpus Christi, TX',
        'Plano, TX', 'Lubbock, TX', 'Irving, TX', 'Laredo, TX',
      ];
      final cnt = int.tryParse(_countCtrl.text) ?? 10;
      if (mounted) {
        setState(() {
          _locationsCtrl.text = topRankedCities.take(cnt).join('\n');
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() => _error = 'Could not generate AI locations: $e');
      }
    } finally {
      if (mounted) setState(() => _locAiBusy = false);
    }
  }

  Future<void> _generate() async {
    setState(() {
      _busy = true;
      _error = '';
    });
    try {
      final cnt = int.tryParse(_countCtrl.text) ?? 20;
      final res = await widget.onGenerate(
        category: _category,
        keyword: _keywordCtrl.text.trim(),
        seedTitle: _seedTitleCtrl.text.trim(),
        seedDescription: _seedDescCtrl.text.trim(),
        condition: _condition,
        price: _priceCtrl.text.trim(),
        titleCount: cnt,
        locationCount: cnt,
        count: cnt,
        imageFolder: _folderCtrl.text.trim(),
        targetCity: _effectiveMetro,
      );
      if (res != null && res['ok'] == true) {
        if (_locationsCtrl.text.trim().isNotEmpty) {
          res['locations'] = _locationsCtrl.text.trim();
        }
        if (_tagsCtrl.text.trim().isNotEmpty) {
          res['tags'] = _tagsCtrl.text.trim();
        }
        setState(() => _generatedResult = res);
      } else {
        setState(() => _error = 'Failed to generate listing data. Please verify your Gemini API key in Settings.');
      }
    } catch (e) {
      setState(() => _error = e.toString().replaceFirst('Bad state: ', ''));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Dialog(
      backgroundColor: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
      ),
      child: Container(
        width: 740,
        padding: const EdgeInsets.all(24),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: OmniSellerBrand.orange.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(Icons.auto_awesome_rounded, color: OmniSellerBrand.orange, size: 22),
                  ),
                  const SizedBox(width: 12),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'AI Generate from Scratch',
                        style: TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.w800,
                          color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                        ),
                      ),
                      Text(
                        'Provide Title, Description, Tags, and Location inputs for comprehensive AI fulfillment',
                        style: TextStyle(
                          fontSize: 11,
                          color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textMuted,
                        ),
                      ),
                    ],
                  ),
                  const Spacer(),
                  IconButton(
                    onPressed: () => Navigator.of(context).pop(),
                    icon: Icon(
                      Icons.close_rounded,
                      color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              if (_error.isNotEmpty) ...[
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: AppColors.danger.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: AppColors.danger.withValues(alpha: 0.35)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.error_outline_rounded, color: AppColors.danger, size: 18),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(_error, style: const TextStyle(color: AppColors.danger, fontSize: 12, fontWeight: FontWeight.w700)),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
              ],

              // Category, Keyword, Condition, Price, Listings Count
              Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  SizedBox(
                    width: 200,
                    child: DropdownButtonFormField<String>(
                      isExpanded: true,
                      initialValue: _category,
                      decoration: const InputDecoration(labelText: 'Select Category'),
                      items: ItemDataDialog.categories
                          .map((c) => DropdownMenuItem(value: c, child: Text(c, overflow: TextOverflow.ellipsis)))
                          .toList(),
                      onChanged: (v) => setState(() => _category = v ?? _category),
                    ),
                  ),
                  SizedBox(
                    width: 160,
                    child: TextField(
                      controller: _keywordCtrl,
                      decoration: const InputDecoration(labelText: 'Seed Keyword', hintText: 'e.g. 1 Bed Apartment'),
                    ),
                  ),
                  SizedBox(
                    width: 130,
                    child: DropdownButtonFormField<String>(
                      isExpanded: true,
                      initialValue: _condition,
                      decoration: const InputDecoration(labelText: 'Condition'),
                      items: ItemDataDialog.conditions
                          .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                          .toList(),
                      onChanged: (v) => setState(() => _condition = v ?? _condition),
                    ),
                  ),
                  SizedBox(
                    width: 90,
                    child: TextField(
                      controller: _priceCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(labelText: 'Price (\$)', hintText: '100'),
                    ),
                  ),
                  SizedBox(
                    width: 90,
                    child: TextField(
                      controller: _countCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(labelText: 'Listings', hintText: '20'),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),

              // Title input + [ AI Title ] button
              Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(
                    child: TextField(
                      controller: _seedTitleCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Product / Listing Title',
                        hintText: 'Enter base title or click AI Title to generate',
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.tonalIcon(
                    onPressed: _titleAiBusy ? null : _generateScratchTitle,
                    style: FilledButton.styleFrom(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    icon: _titleAiBusy
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.auto_fix_high_rounded, size: 16, color: AppColors.cyan),
                    label: const Text('AI Title', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                  ),
                ],
              ),
              const SizedBox(height: 12),

              // Description input + [ AI Description ] button
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: TextField(
                      controller: _seedDescCtrl,
                      maxLines: 3,
                      decoration: const InputDecoration(
                        labelText: 'Product Description (Clean Bullet Copy)',
                        hintText: 'Enter key features or click AI Description for clean bullet copy...',
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: FilledButton.tonalIcon(
                      onPressed: _descAiBusy ? null : _generateScratchDescription,
                      style: FilledButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      icon: _descAiBusy
                          ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                          : const Icon(Icons.format_list_bulleted_rounded, size: 16, color: AppColors.violet),
                      label: const Text('AI Description', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),

              // Seed Tags input + [ AI 20 Tags ] button
              Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(
                    child: TextField(
                      controller: _tagsCtrl,
                      decoration: const InputDecoration(
                        labelText: '20 Marketplace SEO Tags',
                        hintText: 'Comma separated keywords (e.g. apartment, rental, deal, clean...)',
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.tonalIcon(
                    onPressed: _tagsAiBusy ? null : _generateScratchTags,
                    style: FilledButton.styleFrom(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    icon: _tagsAiBusy
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.tag_rounded, size: 16, color: AppColors.success),
                    label: const Text('AI 20 Tags', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                  ),
                ],
              ),
              const SizedBox(height: 12),

              // Target Metro Market Dropdown
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    flex: 3,
                    child: DropdownButtonFormField<String>(
                      initialValue: AiListingPreviewDialog.popularMetros.contains(_selectedMetro) ? _selectedMetro : 'Dallas, TX',
                      decoration: const InputDecoration(
                        labelText: 'Target Metro Market (Suburbs Auto-Mapped)',
                        prefixIcon: Icon(Icons.location_city_rounded, size: 18),
                      ),
                      items: AiListingPreviewDialog.popularMetros.map((m) => DropdownMenuItem(value: m, child: Text(m))).toList(),
                      onChanged: (val) {
                        if (val != null) setState(() => _selectedMetro = val);
                      },
                    ),
                  ),
                  if (_selectedMetro == 'Custom City...') ...[
                    const SizedBox(width: 8),
                    Expanded(
                      flex: 2,
                      child: TextField(
                        controller: _customMetroCtrl,
                        decoration: const InputDecoration(
                          labelText: 'Custom City, State',
                          hintText: 'e.g. Austin, TX',
                        ),
                        onChanged: (_) => setState(() {}),
                      ),
                    ),
                  ],
                ],
              ),
              const SizedBox(height: 12),

              // Target USA Locations input + [ AI Location ] button
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: TextField(
                      controller: _locationsCtrl,
                      maxLines: 2,
                      decoration: const InputDecoration(
                        labelText: 'Target USA Cities (1 Per Line)',
                        hintText: 'Dallas, Texas\nOrlando, Florida\nMiami, Florida...',
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: FilledButton.tonalIcon(
                      onPressed: _locAiBusy ? null : _fillAiLocation,
                      style: FilledButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      icon: _locAiBusy
                          ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                          : const Icon(Icons.location_on_rounded, size: 16, color: AppColors.cyan),
                      label: const Text('AI Locations', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),

              // Photos Folder Selector
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _folderCtrl,
                      readOnly: true,
                      decoration: const InputDecoration(
                        labelText: 'Photos Folder (Optional)',
                        hintText: 'Click browse to attach product images folder...',
                        prefixIcon: Icon(Icons.photo_library_rounded, size: 18, color: AppColors.primary),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  OutlinedButton.icon(
                    onPressed: _pickPhotosFolder,
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    icon: const Icon(Icons.folder_open_rounded, size: 16),
                    label: const Text('Browse Folder', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                  ),
                ],
              ),
              const SizedBox(height: 16),

              if (_generatedResult != null) ...[
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: isLight ? const Color(0xFFF1F5F9) : Colors.white.withValues(alpha: 0.03),
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppColors.success.withValues(alpha: 0.4)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Row(
                        children: [
                          Icon(Icons.check_circle_rounded, color: AppColors.success, size: 18),
                          SizedBox(width: 8),
                          Text('AI Generated Package Ready', style: TextStyle(color: AppColors.success, fontWeight: FontWeight.w800, fontSize: 13)),
                        ],
                      ),
                      const SizedBox(height: 10),
                      Text('Sample Title: ${_generatedResult!['title'] ?? ''}', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: AppColors.cyan)),
                      const SizedBox(height: 6),
                      Text('Description: ${_generatedResult!['description'] ?? ''}', maxLines: 3, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextSecondary : AppColors.textSecondary)),
                      const SizedBox(height: 6),
                      Text('Tags: ${_generatedResult!['tags'] ?? ''}', maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, color: AppColors.violet)),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
              ],

              Row(
                mainAxisAlignment: MainAxisAlignment.end,
                children: [
                  OutlinedButton(
                    onPressed: _busy ? null : () => Navigator.of(context).pop(),
                    child: const Text('Cancel'),
                  ),
                  const SizedBox(width: 12),
                  if (_generatedResult == null)
                    FilledButton.icon(
                      onPressed: _busy ? null : _generate,
                      style: FilledButton.styleFrom(
                        backgroundColor: AppColors.violet,
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      icon: _busy
                          ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                          : const Icon(Icons.auto_awesome_rounded, size: 16),
                      label: Text(_busy ? 'Generating AI Package...' : 'Generate Full AI Package'),
                    )
                  else
                    FilledButton.icon(
                      onPressed: () => Navigator.of(context).pop(_generatedResult),
                      style: FilledButton.styleFrom(
                        backgroundColor: AppColors.success,
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      icon: const Icon(Icons.check_rounded, size: 16),
                      label: const Text('Apply to Listing Workspace', style: TextStyle(fontWeight: FontWeight.w800)),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
