import os

def update_ui():
    path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\widgets\item_data_dialog.dart'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # The region around line 3302:
    # Instead of half-row for _pTagsCtrl and _productLocationsCtrl,
    # let's have _pTagsCtrl as a single full field, followed by the dedicated State & Locations distributor box!

    old_block = """                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Row(
                                children: [
                                  const Text('Tags', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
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
                    ),
                    const SizedBox(width: 10),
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
                                  const Text('Target USA City:', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                                  IconButton(
                                    tooltip: 'Copy Location',
                                    padding: EdgeInsets.zero,
                                    constraints: const BoxConstraints(),
                                    icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.textMuted),
                                    onPressed: () => _copyToClipboard(_productLocationsCtrl.text, 'Location'),
                                  ),
                                  _buildLocationValidationChips(_productLocationsCtrl.text),
                                ],
                              ),
                              Wrap(
                                spacing: 8,
                                runSpacing: 4,
                                crossAxisAlignment: WrapCrossAlignment.center,
                                children: [
                                  InkWell(
                                    onTap: () => _openUSCensusLocationDialog(forStandard: false),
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
                                  InkWell(
                                    onTap: _openStateCityAutoDistributionDialog,
                                    child: const Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(Icons.map_rounded, size: 12, color: AppColors.cyan),
                                        SizedBox(width: 3),
                                        Text('Auto-Set State Cities', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.w800)),
                                      ],
                                    ),
                                  ),
                                  InkWell(
                                    onTap: _autoArrangeLocations,
                                    child: const Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(Icons.alt_route_rounded, size: 12, color: AppColors.cyan),
                                        SizedBox(width: 3),
                                        Text('Auto-Distribute', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.w700)),
                                      ],
                                    ),
                                  ),
                                  InkWell(
                                    onTap: () => _handleGenerateAiLocation(forStandard: false),
                                    child: const Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(Icons.location_on_rounded, size: 12, color: AppColors.cyan),
                                        SizedBox(width: 3),
                                        Text('AI City', style: TextStyle(color: AppColors.cyan, fontSize: 11, fontWeight: FontWeight.w800)),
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
                            decoration: const InputDecoration(labelText: 'Target USA Cities', hintText: 'Dallas, Texas'),
                            onChanged: (_) => _saveCurrentProductFields(),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),"""

    new_block = """                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Row(
                                children: [
                                  const Text('Tags', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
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
                    ),
                  ],
                ),
                const SizedBox(height: 14),

                // ══════════════════════════════════════════════════════════════
                // DEDICATED STATE SELECTION & PRODUCT FOLDERS LOCATIONS DISTRIBUTOR
                // ══════════════════════════════════════════════════════════════
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.controlBorder,
                      width: 1.0,
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Container(
                            width: 28,
                            height: 28,
                            decoration: BoxDecoration(
                              color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: const Icon(PhosphorIcons.globe, size: 15, color: OmniSellerBrand.orange),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'State Selection & Product Folders Location Auto-Distributor',
                                  style: TextStyle(
                                    fontWeight: FontWeight.w700,
                                    fontSize: 13,
                                    color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                                  ),
                                ),
                                Text(
                                  'Select a US State or paste locations pool. Automatically pastes 1 unique location into every product folder (${_products.length} folders).',
                                  style: TextStyle(
                                    fontSize: 11,
                                    color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          OutlinedButton.icon(
                            onPressed: _openStateCityAutoDistributionDialog,
                            icon: const Icon(Icons.map_rounded, size: 14),
                            label: const Text('All 50 States', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                            style: OutlinedButton.styleFrom(
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),

                      // Quick US State Selection Chips
                      Wrap(
                        spacing: 6,
                        runSpacing: 6,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          Text(
                            'Quick State Select:',
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.w700,
                              color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
                            ),
                          ),
                          ...[
                            ('Texas', 'tx'),
                            ('California', 'ca'),
                            ('Florida', 'fl'),
                            ('New York', 'ny'),
                            ('Ohio', 'oh'),
                            ('Pennsylvania', 'pa'),
                            ('Illinois', 'il'),
                            ('Georgia', 'ga'),
                            ('North Carolina', 'nc'),
                            ('Michigan', 'mi'),
                          ].map((st) => InkWell(
                            onTap: () => _applyStateCitiesToProducts(st.$1, st.$2),
                            borderRadius: BorderRadius.circular(6),
                            child: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3.5),
                              decoration: BoxDecoration(
                                color: isLight ? Colors.white : AppColors.surface,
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
                        ],
                      ),
                      const SizedBox(height: 12),

                      // Multi-line Locations Box to Paste / View Pool
                      TextField(
                        controller: _productLocationsCtrl,
                        maxLines: 3,
                        minLines: 2,
                        decoration: InputDecoration(
                          labelText: 'Paste Target Locations / Cities Pool (One per line, or click a state above)',
                          hintText: 'Dallas, TX\\nHouston, TX\\nAustin, TX\\nSan Antonio, TX...',
                          alignLabelWithHint: true,
                          suffixIcon: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              IconButton(
                                tooltip: 'Copy Locations Pool',
                                icon: const Icon(Icons.copy_rounded, size: 14),
                                onPressed: () => _copyToClipboard(_productLocationsCtrl.text, 'Locations Pool'),
                              ),
                              IconButton(
                                tooltip: 'Shuffle Pool',
                                icon: const Icon(Icons.shuffle_rounded, size: 14),
                                onPressed: () => _shuffleLocations(forStandard: false),
                              ),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(height: 10),

                      // Action Button Row
                      Wrap(
                        spacing: 10,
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
                            icon: const Icon(PhosphorIcons.arrowsClockwise, size: 15),
                            label: Text(
                              'Auto-Paste 1 Location to Every Product Folder (${_products.length})',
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
                                  setState(() {});
                                },
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),"""

    if old_block in content:
        content = content.replace(old_block, new_block)
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(content)
        print("Replaced location block in item_data_dialog.dart")
    else:
        print("Could not find old_block")

if __name__ == '__main__':
    update_ui()
