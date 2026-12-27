import 'dart:io';
import 'dart:ui';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../constants/creative_styles.dart';
import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import 'ai_listing_preview_dialog.dart';
import 'app_dropdown.dart';
import 'csv_import_dialog.dart';
import 'glass_card.dart';
import 'location_selector_widget.dart';



part 'item_data_locations.dart';
part 'item_data_actions.dart';
part 'item_data_standard_tab.dart';
part 'item_data_products_tab.dart';
part 'item_data_ai_dialogs.dart';

typedef FulfillAllFromFirstCallback = Future<List<Map<String, dynamic>>?> Function({
  required List<Map<String, dynamic>> products,
  String targetCity,
});

typedef Generate20VariationsCallback = Future<Map<String, dynamic>?> Function({
  required Map<String, dynamic> baseItem,
  int count,
  String targetCity,
});

typedef GenerateFromScratchCallback = Future<Map<String, dynamic>?> Function({
  required String category,
  String keyword,
  String seedTitle,
  String seedDescription,
  String condition,
  String price,
  int titleCount,
  int locationCount,
  int count,
  String imageFolder,
  String targetCity,
});

typedef GenerateImagesCallback = Future<List<String>?> Function({
  required String title,
  required String category,
  String description,
  String location,
  String customPrompt,
  int count,
  String model,
  String condition,
  String availability,
  String price,
  String visualStyle,
});

class ItemDataDialog extends StatefulWidget {
  const ItemDataDialog({
    super.key,
    required this.groupData,
    required this.onSave,
    this.onImproveWithAi,
    this.onBulkImproveAi,
    this.onShuffleImages,
    this.onGenerateTitle,
    this.onGenerateDescription,
    this.onGenerateTags,
    this.onGenerateImages,
    this.onGenerateScratch,
    this.onGenerate20Variations,
    this.onFulfillAllFromFirst,
    this.onGenerateTitles,
    this.onGenerateLocations,
    this.onGenerateFullPreview,
    this.backend,
  });

  final Map<String, dynamic> groupData;
  final Future<bool> Function(Map<String, dynamic> data) onSave;
  final Future<String?> Function(String title, String description)? onImproveWithAi;
  final Future<List<Map<String, dynamic>>?> Function(List<Map<String, dynamic>> items)? onBulkImproveAi;
  final Future<List<String>?> Function(List<String> images)? onShuffleImages;
  final Future<String?> Function(String seedTitle, String category)? onGenerateTitle;
  final Future<String?> Function(String seedTitle, String category, String condition, [String existingDesc])? onGenerateDescription;
  final Future<String?> Function(String title, String category)? onGenerateTags;
  final GenerateImagesCallback? onGenerateImages;
  final GenerateFromScratchCallback? onGenerateScratch;
  final Generate20VariationsCallback? onGenerate20Variations;
  final FulfillAllFromFirstCallback? onFulfillAllFromFirst;
  final Future<Map<String, dynamic>?> Function(String seedTitle, String category, [int count, String targetCity])? onGenerateTitles;
  final Future<Map<String, dynamic>?> Function(String seedTitle, String category, [int count, String targetCity])? onGenerateLocations;
  final Future<Map<String, dynamic>?> Function({
    required String subject,
    String category,
    String condition,
    String existingDesc,
    int count,
    String targetCity,
    String price,
  })? onGenerateFullPreview;
  final BackendClient? backend;

  static const categories = [
    'Tools',
    'Furniture',
    'Household',
    'Garden',
    'Appliances',
    'Video Games',
    'Books, Movies & Music',
    'Bags & Luggage',
    "Women's clothing & shoes",
    "Men's clothing & shoes",
    'Jewelry & Accessories',
    'Health & beauty',
    'Pet Supplies',
    'Baby & kids',
    'Toys & Games',
    'Electronics & computers',
    'Mobile phones',
    'Bicycles',
    'Arts & Crafts',
    'Sports & Outdoors',
    'Auto parts',
    'Musical Instruments',
    'Antiques & Collectibles',
    'Garage Sale',
    'Miscellaneous',
  ];

  static const conditions = [
    'New',
    'Used - Like New',
    'Used - Good',
    'Used - Fair',
  ];

  static const availabilities = [
    'List as Single Item',
    'List as In Stock',
  ];

  @override
  State<ItemDataDialog> createState() => _ItemDataDialogState();
}

class _ItemDataDialogState extends State<ItemDataDialog> {
  String _mode = 'standard'; // 'standard' or 'products'
  bool _saving = false;
  bool _aiBusy = false;

  // Standard Mode Controllers
  final _tabsCtrl = TextEditingController(text: '1');
  final _minPriceCtrl = TextEditingController();
  final _maxPriceCtrl = TextEditingController();
  final _titlesCtrl = TextEditingController();
  final _descCtrl = TextEditingController();
  final _locationsCtrl = TextEditingController();
  final _tagsCtrl = TextEditingController();
  String _category = 'Miscellaneous';
  String _condition = 'New';
  String _availability = 'List as Single Item';
  String _titleMode = 'Sequential';
  String _tracking = 'Disabled';
  final _standardOptions = <String, bool>{
    'hide_from_friends': false,
    'door_dropoff': false,
    'door_pickup': false,
    'public_meetup': true,
    'change_browsing_location': true,
  };
  List<String> _standardImages = [];
  String _imageMode = 'One by One'; // 'One by One' or 'All in Each'

