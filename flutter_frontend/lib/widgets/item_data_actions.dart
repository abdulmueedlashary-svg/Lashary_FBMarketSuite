part of 'item_data_dialog.dart';

extension _ItemDataActionsExt on _ItemDataDialogState {
  Future<void> _pickImages({required bool forStandard}) async {
    final result = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: const ['jpg', 'jpeg', 'png', 'webp'],
    );
    if (result.isNotEmpty) {
      final valid = result.map((f) => f.path).whereType<String>().where((p) => p.isNotEmpty).toList();
      _refreshUi(() {
        if (forStandard) {
          _standardImages.addAll(valid);
          if (_standardImages.length > 20) _standardImages = _standardImages.sublist(0, 20);
        } else {
          _pImages.addAll(valid);
          if (_pImages.length > 20) _pImages = _pImages.sublist(0, 20);
          _saveCurrentProductFields();
        }
      });
    }
  }

  Future<void> _handleGenerateAiPhotos({required bool forStandard}) async {
    if (widget.onGenerateImages == null) return;
    final title = forStandard
        ? (_titlesCtrl.text.split('\n').where((s) => s.trim().isNotEmpty).firstOrNull ?? '')
        : _pTitleCtrl.text.trim();
    final cat = forStandard ? _category : _pCategory;
    final desc = forStandard ? _descCtrl.text.trim() : _pDescCtrl.text.trim();
    final loc = forStandard
        ? (_locationsCtrl.text.split('\n').where((s) => s.trim().isNotEmpty).firstOrNull ?? 'USA')
        : (_productLocationsCtrl.text.trim().isNotEmpty ? _productLocationsCtrl.text.trim() : 'USA');
    final cond = forStandard ? _condition : _pCondition;
    final avail = forStandard ? _availability : _pAvailability;
    final price = forStandard ? _minPriceCtrl.text.trim() : _pPriceCtrl.text.trim();

    if (title.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter an item title first to guide AI image generation.')),
      );
      return;
    }

    final newPhotos = await showDialog<List<String>>(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => _AiPhotoGeneratorDialog(
        title: title,
        category: cat,
        description: desc,
        location: loc,
        onGenerate: widget.onGenerateImages!,
        condition: cond,
        availability: avail,
        price: price,
      ),
    );

    if (newPhotos != null && newPhotos.isNotEmpty) {
      _refreshUi(() {
        if (forStandard) {
          _standardImages.addAll(newPhotos);
          if (_standardImages.length > 20) _standardImages = _standardImages.sublist(0, 20);
        } else {
          _pImages.addAll(newPhotos);
          if (_pImages.length > 20) _pImages = _pImages.sublist(0, 20);
          _saveCurrentProductFields();
        }
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Generated and attached ${newPhotos.length} realistic marketplace photos!'),
            backgroundColor: AppColors.success,
          ),
        );
      }
    }
  }


  Future<void> _addFolderPhotos({required bool forStandard}) async {
    // ignore: deprecated_member_use
    final selectedDirectory = await FilePicker.getDirectoryPath(
      dialogTitle: 'Select Photos Folder',
    );
    if (selectedDirectory == null) return;
    final dir = Directory(selectedDirectory);
    if (!dir.existsSync()) return;

    final imgFiles = dir.listSync().whereType<File>().where((f) {
      final ext = f.path.toLowerCase();
      return ext.endsWith('.jpg') || ext.endsWith('.png') || ext.endsWith('.jpeg') || ext.endsWith('.webp') || ext.endsWith('.bmp');
    }).map((f) => f.path).toList();

    imgFiles.sort(naturalCompare);

    if (imgFiles.isNotEmpty) {
      _refreshUi(() {
        if (forStandard) {
          _standardImages.addAll(imgFiles);
          if (_standardImages.length > 50) _standardImages = _standardImages.sublist(0, 50);
        } else {
          _pImages.addAll(imgFiles);
          if (_pImages.length > 50) _pImages = _pImages.sublist(0, 50);
          _saveCurrentProductFields();
        }
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Imported ${imgFiles.length} photos in natural order!'),
            backgroundColor: AppColors.success,
          ),
        );
      }
    }
  }

  Future<void> _handleAutoFulfillFromFirst() async {
    if (widget.onFulfillAllFromFirst == null || _products.isEmpty) return;
    _saveCurrentProductFields();

    final p1Loc = (_products[0]['location'] ?? '').toString().trim();
    String defaultMetro = 'Dallas, TX';
    if (p1Loc.isNotEmpty) {
      for (final m in AiListingPreviewDialog.popularMetros) {
        if (p1Loc.toLowerCase().contains(m.split(',').first.toLowerCase())) {
          defaultMetro = m;
          break;
        }
      }
    }

    String selectedMetro = defaultMetro;
    String customMetroText = '';
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => OwnedTextControllerDialog(
        builder: (customMetroCtrl) => StatefulBuilder(
          builder: (context, setDlgState) {
            final isDark = Theme.of(context).brightness == Brightness.dark;
            final cardBg = isDark ? AppColors.surfaceStrong : AppColors.lightSurfaceLayer;
            final borderColor = isDark ? AppColors.border : AppColors.lightBorder;
            final textColor = isDark ? AppColors.textPrimary : AppColors.lightTextPrimary;
            final textMuted = isDark ? AppColors.textMuted : AppColors.lightTextMuted;

            return Dialog(
              backgroundColor: isDark ? const Color(0xFF131B2C) : Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(20),
                side: BorderSide(color: AppColors.violet.withValues(alpha: 0.5), width: 1.5),
              ),
              child: Container(
                width: 520,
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
                            color: AppColors.violet.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: const Icon(Icons.auto_fix_high_rounded, color: AppColors.violet, size: 22),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'AI Auto-Fulfill All from Listing #1',
                                style: TextStyle(color: textColor, fontWeight: FontWeight.w900, fontSize: 16),
                              ),
                              const SizedBox(height: 2),
                              Text(
                                'Propagates specs, generates unique titles & distributes suburbs',
                                style: TextStyle(color: textMuted, fontSize: 12),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 18),
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: isDark ? AppColors.surface : const Color(0xFFF1F5F9),
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: borderColor),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              const Icon(Icons.check_circle_outline_rounded, color: AppColors.success, size: 16),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Copies Category, Condition, Price & Availability from Listing #1',
                                  style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w600),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Row(
                            children: [
                              const Icon(Icons.check_circle_outline_rounded, color: AppColors.success, size: 16),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Synthesizes distinct high-CTR titles, clean bulleted copy & 20 SEO tags',
                                  style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w600),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Row(
                            children: [
                              const Icon(Icons.check_circle_outline_rounded, color: AppColors.success, size: 16),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Preserves every folder\'s unique photos (zero photo deletion)',
                                  style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w600),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 18),
                    Text(
                      'Target Metropolitan Market for Suburb Distribution *',
                      style: TextStyle(color: textColor, fontSize: 12, fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 6),
                    DropdownButtonFormField<String>(
                      initialValue: AiListingPreviewDialog.popularMetros.contains(selectedMetro) ? selectedMetro : 'Dallas, TX',
                      dropdownColor: cardBg,
                      style: TextStyle(color: textColor, fontSize: 13),
                      decoration: InputDecoration(
                        filled: true,
                        fillColor: cardBg,
                        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.violet, width: 1.5)),
                        prefixIcon: const Icon(Icons.location_city_rounded, size: 18, color: AppColors.violet),
                      ),
                      items: AiListingPreviewDialog.popularMetros.map((m) => DropdownMenuItem(value: m, child: Text(m))).toList(),
                      onChanged: (val) {
                        if (val != null) setDlgState(() => selectedMetro = val);
                      },
                    ),
                    if (selectedMetro == 'Custom City...') ...[
                      const SizedBox(height: 8),
                      TextField(
                        controller: customMetroCtrl,
                        style: TextStyle(color: textColor, fontSize: 13),
                        decoration: InputDecoration(
                          hintText: 'Enter custom city e.g. Sacramento, CA or Tampa, FL',
                          hintStyle: TextStyle(color: textMuted.withValues(alpha: 0.6), fontSize: 12),
                          filled: true,
                          fillColor: cardBg,
                          contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                          enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: BorderSide(color: borderColor)),
                          focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: AppColors.violet, width: 1.5)),
                        ),
                      ),
                    ],
                    const SizedBox(height: 22),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.end,
                      children: [
                        TextButton(
                          onPressed: () => Navigator.of(context).pop(false),
                          child: Text('Cancel', style: TextStyle(color: textMuted)),
                        ),
                        const SizedBox(width: 12),
                        FilledButton.icon(
                          onPressed: () {
                            customMetroText = customMetroCtrl.text.trim();
                            Navigator.of(context).pop(true);
                          },
                          icon: const Icon(Icons.auto_fix_high_rounded, size: 16),
                          label: Text('Auto-Fulfill ${_products.length} Listings'),
                          style: FilledButton.styleFrom(
                            backgroundColor: AppColors.violet,
                            foregroundColor: Colors.white,
                            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            );
          },
        ),
      ),
    );
    final targetCity = (selectedMetro == 'Custom City...' && customMetroText.isNotEmpty)
        ? customMetroText
        : selectedMetro;

    if (confirmed != true) return;

    if (!mounted) return;
    _refreshUi(() => _aiBusy = true);

    final isLight = Theme.of(context).brightness == Brightness.light;
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => Dialog(
        backgroundColor: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: BorderSide(color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
        ),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 28, vertical: 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const SizedBox(
                width: 44,
                height: 44,
                child: CircularProgressIndicator(strokeWidth: 3, color: OmniSellerBrand.orange),
              ),
              const SizedBox(height: 20),
              Text(
                'AI Auto-Fulfilling All Listings for $targetCity Suburbs...',
                style: TextStyle(
                  fontWeight: FontWeight.w800,
                  fontSize: 16,
                  color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'Propagating category, condition, price & availability from Listing #1, crafting unique titles & clean copy, 20 SEO tags, and rotating popular suburban cities while keeping each folder\'s unique photos intact!',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 11,
                  color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textMuted,
                ),
              ),
            ],
          ),
        ),
      ),
    );

    try {
      final productsSnapshot = List<Map<String, dynamic>>.from(_products.map((p) => Map<String, dynamic>.from(p)));
      final updated = await widget.onFulfillAllFromFirst!(products: productsSnapshot, targetCity: targetCity);
      if (mounted) Navigator.of(context, rootNavigator: true).pop();
      if (updated != null && updated.isNotEmpty) {
        _refreshUi(() {
          for (var i = 0; i < updated.length; i++) {
            if (i < _products.length) {
              _products[i] = Map<String, dynamic>.from(updated[i]);
            } else {
              _products.add(Map<String, dynamic>.from(updated[i]));
            }
          }
          _selectedProductIndex = 0;
          _syncSelectedProductToFields();
        });
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Auto-fulfilled ${_products.length} listings from Listing #1 with unique titles, clean copy & USA locations!'),
              backgroundColor: AppColors.success,
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        Navigator.of(context, rootNavigator: true).pop();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Auto-fulfill error: $e'), backgroundColor: AppColors.danger),
        );
      }
    } finally {
      if (mounted) _refreshUi(() => _aiBusy = false);
    }
  }

  Future<void> _loadFolderAsProducts() async {
    // ignore: deprecated_member_use
    final selectedDirectory = await FilePicker.getDirectoryPath(
      dialogTitle: 'Choose Product Photos Folder',
    );
    if (selectedDirectory == null) return;

    final dir = Directory(selectedDirectory);
    if (!dir.existsSync()) return;

    final subDirs = dir.listSync().whereType<Directory>().toList();
    subDirs.sort((a, b) => naturalCompare(a.path, b.path));

    if (subDirs.isEmpty) {
      final imgFiles = dir.listSync().whereType<File>().where((f) {
        final ext = f.path.toLowerCase();
        return ext.endsWith('.jpg') || ext.endsWith('.png') || ext.endsWith('.jpeg') || ext.endsWith('.webp') || ext.endsWith('.bmp');
      }).map((f) => f.path).toList();
      imgFiles.sort(naturalCompare);

      if (imgFiles.isNotEmpty) {
        _refreshUi(() {
          _products.add({
            'title': dir.uri.pathSegments.where((s) => s.isNotEmpty).lastOrNull ?? 'Imported Product',
            'price': _minPriceCtrl.text.isNotEmpty ? _minPriceCtrl.text : '100',
            'category': _category,
            'condition': _condition,
            'tags': '',
            'description': _descCtrl.text,
            'locations': _locationsCtrl.text,
            'images': imgFiles,
            'options': Map<String, bool>.from(_standardOptions),
          });
          _selectedProductIndex = _products.length - 1;
          _syncSelectedProductToFields();
        });
      }
      return;
    }

    _refreshUi(() {
      if (_products.length == 1 && (_products[0]['images'] as List).isEmpty) {
        _products.clear();
      }
      for (final sub in subDirs) {
        final folderName = sub.uri.pathSegments.where((s) => s.isNotEmpty).lastOrNull ?? 'Product';
        final imgFiles = sub.listSync().whereType<File>().where((f) {
          final ext = f.path.toLowerCase();
          return ext.endsWith('.jpg') || ext.endsWith('.png') || ext.endsWith('.jpeg') || ext.endsWith('.webp') || ext.endsWith('.bmp');
        }).map((f) => f.path).toList();
        imgFiles.sort(naturalCompare);

        _products.add({
          'title': folderName,
          'price': _minPriceCtrl.text.isNotEmpty ? _minPriceCtrl.text : '100',
          'category': _category,
          'condition': _condition,
          'tags': '',
          'description': _descCtrl.text,
          'locations': _locationsCtrl.text,
          'images': imgFiles,
          'options': Map<String, bool>.from(_standardOptions),
        });
      }
      _selectedProductIndex = 0;
      _syncSelectedProductToFields();
    });
  }

  Future<void> _importCsvCatalog() async {
    final result = await CsvImportDialog.show(context);
    if (result == null || result.importedTitles.isEmpty) return;

    _saveCurrentProductFields();
    _refreshUi(() {
      if (_products.length == 1 && (_products[0]['images'] as List).isEmpty && _products[0]['title'].toString().startsWith('Product #')) {
        _products.clear();
      }

      for (int i = 0; i < result.importedTitles.length; i++) {
        final title = result.importedTitles[i];
        final loc = (i < result.locations.length) ? result.locations[i] : (result.locations.isNotEmpty ? result.locations.first : '');
        final img = (i < result.images.length) ? [result.images[i]] : (result.images.isNotEmpty ? [result.images.first] : <String>[]);

        _products.add({
          'title': title,
          'price': result.price != null && result.price!.isNotEmpty ? result.price! : (_minPriceCtrl.text.isNotEmpty ? _minPriceCtrl.text : '100'),
          'category': result.category ?? _category,
          'condition': result.condition ?? _condition,
          'tags': '',
          'description': result.description ?? _descCtrl.text,
          'locations': loc,
          'location': loc,
          'images': img,
          'options': Map<String, bool>.from(_standardOptions),
        });
      }

      _selectedProductIndex = _products.length - 1;
      _syncSelectedProductToFields();
    });

    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Successfully imported ${result.importedTitles.length} products from catalog spreadsheet!'),
        backgroundColor: AppColors.success,
      ),
    );
  }

  void _showCsvTemplateDialog() {
    showDialog(
      context: context,
      builder: (ctx) {
        final isLight = Theme.of(ctx).brightness == Brightness.light;
        return AlertDialog(
        title: const Row(
          children: [
            Icon(Icons.table_chart_rounded, color: AppColors.cyan, size: 20),
            SizedBox(width: 10),
            Text('Bulk Catalog CSV Format', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
          ],
        ),
        content: SizedBox(
          width: 520,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'OmniSeller automatically auto-detects column headers regardless of exact naming (aliases supported):',
                style: TextStyle(fontSize: 12, color: AppColors.textMuted),
              ),
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: isLight
                      ? Colors.black.withValues(alpha: 0.03)
                      : Colors.white.withValues(alpha: 0.04),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
                ),
                child: const Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Title, Price, Category, Condition, Description, Location, Images, Tags',
                      style: TextStyle(fontWeight: FontWeight.w800, fontSize: 11, color: AppColors.cyan, fontFamily: 'monospace'),
                    ),
                    SizedBox(height: 6),
                    Text(
                      '• Supports CSV, TSV, and TXT files.\n• Multiple locations/tags separated by semicolons (;).\n• Image column accepts local image paths or folders.',
                      style: TextStyle(fontSize: 11, height: 1.4),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Close'),
          ),
        ],
      );
      },
    );
  }

  void _duplicateProduct(int index) {
    if (_products.isEmpty) return;
    final validIndex = (index >= 0 && index < _products.length) ? index : _selectedProductIndex;
    if (validIndex < 0 || validIndex >= _products.length) return;

    _saveCurrentProductFields();
    _refreshUi(() {
      final original = _products[validIndex];
      final duplicate = Map<String, dynamic>.from(original);
      if (original['images'] is List) {
        duplicate['images'] = List<String>.from(original['images'] as List);
      }
      if (original['options'] is Map) {
        duplicate['options'] = Map<String, bool>.from(original['options'] as Map);
      }
      final origTitle = (original['title'] ?? '').toString().trim();
      final cleanTitle = origTitle.replaceAll(RegExp(r'\s*\(Copy\)', caseSensitive: false), '').trim();
      duplicate['title'] = cleanTitle.isNotEmpty ? cleanTitle : (origTitle.isNotEmpty ? origTitle : 'Product #${_products.length + 1}');

      final insertIndex = validIndex + 1;
      _products.insert(insertIndex, duplicate);
      _selectedProductIndex = insertIndex;
      _syncSelectedProductToFields();
    });
  }

  void _copyToClipboard(String text, String label) {
    final clean = text.trim();
    if (clean.isEmpty) return;
    try {
      Clipboard.setData(ClipboardData(text: clean));
    } catch (_) {}
    if (!mounted) return;
    ScaffoldMessenger.of(context).clearSnackBars();
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.check_circle_rounded, color: AppColors.success, size: 16),
            const SizedBox(width: 8),
            Text('$label copied to clipboard!'),
          ],
        ),
        duration: const Duration(seconds: 2),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
      ),
    );
  }

  void _duplicateSelectedProducts() {
    if (_selectedProductIndices.isEmpty) return;
    _saveCurrentProductFields();
    final sorted = _selectedProductIndices.toList()..sort();
    final newItems = <Map<String, dynamic>>[];
    for (final idx in sorted) {
      if (idx < 0 || idx >= _products.length) continue;
      final original = _products[idx];
      final copy = Map<String, dynamic>.from(original);
      if (original['images'] is List) {
        copy['images'] = List<String>.from(original['images'] as List);
      }
      if (original['options'] is Map) {
        copy['options'] = Map<String, bool>.from(original['options'] as Map);
      }
      final origTitle = (original['title'] ?? '').toString().trim();
      final clean = origTitle.replaceAll(RegExp(r'\s*\(Copy\)', caseSensitive: false), '').trim();
      copy['title'] = clean.isNotEmpty ? '$clean (Copy)' : 'Product #${_products.length + newItems.length + 1}';
      newItems.add(copy);
    }
    _refreshUi(() {
      _products.addAll(newItems);
      _selectedProductIndices.clear();
      _syncSelectedProductToFields();
    });
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Duplicated ${newItems.length} products successfully!'),
          backgroundColor: AppColors.success,
        ),
      );
    }
  }

  Future<void> _deleteSelectedProducts() async {
    if (_selectedProductIndices.isEmpty) return;
    final count = _selectedProductIndices.length;
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Row(
          children: [
            const Icon(Icons.delete_sweep_rounded, color: AppColors.danger),
            const SizedBox(width: 8),
            Text('Delete $count Selected Products?'),
          ],
        ),
        content: Text('Are you sure you want to remove $count products from this group? This action cannot be undone.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppColors.danger),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Delete All Selected'),
          ),
        ],
      ),
    );
    if (confirm != true || !mounted) return;

    _refreshUi(() {
      final sorted = _selectedProductIndices.toList()..sort((a, b) => b.compareTo(a));
      for (final idx in sorted) {
        if (idx >= 0 && idx < _products.length) {
          _products.removeAt(idx);
        }
      }
      _selectedProductIndices.clear();
      if (_products.isEmpty) {
        _products.add({
          'title': 'Product #1',
          'price': '100',
          'category': _category,
          'condition': _condition,
          'tags': '',
          'description': '',
          'locations': '',
          'images': <String>[],
          'options': Map<String, bool>.from(_standardOptions),
        });
      }
      if (_selectedProductIndex >= _products.length) {
        _selectedProductIndex = _products.length - 1;
      }
      _syncSelectedProductToFields();
    });
  }

  Future<void> _bulkEditSelectedPrices() async {
    if (_selectedProductIndices.isEmpty) return;
    String priceMode = 'set';
    String rawPriceText = '';

    final applied = await showDialog<bool>(
      context: context,
      builder: (ctx) => OwnedTextControllerDialog(
        builder: (priceCtrl) => StatefulBuilder(
          builder: (ctx, setDlgState) => AlertDialog(
            title: const Row(
              children: [
                Icon(Icons.attach_money_rounded, color: AppColors.cyan),
                SizedBox(width: 8),
                Text('Bulk Edit Price'),
              ],
            ),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Apply new price to ${_selectedProductIndices.length} selected products:'),
                const SizedBox(height: 12),
                Row(
                  children: [
                    ChoiceChip(
                      label: const Text('Set Exact Price'),
                      selected: priceMode == 'set',
                      onSelected: (v) => setDlgState(() => priceMode = 'set'),
                    ),
                    const SizedBox(width: 8),
                    ChoiceChip(
                      label: const Text('Adjust (+/-)'),
                      selected: priceMode == 'adjust',
                      onSelected: (v) => setDlgState(() => priceMode = 'adjust'),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: priceCtrl,
                  keyboardType: TextInputType.number,
                  autofocus: true,
                  decoration: InputDecoration(
                    labelText: priceMode == 'set' ? 'New Price (\$) e.g. 150' : 'Adjustment amount e.g. 10 or -15',
                    hintText: priceMode == 'set' ? '150' : '10',
                  ),
                ),
              ],
            ),
            actions: [
              TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
              FilledButton(
                onPressed: () {
                  rawPriceText = priceCtrl.text.trim();
                  Navigator.pop(ctx, true);
                },
                child: const Text('Apply Price'),
              ),
            ],
          ),
        ),
      ),
    );

    if (applied == true && rawPriceText.isNotEmpty && mounted) {
      final inputVal = double.tryParse(rawPriceText);
      if (inputVal != null) {
        _saveCurrentProductFields();
        _refreshUi(() {
          for (final idx in _selectedProductIndices) {
            if (idx >= 0 && idx < _products.length) {
              if (priceMode == 'set') {
                _products[idx]['price'] = inputVal.toInt().toString();
              } else {
                final current = double.tryParse(_products[idx]['price']?.toString() ?? '0') ?? 0;
                final adjusted = (current + inputVal).clamp(0, 9999999);
                _products[idx]['price'] = adjusted.toInt().toString();
              }
            }
          }
          _syncSelectedProductToFields();
        });
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Updated price for ${_selectedProductIndices.length} products.'),
              backgroundColor: AppColors.success,
            ),
          );
        }
      }
    }
  }

  Future<void> _bulkAiOptimizeSelected() async {
    if (_selectedProductIndices.isEmpty) return;
    if (widget.onBulkImproveAi == null && widget.onImproveWithAi == null) return;

    _saveCurrentProductFields();
    _refreshUi(() => _aiBusy = true);

    try {
      final selectedItems = <Map<String, dynamic>>[];
      final indexList = _selectedProductIndices.toList();
      for (final idx in indexList) {
        if (idx >= 0 && idx < _products.length) {
          selectedItems.add(_products[idx]);
        }
      }

      if (widget.onBulkImproveAi != null) {
        final improved = await widget.onBulkImproveAi!(selectedItems);
        if (improved != null && improved.length == indexList.length && mounted) {
          _refreshUi(() {
            for (var i = 0; i < indexList.length; i++) {
              final targetIdx = indexList[i];
              _products[targetIdx] = Map<String, dynamic>.from(improved[i]);
            }
            _syncSelectedProductToFields();
          });
          if (mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text('AI Optimized ${improved.length} selected products!'),
                backgroundColor: AppColors.success,
              ),
            );
          }
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Bulk AI optimization error: $e'),
            backgroundColor: AppColors.danger,
          ),
        );
      }
    } finally {
      if (mounted) _refreshUi(() => _aiBusy = false);
    }
  }


  Future<void> _openUltraAiStudio({
    AiListingPreviewMode mode = AiListingPreviewMode.full,
    bool forStandard = true,
  }) async {
    final existingTitle = forStandard
        ? (_titlesCtrl.text.trim().isNotEmpty ? _titlesCtrl.text.trim().split('\n').first : '')
        : (_pTitleCtrl.text.trim().isNotEmpty ? _pTitleCtrl.text.trim() : '');
    final cat = forStandard ? _category : _pCategory;
    final cond = forStandard ? _condition : _pCondition;
    final desc = forStandard ? _descCtrl.text.trim() : _pDescCtrl.text.trim();
    final tags = forStandard ? _tagsCtrl.text.trim() : _pTagsCtrl.text.trim();
    final locs = forStandard ? _locationsCtrl.text.trim() : _productLocationsCtrl.text.trim();
    final price = forStandard ? _minPriceCtrl.text.trim() : _pPriceCtrl.text.trim();
    final targetCity = locs.isNotEmpty ? locs.split('\n').first.trim() : 'Dallas, TX';

    // For single-attribute generation (e.g. titles only), fallback to cat if empty.
    // For full studio, if title is empty, keep it empty to prompt user in the setup view.
    final seed = existingTitle.isNotEmpty
        ? existingTitle
        : (mode == AiListingPreviewMode.full ? '' : cat);

    final result = await showDialog<AiListingPreviewResult>(
      context: context,
      builder: (ctx) => AiListingPreviewDialog(
        mode: mode,
        seedTitle: seed,
        category: cat,
        condition: cond,
        existingDesc: desc,
        existingTags: tags,
        existingLocations: locs,
        targetCity: targetCity,
        initialPrice: price,
        onGenerateFullPreview: widget.onGenerateFullPreview,
        onGenerateTitles: widget.onGenerateTitles,
        onGenerateLocations: widget.onGenerateLocations,
        onGenerateDescription: widget.onGenerateDescription,
        onGenerateTags: widget.onGenerateTags,
      ),
    );

    if (result != null && mounted) {
      _refreshUi(() {
        if (mode == AiListingPreviewMode.full) {
          if (forStandard) {
            if (result.selectedTitles.isNotEmpty) {
              _titlesCtrl.text = result.selectedTitles.join('\n');
            } else if (result.primaryTitle.isNotEmpty) {
              _titlesCtrl.text = result.primaryTitle;
            }
            if (result.description.isNotEmpty) {
              _descCtrl.text = result.description;
            }
            if (result.tagsString.isNotEmpty) {
              _tagsCtrl.text = result.tagsString;
            }
            if (result.locationsString.isNotEmpty) {
              _locationsCtrl.text = result.locationsString;
            }
            if (result.price.isNotEmpty) {
              _minPriceCtrl.text = result.price;
              _maxPriceCtrl.text = result.price;
            }
          } else {
            if (result.primaryTitle.isNotEmpty) {
              _pTitleCtrl.text = result.primaryTitle;
            }
            if (result.description.isNotEmpty) {
              _pDescCtrl.text = result.description;
            }
            if (result.tagsString.isNotEmpty) {
              _pTagsCtrl.text = result.tagsString;
            }
            if (result.locations.isNotEmpty) {
              _productLocationsCtrl.text = result.locations.first;
            }
            if (result.price.isNotEmpty) {
              _pPriceCtrl.text = result.price;
            }
            _saveCurrentProductFields();
          }
        } else if (mode == AiListingPreviewMode.titles) {
          if (forStandard) {
            _titlesCtrl.text = result.selectedTitles.isNotEmpty
                ? result.selectedTitles.join('\n')
                : result.primaryTitle;
          } else {
            _pTitleCtrl.text = result.primaryTitle;
            _saveCurrentProductFields();
          }
        } else if (mode == AiListingPreviewMode.description) {
          if (forStandard) {
            _descCtrl.text = result.description;
          } else {
            _pDescCtrl.text = result.description;
            _saveCurrentProductFields();
          }
        } else if (mode == AiListingPreviewMode.tags) {
          if (forStandard) {
            _tagsCtrl.text = result.tagsString;
          } else {
            _pTagsCtrl.text = result.tagsString;
            _saveCurrentProductFields();
          }
        } else if (mode == AiListingPreviewMode.locations) {
          if (forStandard) {
            _locationsCtrl.text = result.locationsString;
          } else {
            if (result.locations.isNotEmpty) {
              _productLocationsCtrl.text = result.locations.first;
            }
            _saveCurrentProductFields();
          }
        }
      });

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Real Gemini AI listing applied (${result.model} • ${result.latencyMs}ms)'),
          backgroundColor: AppColors.success,
        ),
      );
    }
  }

  Future<void> _handleGenerateAiTitle({required bool forStandard}) async {
    await _openUltraAiStudio(mode: AiListingPreviewMode.titles, forStandard: forStandard);
  }

  Future<void> _handleGenerateAiLocation({required bool forStandard}) async {
    await _openUltraAiStudio(mode: AiListingPreviewMode.locations, forStandard: forStandard);
  }

  Future<void> _handleGenerateAiTagsCustom({required bool forStandard}) async {
    await _openUltraAiStudio(mode: AiListingPreviewMode.tags, forStandard: forStandard);
  }

  Future<void> _handleAiImproveDescCustom({required bool forStandard}) async {
    await _openUltraAiStudio(mode: AiListingPreviewMode.description, forStandard: forStandard);
  }

  Future<void> _handleAiImproveStandard() async {
    await _openUltraAiStudio(mode: AiListingPreviewMode.description, forStandard: true);
  }

  Future<void> _handleShuffleImages({required bool forStandard}) async {
    if (widget.onShuffleImages == null) return;
    if (forStandard) {
      if (_standardImages.isEmpty) return;
      final shuffled = await widget.onShuffleImages!(_standardImages);
      if (shuffled != null) {
        _refreshUi(() => _standardImages = shuffled);
      }
    } else {
      if (_pImages.isEmpty) return;
      final shuffled = await widget.onShuffleImages!(_pImages);
      if (shuffled != null) {
        _refreshUi(() {
          _pImages = shuffled;
          _saveCurrentProductFields();
        });
      }
    }
  }

  
  Future<void> _openAiScratchGenerator({bool forStandard = true}) async {
    if (widget.onGenerateScratch == null) return;
    final initialCat = forStandard ? _category : _pCategory;
    final initialCond = forStandard ? _condition : _pCondition;
    final res = await showDialog<Map<String, dynamic>>(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => _AiScratchGeneratorDialog(
        initialCategory: initialCat,
        initialCondition: initialCond,
        onGenerate: widget.onGenerateScratch!,
        onGenerateTitle: widget.onGenerateTitle,
        onGenerateDescription: widget.onGenerateDescription,
        onGenerateTags: widget.onGenerateTags,
        onGenerateLocations: widget.onGenerateLocations,
      ),
    );

    if (res != null && mounted) {
      _refreshUi(() {
        if (forStandard) {
          if (res['category'] != null) _category = res['category'].toString();
          if (res['condition'] != null) _condition = res['condition'].toString();
          if (res['price'] != null && res['price'].toString().isNotEmpty) {
            _minPriceCtrl.text = res['price'].toString();
            _maxPriceCtrl.text = res['price'].toString();
          }
          final titles = res['titles'];
          if (titles is List && titles.isNotEmpty) {
            _titlesCtrl.text = titles.map((t) => t.toString().trim()).join('\n');
          } else if (res['title'] != null) {
            _titlesCtrl.text = res['title'].toString().trim();
          }
          if (res['description'] != null) {
            _descCtrl.text = res['description'].toString().trim();
          }
          if (res['tags'] != null) {
            _tagsCtrl.text = res['tags'].toString().trim();
          }
          if (res['locations'] != null) {
            _locationsCtrl.text = res['locations'].toString().trim();
          }
        } else {
          if (res['category'] != null) _pCategory = res['category'].toString();
          if (res['condition'] != null) _pCondition = res['condition'].toString();
          if (res['price'] != null && res['price'].toString().isNotEmpty) {
            _pPriceCtrl.text = res['price'].toString();
          }
          final titles = res['titles'];
          if (titles is List && titles.isNotEmpty) {
            _pTitleCtrl.text = titles.first.toString().trim();
          } else if (res['title'] != null) {
            _pTitleCtrl.text = res['title'].toString().trim();
          }
          if (res['description'] != null) {
            _pDescCtrl.text = res['description'].toString().trim();
          }
          if (res['tags'] != null) {
            _pTagsCtrl.text = res['tags'].toString().trim();
          }
          final locs = res['locations'];
          if (locs != null && locs.toString().isNotEmpty) {
            _productLocationsCtrl.text = locs.toString().split('\n').first.trim();
          }
          _saveCurrentProductFields();
        }
      });
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('AI listing package applied! Titles, clean description, 20 tags & locations loaded.'),
          backgroundColor: AppColors.success,
        ),
      );
    }
  }

  Future<void> _handleSave() async {
    _saveCurrentProductFields();
    _refreshUi(() => _saving = true);

    // Instant non-blocking tag completion if left empty
    if (_tagsCtrl.text.trim().isEmpty) {
      final title = _titlesCtrl.text.split('\n').where((s) => s.trim().isNotEmpty).firstOrNull ?? _category;
      final words = title.toLowerCase().replaceAll(RegExp(r'[^a-z0-9 ]'), '').split(' ');
      final base = ['marketplace', 'deal', 'clean', 'authentic', 'for sale'];
      _tagsCtrl.text = (<String>{...words, ...base}).where((w) => w.length > 2).take(15).join(', ');
    }

    for (final prod in _products) {
      final curTags = (prod['tags'] ?? '').toString().trim();
      if (curTags.isEmpty) {
        final pTitle = (prod['title'] ?? _category).toString().trim();
        final words = pTitle.toLowerCase().replaceAll(RegExp(r'[^a-z0-9 ]'), '').split(' ');
        final base = ['marketplace', 'deal', 'clean', 'authentic', 'for sale'];
        prod['tags'] = (<String>{...words, ...base}).where((w) => w.length > 2).take(15).join(', ');
      }
    }

    final payload = <String, dynamic>{
      'mode': _mode,
      'standard': {
        'tabs_to_open': int.tryParse(_tabsCtrl.text) ?? 1,
        'quantity': int.tryParse(_tabsCtrl.text) ?? 1,
        'min_price': _minPriceCtrl.text.trim(),
        'max_price': _maxPriceCtrl.text.trim(),
        'price': _minPriceCtrl.text.trim(),
        'category': _category,
        'condition': _condition,
        'availability': _availability,
        'title_mode': _titleMode,
        'tracking': _tracking == 'Enabled',
        'titles': _titlesCtrl.text.split('\n').map((s) => s.trim()).where((s) => s.isNotEmpty).toList(),
        'description': _descCtrl.text.trim(),
        'locations': _locationsCtrl.text.split('\n').map((s) => s.trim()).where((s) => s.isNotEmpty).toList(),
        'tags': _tagsCtrl.text.split(',').map((s) => s.trim()).where((s) => s.isNotEmpty).toList(),
        'images': _standardImages,
        'image_mode': _imageMode,
        'image_strategy': _imageMode == 'All in Each' ? 'all_in_each' : 'unique_first',
        'image_allocation_strategy': _imageMode == 'All in Each' ? 'all_in_each' : 'unique_first',
        'hide_from_friends': _standardOptions['hide_from_friends'] ?? false,
        'door_dropoff': _standardOptions['door_dropoff'] ?? false,
        'door_pickup': _standardOptions['door_pickup'] ?? false,
        'public_meetup': _standardOptions['public_meetup'] ?? true,
        'change_browsing_location': _standardOptions['change_browsing_location'] ?? true,
        'options': Map<String, bool>.from(_standardOptions),
      },
      'products': _products,
      'locations': parseLocationList(_productLocationsCtrl.text),
      'product_locations': parseLocationList(_productLocationsCtrl.text),
    };

    final ok = await widget.onSave(payload);
    if (mounted) {
      _refreshUi(() => _saving = false);
      if (ok) Navigator.of(context).pop(true);
    }
  }

}
