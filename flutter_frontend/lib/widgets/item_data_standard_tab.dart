part of 'item_data_dialog.dart';

extension _ItemDataStandardTabExt on _ItemDataDialogState {
  Widget _buildHeader() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
      child: Wrap(
        spacing: 12,
        runSpacing: 10,
        alignment: WrapAlignment.spaceBetween,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: AppColors.primary.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: const Icon(Icons.edit_note_rounded, color: AppColors.primary, size: 20),
              ),
              const SizedBox(width: 12),
              const Text('Listing Data Editor', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 16)),
            ],
          ),
          Wrap(
            spacing: 10,
            runSpacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              if (widget.onGenerateScratch != null)
                FilledButton.icon(
                  onPressed: _openAiScratchGenerator,
                  style: FilledButton.styleFrom(
                    backgroundColor: AppColors.violet,
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  ),
                  icon: const Icon(Icons.auto_awesome_rounded, size: 14, color: Colors.white),
                  label: const Text('AI Generate from Scratch', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800)),
                ),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(
                    value: 'standard',
                    icon: Icon(Icons.layers_rounded, size: 14),
                    label: Text('Standard', style: TextStyle(fontSize: 11)),
                  ),
                  ButtonSegment(
                    value: 'products',
                    icon: Icon(Icons.folder_copy_rounded, size: 14),
                    label: Text('Product Folders', style: TextStyle(fontSize: 11)),
                  ),
                ],
                selected: {_mode},
                onSelectionChanged: (val) {
                  if (val.isNotEmpty) {
                    _saveCurrentProductFields();
                    _refreshUi(() => _mode = val.first);
                  }
                },
              ),
              IconButton(
                onPressed: () => Navigator.of(context).pop(false),
                icon: const Icon(Icons.close_rounded),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildStandardModeView() {
    final titleCount = _titlesCtrl.text.split('\n').where((s) => s.trim().isNotEmpty).length;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Ultra AI Auto-Generate Entire Listing Studio Banner
          Container(
            margin: const EdgeInsets.only(bottom: 16),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: BoxDecoration(
              color: OmniSellerBrand.orange.withValues(alpha: 0.10),
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: 0.35)),
            ),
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
                const SizedBox(width: 14),
                const Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        'Real Google Gemini AI Auto-Generator & Preview Studio',
                        style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: AppColors.cyan),
                      ),
                      SizedBox(height: 2),
                      Text(
                        'Generate authentic high-CTR titles, bulleted descriptions, 20 SEO tags, and top demographic U.S. buying cities with live interactive preview.',
                        style: TextStyle(fontSize: 11, color: AppColors.textMuted),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 12),
                FilledButton.icon(
                  onPressed: () => _openUltraAiStudio(mode: AiListingPreviewMode.full, forStandard: true),
                  style: FilledButton.styleFrom(
                    backgroundColor: AppColors.cyan,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 11),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  icon: const Icon(Icons.auto_awesome_rounded, size: 16),
                  label: const Text('Auto-Generate Listing', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                ),
              ],
            ),
          ),
          // Top Row: Quantity, Prices, Category, Condition, Title Mode
          Wrap(
            spacing: 12,
            runSpacing: 12,
            children: [
              SizedBox(
                width: 130,
                child: TextField(
                  controller: _tabsCtrl,
                  decoration: const InputDecoration(labelText: 'Tabs / Quantity', hintText: '1'),
                  keyboardType: TextInputType.number,
                ),
              ),
              SizedBox(
                width: 130,
                child: TextField(
                  controller: _minPriceCtrl,
                  decoration: const InputDecoration(labelText: 'Min Price', hintText: 'e.g. 50'),
                  keyboardType: TextInputType.number,
                ),
              ),
              SizedBox(
                width: 130,
                child: TextField(
                  controller: _maxPriceCtrl,
                  decoration: const InputDecoration(labelText: 'Max Price', hintText: 'e.g. 150'),
                  keyboardType: TextInputType.number,
                ),
              ),
              SizedBox(
                width: 220,
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: _category,
                  decoration: const InputDecoration(labelText: 'Category'),
                  items: ItemDataDialog.categories
                      .map((c) => DropdownMenuItem(value: c, child: Text(c, overflow: TextOverflow.ellipsis)))
                      .toList(),
                  onChanged: (v) => _refreshUi(() => _category = v ?? _category),
                ),
              ),
              SizedBox(
                width: 160,
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: _condition,
                  decoration: const InputDecoration(labelText: 'Condition'),
                  items: ItemDataDialog.conditions
                      .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                      .toList(),
                  onChanged: (v) => _refreshUi(() => _condition = v ?? _condition),
                ),
              ),
              SizedBox(
                width: 175,
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: _availability,
                  decoration: const InputDecoration(labelText: 'Availability'),
                  items: ItemDataDialog.availabilities
                      .map((a) => DropdownMenuItem(value: a, child: Text(a, overflow: TextOverflow.ellipsis)))
                      .toList(),
                  onChanged: (v) => _refreshUi(() => _availability = v ?? _availability),
                ),
              ),
              SizedBox(
                width: 140,
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: _titleMode,
                  decoration: const InputDecoration(labelText: 'Title Mode'),
                  items: ['Sequential', 'Random']
                      .map((m) => DropdownMenuItem(value: m, child: Text(m)))
                      .toList(),
                  onChanged: (v) => _refreshUi(() => _titleMode = v ?? _titleMode),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Titles input with Counter
          Row(
            children: [
              const Text('Listing Titles (one per line):', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
              const SizedBox(width: 4),
              IconButton(
                tooltip: 'Copy Titles',
                padding: EdgeInsets.zero,
                constraints: const BoxConstraints(),
                icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.textMuted),
                onPressed: () => _copyToClipboard(_titlesCtrl.text, 'Titles'),
              ),
              const Spacer(),

              Text('Total Titles: $titleCount', style: const TextStyle(color: AppColors.cyan, fontSize: 12, fontWeight: FontWeight.w800)),
            ],
          ),
          const SizedBox(height: 6),
          TextField(
            controller: _titlesCtrl,
            maxLines: 3,
            decoration: const InputDecoration(hintText: 'Enter title 1\nEnter title 2...'),
            onChanged: (_) => _refreshUi(() {}),
          ),
          const SizedBox(height: 14),

          // Description with AI Button
          Row(
            children: [
              const Text('Description Template:', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
              const SizedBox(width: 4),
              IconButton(
                tooltip: 'Copy Description',
                padding: EdgeInsets.zero,
                constraints: const BoxConstraints(),
                icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.textMuted),
                onPressed: () => _copyToClipboard(_descCtrl.text, 'Description'),
              ),
              const Spacer(),

              if (widget.onImproveWithAi != null)
                TextButton.icon(
                  onPressed: _aiBusy ? null : _handleAiImproveStandard,
                  icon: _aiBusy
                      ? const SizedBox(width: 12, height: 12, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.auto_awesome_rounded, size: 14, color: AppColors.cyan),
                  label: const Text('Improve with AI', style: TextStyle(fontSize: 12, color: AppColors.cyan)),
                ),
            ],
          ),
          const SizedBox(height: 6),
          TextField(
            controller: _descCtrl,
            maxLines: 3,
            decoration: const InputDecoration(hintText: 'Enter clean buyer-friendly description template...'),
          ),
          const SizedBox(height: 14),

          // Locations & Tags Row
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Wrap(
                      alignment: WrapAlignment.spaceBetween,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: 6,
                      runSpacing: 4,
                      children: [
                        Wrap(
                          crossAxisAlignment: WrapCrossAlignment.center,
                          spacing: 4,
                          runSpacing: 2,
                          children: [
                            const Text('Preferred USA Locations:', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                            IconButton(
                              tooltip: 'Copy Locations',
                              padding: EdgeInsets.zero,
                              constraints: const BoxConstraints(),
                              icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.textMuted),
                              onPressed: () => _copyToClipboard(_locationsCtrl.text, 'Locations'),
                            ),
                            ValueListenableBuilder<TextEditingValue>(
                              valueListenable: _locationsCtrl,
                              builder: (context, value, _) =>
                                  _buildLocationValidationChips(value.text),
                            ),
                          ],
                        ),
                        Wrap(
                          spacing: 8,
                          runSpacing: 4,
                          crossAxisAlignment: WrapCrossAlignment.center,
                          children: [
                            InkWell(
                              onTap: () => _openUSCensusLocationDialog(forStandard: true),
                              child: const Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Icon(Icons.account_balance_rounded, size: 12, color: AppColors.cyan),
                                  SizedBox(width: 3),
                                  Text('US Census', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.w800)),
                                ],
                              ),
                            ),
                            InkWell(
                              onTap: () => _shuffleLocations(forStandard: true),
                              child: const Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Icon(Icons.shuffle_rounded, size: 12, color: AppColors.cyan),
                                  SizedBox(width: 3),
                                  Text('Shuffle', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.w700)),
                                ],
                              ),
                            ),
                            InkWell(
                              onTap: () => _handleGenerateAiLocation(forStandard: true),
                              child: const Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Icon(Icons.location_on_rounded, size: 12, color: AppColors.cyan),
                                  SizedBox(width: 3),
                                  Text('AI Cities', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.w800)),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    TextField(
                      controller: _locationsCtrl,
                      maxLines: 2,
                      decoration: const InputDecoration(hintText: 'Dallas, Texas\nOrlando, Florida'),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Wrap(
                      alignment: WrapAlignment.spaceBetween,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: 6,
                      runSpacing: 4,
                      children: [
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Text('Tags (comma-separated):', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                            const SizedBox(width: 4),
                            IconButton(
                              tooltip: 'Copy Tags',
                              padding: EdgeInsets.zero,
                              constraints: const BoxConstraints(),
                              icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.textMuted),
                              onPressed: () => _copyToClipboard(_tagsCtrl.text, 'Tags'),
                            ),
                          ],
                        ),

                        if (widget.onGenerateTags != null)
                          InkWell(
                            onTap: _aiBusy
                                ? null
                                : () async {
                                    final title = _titlesCtrl.text.split('\n').where((s) => s.trim().isNotEmpty).firstOrNull ?? '';
                                    if (title.isEmpty) {
                                      ScaffoldMessenger.of(context).showSnackBar(
                                        const SnackBar(content: Text('Please enter at least one title first.')),
                                      );
                                      return;
                                    }
                                    _refreshUi(() => _aiBusy = true);
                                    try {
                                      final tags = await widget.onGenerateTags!(title, _category);
                                      if (tags != null && tags.isNotEmpty) {
                                        _refreshUi(() => _tagsCtrl.text = tags);
                                      }
                                    } catch (e) {
                                      if (mounted) {
                                        ScaffoldMessenger.of(context).showSnackBar(
                                          SnackBar(content: Text('Tags AI error: $e'), backgroundColor: AppColors.danger),
                                        );
                                      }
                                    } finally {
                                      if (mounted) _refreshUi(() => _aiBusy = false);
                                    }
                                  },
                            child: const Text('AI 20 Tags', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.w800)),
                          ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    TextField(
                      controller: _tagsCtrl,
                      maxLines: 2,
                      decoration: const InputDecoration(hintText: 'marketplace, deal, item, sale, fast delivery'),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Marketplace Meetup & Delivery Options Buttons
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Meetup & Delivery Options:',
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 10,
                runSpacing: 8,
                children: _standardOptions.keys.map((key) {
                  return _buildOptionToggle(
                    key: key,
                    value: _standardOptions[key] ?? false,
                    onChanged: (val) => _refreshUi(() => _standardOptions[key] = val),
                    isLight: Theme.of(context).brightness == Brightness.light,
                  );
                }).toList(),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Photo Gallery Strip with Mode Selector & AI Photo Generator Button
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 12,
            runSpacing: 10,
            children: [
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text('Listing Photos (${_standardImages.length} added):', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
                  const SizedBox(width: 10),
                  // Segmented Toggle for Photo Allocation Mode
                  Container(
                    padding: const EdgeInsets.all(3),
                    decoration: BoxDecoration(
                      color: Theme.of(context).brightness == Brightness.light ? const Color(0xFFF1F5F9) : const Color(0xFF171B28),
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: Theme.of(context).brightness == Brightness.light ? AppColors.lightBorder : AppColors.border),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        InkWell(
                          onTap: () => _refreshUi(() => _imageMode = 'One by One'),
                          borderRadius: BorderRadius.circular(7),
                          child: AnimatedContainer(
                            duration: const Duration(milliseconds: 150),
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                            decoration: BoxDecoration(
                              color: _imageMode == 'One by One' ? AppColors.primary : Colors.transparent,
                              borderRadius: BorderRadius.circular(7),
                            ),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Icon(
                                  Icons.looks_one_rounded,
                                  size: 14,
                                  color: _imageMode == 'One by One' ? Colors.white : (Theme.of(context).brightness == Brightness.light ? AppColors.lightTextMuted : AppColors.textMuted),
                                ),
                                const SizedBox(width: 4),
                                Text(
                                  'One by One (1/Ad)',
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: _imageMode == 'One by One' ? FontWeight.w800 : FontWeight.w600,
                                    color: _imageMode == 'One by One' ? Colors.white : (Theme.of(context).brightness == Brightness.light ? AppColors.lightTextMuted : AppColors.textMuted),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                        const SizedBox(width: 4),
                        InkWell(
                          onTap: () => _refreshUi(() => _imageMode = 'All in Each'),
                          borderRadius: BorderRadius.circular(7),
                          child: AnimatedContainer(
                            duration: const Duration(milliseconds: 150),
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                            decoration: BoxDecoration(
                              color: _imageMode == 'All in Each' ? AppColors.primary : Colors.transparent,
                              borderRadius: BorderRadius.circular(7),
                            ),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Icon(
                                  Icons.collections_rounded,
                                  size: 14,
                                  color: _imageMode == 'All in Each' ? Colors.white : (Theme.of(context).brightness == Brightness.light ? AppColors.lightTextMuted : AppColors.textMuted),
                                ),
                                const SizedBox(width: 4),
                                Text(
                                  'All Photos in Every Ad',
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: _imageMode == 'All in Each' ? FontWeight.w800 : FontWeight.w600,
                                    color: _imageMode == 'All in Each' ? Colors.white : (Theme.of(context).brightness == Brightness.light ? AppColors.lightTextMuted : AppColors.textMuted),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  if (widget.onGenerateImages != null)
                    FilledButton.tonalIcon(
                      onPressed: _aiBusy ? null : () => _handleGenerateAiPhotos(forStandard: true),
                      style: FilledButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      ),
                      icon: const Icon(Icons.auto_awesome_rounded, size: 14, color: AppColors.cyan),
                      label: const Text('AI Photos', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800)),
                    ),
                  if (widget.onShuffleImages != null && _standardImages.isNotEmpty)
                    OutlinedButton.icon(
                      onPressed: () => _handleShuffleImages(forStandard: true),
                      icon: const Icon(Icons.shuffle_rounded, size: 14),
                      label: const Text('Shuffle Photos', style: TextStyle(fontSize: 12)),
                    ),
                  OutlinedButton.icon(
                    onPressed: () => _addFolderPhotos(forStandard: true),
                    icon: const Icon(Icons.folder_open_rounded, size: 14),
                    label: const Text('Add Folder', style: TextStyle(fontSize: 12)),
                  ),
                  FilledButton.icon(
                    onPressed: () => _pickImages(forStandard: true),
                    icon: const Icon(Icons.add_photo_alternate_rounded, size: 14),
                    label: const Text('Add Photos', style: TextStyle(fontSize: 12)),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 8),
          _buildImageThumbnailGrid(_standardImages, forStandard: true),
        ],
      ),
    );
  }


  Widget _buildOptionToggle({
    required String key,
    required bool value,
    required ValueChanged<bool> onChanged,
    required bool isLight,
  }) {
    String label;
    IconData icon;
    String hint;

    switch (key) {
      case 'public_meetup':
        label = 'Public Meetup';
        icon = Icons.handshake_outlined;
        hint = 'Meet buyer at a public location';
        break;
      case 'door_pickup':
        label = 'Door Pickup';
        icon = Icons.home_outlined;
        hint = 'Buyer picks up at your door';
        break;
      case 'door_dropoff':
        label = 'Door Drop-off';
        icon = Icons.local_shipping_outlined;
        hint = 'Drop off at buyer door';
        break;
      case 'hide_from_friends':
        label = 'Hide from Friends';
        icon = Icons.visibility_off_outlined;
        hint = 'Do not show listing to your Facebook friends';
        break;
      case 'change_browsing_location':
        label = 'Auto Switch Location';
        icon = Icons.location_searching_rounded;
        hint = 'Automatically switch browsing location to match item city';
        break;
      default:
        label = key
            .replaceAll('_', ' ')
            .split(' ')
            .map((w) => w.isNotEmpty ? '${w[0].toUpperCase()}${w.substring(1)}' : '')
            .join(' ');
        icon = Icons.check_box_outlined;
        hint = '';
    }

    final activeBorder = isLight ? AppColors.lightPrimary : AppColors.cyan;
    final activeBg = isLight
        ? AppColors.lightPrimary.withValues(alpha: 0.10)
        : AppColors.cyan.withValues(alpha: 0.15);
    final inactiveBg = isLight
        ? AppColors.lightSurfaceLayer
        : Colors.white.withValues(alpha: 0.03);
    final inactiveBorder = isLight ? AppColors.lightBorder : AppColors.border;

    return Tooltip(
      message: hint,
      waitDuration: const Duration(milliseconds: 500),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: () => onChanged(!value),
          borderRadius: BorderRadius.circular(9),
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 150),
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
            decoration: BoxDecoration(
              color: value ? activeBg : inactiveBg,
              borderRadius: BorderRadius.circular(9),
              border: Border.all(
                color: value ? activeBorder : inactiveBorder,
                width: value ? 1.5 : 1.0,
              ),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  value ? Icons.check_circle_rounded : icon,
                  size: 15,
                  color: value
                      ? (isLight ? AppColors.lightPrimary : AppColors.cyan)
                      : (isLight ? AppColors.lightTextMuted : AppColors.textMuted),
                ),
                const SizedBox(width: 6),
                Text(
                  label,
                  style: TextStyle(
                    fontSize: 11.5,
                    fontWeight: value ? FontWeight.w700 : FontWeight.w500,
                    color: value
                        ? (isLight ? AppColors.lightPrimary : Colors.white)
                        : (isLight ? AppColors.lightTextSecondary : AppColors.textSecondary),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildFooter() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
      child: Row(
        children: [
          const Expanded(
            child: Text(
              'All item data, tags, options, and photos will be saved for this listing group.',
              style: TextStyle(color: AppColors.textMuted, fontSize: 11),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
          ),
          const SizedBox(width: 14),
          OutlinedButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          const SizedBox(width: 10),
          FilledButton.icon(
            onPressed: _saving ? null : _handleSave,
            style: FilledButton.styleFrom(
              backgroundColor: AppColors.primary,
              padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
            ),
            icon: _saving
                ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Icon(Icons.save_rounded, size: 18),
            label: const Text('Save Listing Data', style: TextStyle(fontWeight: FontWeight.w800)),
          ),
        ],
      ),
    );
  }
}