  // Product Folders Mode
  final List<Map<String, dynamic>> _products = [];
  int _selectedProductIndex = 0;
  final Set<int> _selectedProductIndices = {};

  // Selected product controllers
  final _pTitleCtrl = TextEditingController();
  final _pPriceCtrl = TextEditingController();
  final _pDescCtrl = TextEditingController();
  final _productLocationsCtrl = TextEditingController();
  final _currentProductLocationCtrl = TextEditingController();
  final _pTagsCtrl = TextEditingController();
  String _pCategory = 'Miscellaneous';
  String _pCondition = 'New';
  String _pAvailability = 'List as Single Item';
  final _pOptions = <String, bool>{
    'hide_from_friends': false,
    'door_dropoff': false,
    'door_pickup': false,
    'public_meetup': true,
    'change_browsing_location': true,
  };
  List<String> _pImages = [];

  @override
  void initState() {
    super.initState();
    _loadFromGroupData(widget.groupData);
  }

  void _loadFromGroupData(Map<String, dynamic> data) {
    _mode = data['mode'] == 'products' ? 'products' : 'standard';

    // Standard
    final std = data['standard'] is Map ? Map<String, dynamic>.from(data['standard'] as Map) : <String, dynamic>{};
    _tabsCtrl.text = '${std['tabs_to_open'] ?? std['quantity'] ?? 1}';
    _minPriceCtrl.text = '${std['min_price'] ?? std['price'] ?? ''}';
    _maxPriceCtrl.text = '${std['max_price'] ?? std['price'] ?? ''}';
    _category = ItemDataDialog.categories.contains(std['category']) ? std['category'] : 'Miscellaneous';
    _condition = ItemDataDialog.conditions.contains(std['condition']) ? std['condition'] : 'New';
    _availability = '${std['availability'] ?? 'List as Single Item'}';
    _titleMode = std['title_mode'] == 'Random' ? 'Random' : 'Sequential';
    _tracking = std['tracking'] == true || std['tracking'] == 'Enabled' ? 'Enabled' : 'Disabled';
    _titlesCtrl.text = (std['titles'] is List ? (std['titles'] as List).join('\n') : std['titles'] ?? '').toString();
    _descCtrl.text = (std['description'] ?? '').toString();
    _locationsCtrl.text = (std['locations'] is List ? (std['locations'] as List).join('\n') : std['locations'] ?? '').toString();
    _tagsCtrl.text = (std['tags'] is List ? (std['tags'] as List).join(', ') : std['tags'] ?? '').toString();
    _standardImages = std['images'] is List ? List<String>.from(std['images'] as List) : [];

    final rawStrat = (std['image_strategy'] ?? std['image_mode'] ?? std['image_allocation_strategy'] ?? '').toString();
    if (rawStrat.toLowerCase() == 'all_in_each' || rawStrat.toLowerCase() == 'all in each' || rawStrat.toLowerCase() == 'all') {
      _imageMode = 'All in Each';
    } else {
      _imageMode = 'One by One';
    }

    final stdOpts = std['options'] is Map ? Map<String, dynamic>.from(std['options'] as Map) : {};
    for (final key in _standardOptions.keys) {
      if (stdOpts.containsKey(key)) {
        _standardOptions[key] = stdOpts[key] == true;
      } else if (std.containsKey(key)) {
        _standardOptions[key] = std[key] == true;
      }
    }

    // Products
    _products.clear();
    final rawProds = data['products'] is List ? data['products'] as List : [];
    for (final raw in rawProds) {
      if (raw is Map) {
        _products.add(Map<String, dynamic>.from(raw));
      }
    }

    // Load batch locations
    final rawBatchLocs = data['locations'] ?? data['product_locations'];
    if (rawBatchLocs != null && rawBatchLocs.toString().trim().isNotEmpty) {
      if (rawBatchLocs is List) {
        _productLocationsCtrl.text = rawBatchLocs.map((e) => e.toString().trim()).where((e) => e.isNotEmpty).join('\n');
      } else {
        _productLocationsCtrl.text = rawBatchLocs.toString().trim();
      }
    } else {
      final collected = <String>[];
      for (final p in _products) {
        final loc = (p['location'] ?? (p['locations'] is List && (p['locations'] as List).isNotEmpty ? p['locations'][0] : p['locations'] ?? '')).toString().trim();
        if (loc.isNotEmpty && !collected.contains(loc)) {
          collected.add(loc);
        }
      }
      if (collected.isNotEmpty) {
        _productLocationsCtrl.text = collected.join('\n');
      }
    }

    if (_products.isEmpty) {
      _products.add({
        'title': 'Product #1',
        'price': '100',
        'category': 'Miscellaneous',
        'condition': 'New',
        'tags': '',
        'description': '',
        'location': '',
        'locations': <String>[],
        'images': <String>[],
        'options': Map<String, bool>.from(_standardOptions),
      });
    }
    _selectedProductIndex = 0;
    _syncSelectedProductToFields();
  }

