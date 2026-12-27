part of 'item_data_dialog.dart';

extension _ItemDataProductsTabExt on _ItemDataDialogState {
  Widget _buildProductsModeView() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final view = Row(
      children: [
        // Left Panel: Product List
        Container(
          width: 240,
          decoration: BoxDecoration(
            color: isLight
                ? Colors.black.withValues(alpha: 0.025)
                : Colors.white.withValues(alpha: 0.03),
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
          ),
          padding: const EdgeInsets.all(12),
          margin: const EdgeInsets.fromLTRB(16, 16, 0, 16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Text('Products', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 14)),
                  const Spacer(),
                  IconButton(
                    tooltip: 'Duplicate Selected Product',
                    icon: const Icon(Icons.copy_rounded, size: 16, color: AppColors.cyan),
                    onPressed: _products.isNotEmpty ? () => _duplicateProduct(_selectedProductIndex) : null,
                  ),
                  IconButton(
                    tooltip: 'Add Product Item',
                    icon: const Icon(Icons.add_circle_outline_rounded, size: 18, color: AppColors.cyan),
                    onPressed: () {
                      _saveCurrentProductFields();
                      _refreshUi(() {
                        _products.add({
                          'title': 'Product #${_products.length + 1}',
                          'price': '100',
                          'category': _category,
                          'condition': _condition,
                          'tags': '',
                          'description': '',
                          'locations': '',
                          'images': <String>[],
                          'options': Map<String, bool>.from(_standardOptions),
                        });
                        _selectedProductIndex = _products.length - 1;
                        _syncSelectedProductToFields();
                      });
                    },
                  ),
                ],
              ),
              const SizedBox(height: 6),
              OutlinedButton.icon(
                onPressed: _products.isNotEmpty ? () => _duplicateProduct(_selectedProductIndex) : null,
                style: OutlinedButton.styleFrom(
                  minimumSize: const Size(double.infinity, 34),
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                ),
                icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.cyan),
                label: const Text('Duplicate Product', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
              ),
              const SizedBox(height: 6),
              OutlinedButton.icon(
                onPressed: _loadFolderAsProducts,
                style: OutlinedButton.styleFrom(
                  minimumSize: const Size(double.infinity, 34),
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                ),
                icon: const Icon(Icons.folder_open_rounded, size: 14),
                label: const Text('Import Folders (1..N)', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: _importCsvCatalog,
                      style: OutlinedButton.styleFrom(
                        minimumSize: const Size(0, 34),
                        padding: const EdgeInsets.symmetric(horizontal: 6),
                      ),
                      icon: const Icon(Icons.table_chart_rounded, size: 14, color: AppColors.cyan),
                      label: const Text('Import CSV', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                    ),
                  ),
                  const SizedBox(width: 6),
                  IconButton(
                    tooltip: 'CSV Format & Template Help',
                    icon: const Icon(Icons.help_outline_rounded, size: 16, color: AppColors.textMuted),
                    onPressed: _showCsvTemplateDialog,
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  Expanded(
                    child: FilledButton.icon(
                      onPressed: _aiBusy ? null : _handleAutoFulfillFromFirst,
                      style: FilledButton.styleFrom(
                        backgroundColor: AppColors.violet,
                        foregroundColor: Colors.white,
                        minimumSize: const Size(0, 36),
                        padding: const EdgeInsets.symmetric(horizontal: 6),
                      ),
                      icon: _aiBusy
                          ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                          : const Icon(Icons.auto_fix_high_rounded, size: 15),
                      label: const Text('Auto-Fulfill from #1', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w900)),
                    ),
                  ),
                  if (widget.onGenerateScratch != null) ...[
                    const SizedBox(width: 6),
                    FilledButton.icon(
                      onPressed: _aiBusy ? null : () => _openAiScratchGenerator(forStandard: false),
                      style: FilledButton.styleFrom(
                        backgroundColor: AppColors.cyan,
                        foregroundColor: Colors.white,
                        minimumSize: const Size(0, 36),
                        padding: const EdgeInsets.symmetric(horizontal: 10),
                      ),
                      icon: const Icon(Icons.auto_awesome_rounded, size: 15),
                      label: const Text('AI Scratch', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w900)),
                    ),
                  ],
                ],
              ),
              const SizedBox(height: 10),
              const Divider(color: AppColors.border, height: 1),
              const SizedBox(height: 8),

              // Multi-select Select All Header
              Row(
                children: [
                  SizedBox(
                    width: 20,
                    height: 20,
                    child: Checkbox(
                      value: _products.isNotEmpty && _selectedProductIndices.length == _products.length,
                      tristate: _selectedProductIndices.isNotEmpty && _selectedProductIndices.length < _products.length,
                      materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
                      onChanged: (val) {
                        _refreshUi(() {
                          if (val == true) {
                            _selectedProductIndices.addAll(List.generate(_products.length, (i) => i));
                          } else {
                            _selectedProductIndices.clear();
                          }
                        });
                      },
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    _selectedProductIndices.isNotEmpty
                        ? '${_selectedProductIndices.length}/${_products.length} selected'
                        : 'Select All',
                    style: const TextStyle(fontSize: 11, color: AppColors.textMuted, fontWeight: FontWeight.w700),
                  ),
                ],
              ),
              const SizedBox(height: 8),

              // Product ListView
              Expanded(
                child: ListView.builder(
                  itemCount: _products.length,
                  itemBuilder: (context, idx) {
                    final p = _products[idx];
                    final isSelected = idx == _selectedProductIndex;
                    final title = (p['title'] ?? 'Product #${idx + 1}').toString();
                    final imgCount = (p['images'] as List?)?.length ?? 0;

                    return InkWell(
                      onTap: () {
                        _saveCurrentProductFields();
                        _refreshUi(() {
                          _selectedProductIndex = idx;
                          _syncSelectedProductToFields();
                        });
                      },
                      borderRadius: BorderRadius.circular(10),
                      child: Container(
                        margin: const EdgeInsets.only(bottom: 6),
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                        decoration: BoxDecoration(
                          color: isSelected ? AppColors.primary.withValues(alpha: 0.25) : Colors.transparent,
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(
                            color: isSelected ? AppColors.primary : Colors.transparent,
                          ),
                        ),
                        child: Row(
                          children: [
                            SizedBox(
                              width: 20,
                              height: 20,
                              child: Checkbox(
                                value: _selectedProductIndices.contains(idx),
                                materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
                                onChanged: (val) {
                                  _refreshUi(() {
                                    if (val == true) {
                                      _selectedProductIndices.add(idx);
                                    } else {
                                      _selectedProductIndices.remove(idx);
                                    }
                                  });
                                },
                              ),
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    title.isNotEmpty ? title : 'Product #${idx + 1}',
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      color: isSelected
                                          ? (isLight ? OmniSellerBrand.orange : AppColors.cyan)
                                          : (isLight ? OmniSellerLightTokens.text : AppColors.textPrimary),
                                      fontWeight: FontWeight.w700,
                                      fontSize: 12,
                                    ),
                                  ),
                                  Text(
                                    '$imgCount photos • \$${p['price'] ?? '0'}',
                                    style: TextStyle(
                                      color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                                      fontSize: 10,
                                    ),
                                  ),
                                  if ((p['location'] ?? (p['locations'] is List && (p['locations'] as List).isNotEmpty ? p['locations'][0] : '')).toString().trim().isNotEmpty) ...[
                                    const SizedBox(height: 2),
                                    Text(
                                      (p['location'] ?? (p['locations'] is List && (p['locations'] as List).isNotEmpty ? p['locations'][0] : '')).toString().trim(),
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: const TextStyle(
                                        color: OmniSellerBrand.orange,
                                        fontSize: 9.5,
                                        fontWeight: FontWeight.w600,
                                      ),
                                    ),
                                  ],
                                ],
                              ),
                            ),
                            IconButton(
                              tooltip: 'Duplicate Product',
                              icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.cyan),
                              onPressed: () => _duplicateProduct(idx),
                            ),
                            if (_products.length > 1)
                              IconButton(
                                tooltip: 'Delete Product',
                                icon: const Icon(Icons.delete_outline_rounded, size: 14, color: AppColors.danger),
                                onPressed: () {
                                  _refreshUi(() {
                                    _products.removeAt(idx);
                                    if (_selectedProductIndex >= _products.length) {
                                      _selectedProductIndex = _products.length - 1;
                                    }
                                    _syncSelectedProductToFields();
                                  });
                                },
                              ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
              ),
            ],
          ),
        ),
        const SizedBox(width: 16),

        // Right Panel: Selected Product Editor
        Expanded(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        'Editing Product #${_selectedProductIndex + 1}: ${_pTitleCtrl.text.isNotEmpty ? _pTitleCtrl.text : "Untitled"}',
                        style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: AppColors.cyan),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: () => _openUltraAiStudio(mode: AiListingPreviewMode.full, forStandard: false),
                      style: FilledButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      ),
                      icon: const Icon(Icons.auto_awesome_rounded, size: 14, color: AppColors.cyan),
                      label: const Text('AI Auto-Fill', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800)),
                    ),
                    const SizedBox(width: 8),
                    OutlinedButton.icon(
                      onPressed: _products.isNotEmpty ? () => _duplicateProduct(_selectedProductIndex) : null,
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      ),
                      icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.cyan),
                      label: const Text('Duplicate', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
                    ),
                  ],
                ),
                const SizedBox(height: 12),

                // Title & Price
                Row(
                  children: [
                    Expanded(
                      flex: 3,
                      child: TextField(
                        controller: _pTitleCtrl,
                        decoration: InputDecoration(
                          labelText: 'Product Title',
                          hintText: 'e.g. Modern Accent Chair',
                          suffixIcon: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              IconButton(
                                tooltip: 'Copy Title',
                                padding: EdgeInsets.zero,
                                constraints: const BoxConstraints(),
                                icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.textMuted),
                                onPressed: () => _copyToClipboard(_pTitleCtrl.text, 'Title'),
                              ),
                              InkWell(
                                onTap: () => _handleGenerateAiTitle(forStandard: false),
                                child: const Padding(
                                  padding: EdgeInsets.symmetric(horizontal: 8),
                                  child: Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Icon(Icons.auto_awesome_rounded, size: 14, color: AppColors.cyan),
                                      SizedBox(width: 4),
                                      Text('AI Title', style: TextStyle(color: AppColors.cyan, fontSize: 10, fontWeight: FontWeight.w800)),
                                    ],
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                        onChanged: (_) => _saveCurrentProductFields(),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      flex: 1,
                      child: TextField(
                        controller: _pPriceCtrl,
                        decoration: const InputDecoration(labelText: 'Price (\$)'),
                        keyboardType: TextInputType.number,
                        onChanged: (_) => _saveCurrentProductFields(),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),

                // Category & Condition & Availability
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        key: ValueKey('pCat_$_selectedProductIndex'),
                        isExpanded: true,
                        initialValue: _pCategory,
                        decoration: const InputDecoration(labelText: 'Category'),
                        items: ItemDataDialog.categories
                            .map((c) => DropdownMenuItem(value: c, child: Text(c, overflow: TextOverflow.ellipsis)))
                            .toList(),
                        onChanged: (v) {
                          _refreshUi(() => _pCategory = v ?? _pCategory);
                          _saveCurrentProductFields();
                        },
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        key: ValueKey('pCond_$_selectedProductIndex'),
                        isExpanded: true,
                        initialValue: _pCondition,
                        decoration: const InputDecoration(labelText: 'Condition'),
                        items: ItemDataDialog.conditions
                            .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                            .toList(),
                        onChanged: (v) {
                          _refreshUi(() => _pCondition = v ?? _pCondition);
                          _saveCurrentProductFields();
                        },
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        key: ValueKey('pAvail_$_selectedProductIndex'),
                        isExpanded: true,
                        initialValue: _pAvailability,
                        decoration: const InputDecoration(labelText: 'Availability'),
                        items: ItemDataDialog.availabilities
                            .map((a) => DropdownMenuItem(value: a, child: Text(a, overflow: TextOverflow.ellipsis)))
                            .toList(),
                        onChanged: (v) {
                          _refreshUi(() => _pAvailability = v ?? _pAvailability);
                          _saveCurrentProductFields();
                        },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),

                // Description with AI button
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: 6,
                  runSpacing: 4,
                  children: [
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Text('Product Description:', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                        const SizedBox(width: 4),
                        IconButton(
                          tooltip: 'Copy Description',
                          padding: EdgeInsets.zero,
                          constraints: const BoxConstraints(),
                          icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.textMuted),
                          onPressed: () => _copyToClipboard(_pDescCtrl.text, 'Description'),
                        ),
                      ],
                    ),
                    if (widget.onImproveWithAi != null || widget.onGenerateDescription != null)
                      TextButton.icon(
                        onPressed: () => _handleAiImproveDescCustom(forStandard: false),
                        icon: const Icon(Icons.auto_awesome_rounded, size: 14, color: AppColors.cyan),
                        label: const Text('Improve Description with AI', style: TextStyle(fontSize: 11, color: AppColors.cyan)),
                      ),
                  ],
                ),
                const SizedBox(height: 6),
                TextField(
                  controller: _pDescCtrl,
                  maxLines: 3,
                  decoration: const InputDecoration(hintText: 'Product specifications and details...'),
                  onChanged: (_) => _saveCurrentProductFields(),
                ),
                const SizedBox(height: 12),

                // Tags Field
                Column(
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
                            const Text('Tags (20 SEO terms):', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                            const SizedBox(width: 4),
                            IconButton(
                              tooltip: 'Copy Tags',
                              padding: EdgeInsets.zero,
                              constraints: const BoxConstraints(),
                              icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.textMuted),
                              onPressed: () => _copyToClipboard(_pTagsCtrl.text, 'Tags'),
                            ),
                          ],
                        ),
                        InkWell(
                          onTap: () => _handleGenerateAiTagsCustom(forStandard: false),
                          child: const Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(Icons.auto_awesome_rounded, size: 12, color: AppColors.cyan),
                              SizedBox(width: 4),
                              Text('AI 20 Tags', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.w800)),
                            ],
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    TextField(
                      controller: _pTagsCtrl,
                      decoration: const InputDecoration(labelText: 'Tags (comma-separated)', hintText: 'chair, furniture, sale'),
                      onChanged: (_) => _saveCurrentProductFields(),
                    ),
                  ],
                ),
                const SizedBox(height: 14),

                // Dedicated State & Multi-Folder Locations Distributor Card
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
                      width: 0.8,
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      // Header
                      Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.all(6),
                            decoration: BoxDecoration(
                              color: OmniSellerBrand.orange.withValues(alpha: 0.15),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: const Icon(Icons.location_on_rounded, size: 18, color: OmniSellerBrand.orange),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const Text(
                                  'State Selection & Multi-Folder Locations Distributor',
                                  style: TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: OmniSellerBrand.orange),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  'Select a US State or paste locations. The bot automatically pastes 1 unique location into every product folder ( folders created).',
                                  style: TextStyle(
                                    fontSize: 11,
                                    color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),

                      // State Selector Row (Quick chips + 50 states dialog)
                      Wrap(
                        spacing: 6,
                        runSpacing: 6,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          const Text(
                            'Select State:',
                            style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700),
                          ),
                          ...[
                            ('Texas', 'tx'),
                            ('California', 'ca'),
                            ('Florida', 'fl'),
                            ('New York', 'ny'),
                            ('Ohio', 'oh'),
                            ('Pennsylvania', 'pa'),
                            ('Georgia', 'ga'),
                            ('Illinois', 'il'),
                            ('North Carolina', 'nc'),
                            ('Michigan', 'mi'),
                          ].map((st) => InkWell(
                            onTap: () => _applyStateCitiesToProducts(st.$1, st.$2),
                            borderRadius: BorderRadius.circular(6),
                            child: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                              decoration: BoxDecoration(
                                color: isLight ? Colors.white : AppColors.surfaceStrong,
                                borderRadius: BorderRadius.circular(6),
                                border: Border.all(
                                  color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
                                  width: 0.8,
                                ),
                              ),
                              child: Text(
                                st.$1,
                                style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600),
                              ),
                            ),
                          )),
                          OutlinedButton.icon(
                            onPressed: _openStateCityAutoDistributionDialog,
                            icon: const Icon(Icons.travel_explore_rounded, size: 14, color: AppColors.cyan),
                            label: const Text('All 50 US States...', style: TextStyle(fontSize: 11, color: AppColors.cyan, fontWeight: FontWeight.w700)),
                            style: OutlinedButton.styleFrom(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                              minimumSize: Size.zero,
                              tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),

                      // Paste Locations Pool Box
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Wrap(
                            alignment: WrapAlignment.spaceBetween,
                            crossAxisAlignment: WrapCrossAlignment.center,
                            spacing: 8,
                            runSpacing: 4,
                            children: [
                              Wrap(
                                crossAxisAlignment: WrapCrossAlignment.center,
                                spacing: 4,
                                children: [
                                  const Text(
                                    'Paste Target Locations Pool:',
                                    style: TextStyle(fontWeight: FontWeight.w700, fontSize: 11.5),
                                  ),
                                  IconButton(
                                    tooltip: 'Copy Locations',
                                    padding: EdgeInsets.zero,
                                    constraints: const BoxConstraints(),
                                    icon: const Icon(Icons.copy_rounded, size: 13, color: AppColors.textMuted),
                                    onPressed: () => _copyToClipboard(_productLocationsCtrl.text, 'Locations'),
                                  ),
                                  ValueListenableBuilder<TextEditingValue>(
                                    valueListenable: _productLocationsCtrl,
                                    builder: (context, value, _) =>
                                        _buildLocationValidationChips(value.text),
                                  ),
                                ],
                              ),
                              Wrap(
                                spacing: 6,
                                runSpacing: 4,
                                children: [
                                  InkWell(
                                    onTap: () => _shuffleLocations(forStandard: false),
                                    child: const Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(Icons.shuffle_rounded, size: 12, color: AppColors.cyan),
                                        SizedBox(width: 3),
                                        Text('Shuffle', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.w700)),
                                      ],
                                    ),
                                  ),
                                  const SizedBox(width: 4),
                                  InkWell(
                                    onTap: () {
                                      _productLocationsCtrl.clear();
                                      _saveCurrentProductFields();
                                      _refreshUi(() {});
                                    },
                                    child: const Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(Icons.clear_all_rounded, size: 12, color: AppColors.danger),
                                        SizedBox(width: 3),
                                        Text('Clear Pool', style: TextStyle(color: AppColors.danger, fontSize: 11, fontWeight: FontWeight.w700)),
                                      ],
                                    ),
                                  ),
                                ],
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          TextField(
                            controller: _productLocationsCtrl,
                            maxLines: 3,
                            style: const TextStyle(fontSize: 12, fontFamily: 'monospace'),
                            decoration: const InputDecoration(
                              hintText: 'Paste cities or states (one per line or comma-separated):\nDallas, TX\nHouston, TX\nAustin, TX\nSan Antonio, TX',
                              border: OutlineInputBorder(),
                              contentPadding: EdgeInsets.all(10),
                            ),
                            onChanged: (_) => _saveCurrentProductFields(),
                          ),
                        ],
                      ),
                      const SizedBox(height: 10),

                      // Auto-Paste Action Buttons
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        alignment: WrapAlignment.spaceBetween,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          FilledButton.icon(
                            onPressed: _autoArrangeLocations,
                            style: FilledButton.styleFrom(
                              backgroundColor: OmniSellerBrand.orange,
                              foregroundColor: Colors.white,
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                            ),
                            icon: const Icon(Icons.alt_route_rounded, size: 15),
                            label: Text(
                              'Auto-Paste 1 Location to Every Product Folder ()',
                              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700),
                            ),
                          ),
                          Wrap(
                            spacing: 8,
                            runSpacing: 4,
                            children: [
                              OutlinedButton.icon(
                                onPressed: () => _openUSCensusLocationDialog(forStandard: false),
                                icon: const Icon(Icons.account_balance_rounded, size: 13),
                                label: const Text('US Census (50 States)', style: TextStyle(fontSize: 11)),
                                style: OutlinedButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6)),
                              ),
                              OutlinedButton.icon(
                                onPressed: () => _handleGenerateAiLocation(forStandard: false),
                                icon: const Icon(Icons.auto_awesome_rounded, size: 13),
                                label: const Text('AI Cities', style: TextStyle(fontSize: 11)),
                                style: OutlinedButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6)),
                              ),
                            ],
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),

                      // Current Product Folder Assigned Location Box
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                        decoration: BoxDecoration(
                          color: isLight ? Colors.white : AppColors.surface,
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(
                            color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
                            width: 0.8,
                          ),
                        ),
                        child: Row(
                          children: [
                            const Text(
                              'Current Folder Assigned Location:',
                              style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: TextField(
                                controller: _currentProductLocationCtrl,
                                style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: OmniSellerBrand.orange),
                                decoration: const InputDecoration(
                                  isDense: true,
                                  contentPadding: EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                                  border: OutlineInputBorder(),
                                  hintText: 'e.g. Dallas, TX (auto-assigned from state/pool)',
                                ),
                                onChanged: (v) {
                                  _saveCurrentProductFields();
                                  _refreshUi(() {});
                                },
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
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
                      children: _pOptions.keys.map((key) {
                        return _buildOptionToggle(
                          key: key,
                          value: _pOptions[key] ?? false,
                          onChanged: (val) {
                            _refreshUi(() => _pOptions[key] = val);
                            _saveCurrentProductFields();
                          },
                          isLight: Theme.of(context).brightness == Brightness.light,
                        );
                      }).toList(),
                    ),
                  ],
                ),
                const SizedBox(height: 14),

                // Photos Gallery with AI Photos Button
                Row(
                  children: [
                    Text('Product Photos (${_pImages.length} added):', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                    const Spacer(),

                    if (widget.onGenerateImages != null)
                      FilledButton.tonalIcon(
                        onPressed: _aiBusy ? null : () => _handleGenerateAiPhotos(forStandard: false),
                        style: FilledButton.styleFrom(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                        ),
                        icon: const Icon(Icons.auto_awesome_rounded, size: 14, color: AppColors.cyan),
                        label: const Text('AI Photos', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800)),
                      ),
                    const SizedBox(width: 8),
                    if (widget.onShuffleImages != null && _pImages.isNotEmpty)
                      OutlinedButton.icon(
                        onPressed: () => _handleShuffleImages(forStandard: false),
                        icon: const Icon(Icons.shuffle_rounded, size: 14),
                        label: const Text('Shuffle Photos', style: TextStyle(fontSize: 11)),
                      ),
                    const SizedBox(width: 8),
                    OutlinedButton.icon(
                        onPressed: () => _addFolderPhotos(forStandard: false),
                        icon: const Icon(Icons.folder_open_rounded, size: 14),
                        label: const Text('Add Folder', style: TextStyle(fontSize: 11)),
                      ),
                      const SizedBox(width: 8),
                      FilledButton.icon(
                        onPressed: () => _pickImages(forStandard: false),
                        icon: const Icon(Icons.add_photo_alternate_rounded, size: 14),
                        label: const Text('Add Photos', style: TextStyle(fontSize: 11)),
                      ),
                  ],
                ),
                const SizedBox(height: 8),
                _buildImageThumbnailGrid(_pImages, forStandard: false),
              ],
            ),
          ),
        ),
      ],
    );

    return Stack(
      children: [
        view,
        if (_selectedProductIndices.isNotEmpty)
          Positioned(
            bottom: 24,
            left: 260,
            right: 24,
            child: Center(
              child: _buildFloatingBatchDock(),
            ),
          ),
      ],
    );
  }

  Widget _buildFloatingBatchDock() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return ClipRRect(
      borderRadius: BorderRadius.circular(16),
      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 16, sigmaY: 16),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
          decoration: BoxDecoration(
            color: isLight ? Colors.white.withValues(alpha: 0.96) : const Color(0xF0121B2B),
            borderRadius: BorderRadius.circular(16),
            border: Border.all(
              color: isLight ? const Color(0xFF93C5FD) : AppColors.cyan.withValues(alpha: 0.6),
              width: 1.5,
            ),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withValues(alpha: isLight ? 0.12 : 0.45),
                blurRadius: 24,
                offset: const Offset(0, 8),
              ),
            ],
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              // Count pill
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                decoration: BoxDecoration(
                  color: AppColors.primary,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  '${_selectedProductIndices.length} Selected',
                  style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 11),
                ),
              ),
              const SizedBox(width: 12),

              // Bulk Price Edit
              FilledButton.tonalIcon(
                key: const ValueKey('batch_price_btn'),
                onPressed: _bulkEditSelectedPrices,
                style: FilledButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                ),
                icon: const Icon(Icons.attach_money_rounded, size: 15),
                label: const Text('Bulk Price', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
              ),
              const SizedBox(width: 8),

              // Bulk AI Optimize
              if (widget.onBulkImproveAi != null) ...[
                FilledButton.tonalIcon(
                  key: const ValueKey('batch_ai_optimize_btn'),
                  onPressed: _aiBusy ? null : _bulkAiOptimizeSelected,
                  style: FilledButton.styleFrom(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  ),
                  icon: const Icon(Icons.auto_awesome_rounded, size: 15, color: AppColors.cyan),
                  label: const Text('AI Optimize', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: AppColors.cyan)),
                ),
                const SizedBox(width: 8),
              ],

              // Bulk Duplicate
              OutlinedButton.icon(
                key: const ValueKey('batch_duplicate_btn'),
                onPressed: _duplicateSelectedProducts,
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                ),
                icon: const Icon(Icons.copy_rounded, size: 14),
                label: const Text('Duplicate', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
              ),
              const SizedBox(width: 8),

              // Bulk Delete
              OutlinedButton.icon(
                key: const ValueKey('batch_delete_btn'),
                onPressed: _deleteSelectedProducts,
                style: OutlinedButton.styleFrom(
                  foregroundColor: AppColors.danger,
                  side: BorderSide(color: AppColors.danger.withValues(alpha: 0.5)),
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                ),
                icon: const Icon(Icons.delete_outline_rounded, size: 14, color: AppColors.danger),
                label: const Text('Delete', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
              ),
              const SizedBox(width: 8),

              // Deselect All button
              IconButton(
                key: const ValueKey('batch_deselect_btn'),
                tooltip: 'Deselect all',
                icon: const Icon(Icons.close_rounded, size: 16),
                onPressed: () => _refreshUi(() => _selectedProductIndices.clear()),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildImageThumbnailGrid(List<String> images, {required bool forStandard}) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    if (images.isEmpty) {
      return Container(
        height: 96,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: isLight
              ? Colors.black.withValues(alpha: 0.02)
              : Colors.white.withValues(alpha: 0.02),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: isLight ? AppColors.lightBorder : AppColors.border,
            style: BorderStyle.solid,
          ),
        ),
        child: const Text('No photos added yet. Click "Add Photos", "Add Folder" or "AI Photos".', style: TextStyle(color: AppColors.textMuted, fontSize: 12)),
      );
    }

    return SizedBox(
      height: 104,
      child: ListView.builder(
        scrollDirection: Axis.horizontal,
        itemCount: images.length,
        itemBuilder: (ctx, idx) {
          final path = images[idx];
          final isCover = idx == 0;

          return Container(
            width: 96,
            height: 96,
            margin: const EdgeInsets.only(right: 10, top: 4),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(12),
              border: Border.all(
                color: isCover ? AppColors.warning : AppColors.border,
                width: isCover ? 2.0 : 1.0,
              ),
              image: DecorationImage(
                image: ResizeImage(FileImage(File(path)), width: 200),
                fit: BoxFit.cover,
              ),
              boxShadow: isCover
                  ? [
                      BoxShadow(
                        color: AppColors.warning.withValues(alpha: 0.3),
                        blurRadius: 8,
                        offset: const Offset(0, 2),
                      ),
                    ]
                  : null,
            ),
            child: Stack(
              children: [
                // Top controls: Cover badge / Set as Cover + Delete
                Positioned(
                  top: 4,
                  left: 4,
                  child: isCover
                      ? Container(
                          padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
                          decoration: BoxDecoration(
                            color: Colors.black.withValues(alpha: 0.75),
                            borderRadius: BorderRadius.circular(6),
                            border: Border.all(color: AppColors.warning, width: 1),
                          ),
                          child: const Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(Icons.star_rounded, size: 10, color: AppColors.warning),
                              SizedBox(width: 2),
                              Text('COVER', style: TextStyle(fontSize: 8, fontWeight: FontWeight.w900, color: AppColors.warning)),
                            ],
                          ),
                        )
                      : InkWell(
                          onTap: () {
                            _refreshUi(() {
                              final item = images.removeAt(idx);
                              images.insert(0, item);
                              if (!forStandard) _saveCurrentProductFields();
                            });
                          },
                          child: Container(
                            padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
                            decoration: BoxDecoration(
                              color: Colors.black.withValues(alpha: 0.75),
                              borderRadius: BorderRadius.circular(6),
                              border: Border.all(color: Colors.white.withValues(alpha: 0.4), width: 1),
                            ),
                            child: const Text('Set Cover', style: TextStyle(fontSize: 8, fontWeight: FontWeight.w700, color: Colors.white)),
                          ),
                        ),
                ),
                Positioned(
                  top: 4,
                  right: 4,
                  child: InkWell(
                    onTap: () {
                      _refreshUi(() {
                        images.removeAt(idx);
                        if (!forStandard) _saveCurrentProductFields();
                      });
                    },
                    child: Container(
                      decoration: const BoxDecoration(color: Colors.black87, shape: BoxShape.circle),
                      padding: const EdgeInsets.all(3),
                      child: const Icon(Icons.close_rounded, size: 12, color: Colors.redAccent),
                    ),
                  ),
                ),
                // Bottom Reorder arrows: Move Left / Move Right
                Positioned(
                  bottom: 4,
                  left: 4,
                  right: 4,
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      if (idx > 0)
                        InkWell(
                          onTap: () {
                            _refreshUi(() {
                              final item = images.removeAt(idx);
                              images.insert(idx - 1, item);
                              if (!forStandard) _saveCurrentProductFields();
                            });
                          },
                          child: Container(
                            decoration: BoxDecoration(color: Colors.black.withValues(alpha: 0.7), borderRadius: BorderRadius.circular(4)),
                            padding: const EdgeInsets.all(2),
                            child: const Icon(Icons.chevron_left_rounded, size: 14, color: Colors.white),
                          ),
                        )
                      else
                        const SizedBox(width: 14),
                      if (idx < images.length - 1)
                        InkWell(
                          onTap: () {
                            _refreshUi(() {
                              final item = images.removeAt(idx);
                              images.insert(idx + 1, item);
                              if (!forStandard) _saveCurrentProductFields();
                            });
                          },
                          child: Container(
                            decoration: BoxDecoration(color: Colors.black.withValues(alpha: 0.7), borderRadius: BorderRadius.circular(4)),
                            padding: const EdgeInsets.all(2),
                            child: const Icon(Icons.chevron_right_rounded, size: 14, color: Colors.white),
                          ),
                        )
                      else
                        const SizedBox(width: 14),
                    ],
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

}