  void _syncSelectedProductToFields() {
    if (_products.isEmpty || _selectedProductIndex >= _products.length) return;
    final p = _products[_selectedProductIndex];
    _pTitleCtrl.text = (p['title'] ?? '').toString();
    _pPriceCtrl.text = (p['price'] ?? '').toString();
    _pCategory = ItemDataDialog.categories.contains(p['category']) ? p['category'] : 'Miscellaneous';
    _pCondition = ItemDataDialog.conditions.contains(p['condition']) ? p['condition'] : 'New';
    _pAvailability = '${p['availability'] ?? 'List as Single Item'}';
    _pDescCtrl.text = (p['description'] ?? '').toString();
    _pTagsCtrl.text = (p['tags'] is List ? (p['tags'] as List).join(', ') : p['tags'] ?? '').toString();
    _pImages = p['images'] is List ? List<String>.from(p['images'] as List) : [];
    final existingLoc = p['location'] ?? (p['locations'] is List && (p['locations'] as List).isNotEmpty ? p['locations'][0] : p['locations'] ?? '');
    _currentProductLocationCtrl.text = (existingLoc ?? '').toString().trim();

    final pOpts = p['options'] is Map ? Map<String, dynamic>.from(p['options'] as Map) : {};
    for (final key in _pOptions.keys) {
      _pOptions[key] = pOpts.containsKey(key) ? pOpts[key] == true : (p.containsKey(key) ? p[key] == true : (_standardOptions[key] ?? false));
    }
  }

  void _saveCurrentProductFields() {
    if (_products.isEmpty || _selectedProductIndex >= _products.length) return;
    final locStr = _currentProductLocationCtrl.text.trim().isNotEmpty
        ? _currentProductLocationCtrl.text.trim()
        : ((_products[_selectedProductIndex]['location'] ?? (_products[_selectedProductIndex]['locations'] is List && (_products[_selectedProductIndex]['locations'] as List).isNotEmpty ? _products[_selectedProductIndex]['locations'][0] : '')) ?? '').toString().trim();
    _products[_selectedProductIndex] = {
      'title': _pTitleCtrl.text.trim(),
      'price': _pPriceCtrl.text.trim(),
      'category': _pCategory,
      'condition': _pCondition,
      'availability': _pAvailability,
      'description': _pDescCtrl.text.trim(),
      'tags': _pTagsCtrl.text.trim(),
      'location': locStr,
      'locations': locStr.isNotEmpty ? [locStr] : <String>[],
      'images': List<String>.from(_pImages),
      'hide_from_friends': _pOptions['hide_from_friends'] ?? false,
      'door_dropoff': _pOptions['door_dropoff'] ?? false,
      'door_pickup': _pOptions['door_pickup'] ?? false,
      'public_meetup': _pOptions['public_meetup'] ?? true,
      'change_browsing_location': _pOptions['change_browsing_location'] ?? true,
      'options': Map<String, bool>.from(_pOptions),
    };
  }


  @override
  void dispose() {
    _tabsCtrl.dispose();
    _minPriceCtrl.dispose();
    _maxPriceCtrl.dispose();
    _titlesCtrl.dispose();
    _descCtrl.dispose();
    _locationsCtrl.dispose();
    _tagsCtrl.dispose();
    _pTitleCtrl.dispose();
    _pPriceCtrl.dispose();
    _pDescCtrl.dispose();
    _productLocationsCtrl.dispose();
    _currentProductLocationCtrl.dispose();
    _pTagsCtrl.dispose();
    super.dispose();
  }


  void _refreshUi([VoidCallback? fn]) {
    if (!mounted) return;
    setState(fn ?? () {});
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Dialog(
      backgroundColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
      child: Container(
        width: 1080,
        height: 720,
        decoration: BoxDecoration(
          color: isLight ? Colors.white : const Color(0xFF131722),
          borderRadius: BorderRadius.circular(24),
          border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
          boxShadow: isLight
              ? const [
                  BoxShadow(color: Color(0x14000000), blurRadius: 40, offset: Offset(0, 16)),
                ]
              : const [
                  BoxShadow(color: Colors.black54, blurRadius: 40, offset: Offset(0, 16)),
                ],
        ),
        child: Column(
          children: [
            _buildHeader(),
            const Divider(color: AppColors.border, height: 1),
            Expanded(
              child: _mode == 'standard' ? _buildStandardModeView() : _buildProductsModeView(),
            ),
            const Divider(color: AppColors.border, height: 1),
            _buildFooter(),
          ],
        ),
      ),
    );
  }

}
