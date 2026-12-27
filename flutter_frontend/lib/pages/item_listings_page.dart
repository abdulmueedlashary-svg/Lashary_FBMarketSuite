import 'package:flutter/foundation.dart' show ValueListenable;
import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/app_dropdown.dart';
import '../widgets/csv_import_dialog.dart';
import '../widgets/dry_run_result_dialog.dart';
import '../widgets/glass_card.dart';
import '../widgets/item_data_dialog.dart';

typedef SaveListingGroup =
    Future<bool> Function(String name, Map<String, dynamic> data);
typedef RunCommand = Future<bool> Function(Map<String, dynamic> command);
typedef AutomationCommand = Future<bool> Function(String action);
typedef ImproveListing =
    Future<String?> Function(String title, String description);
typedef BulkImproveAi =
    Future<List<Map<String, dynamic>>?> Function(List<Map<String, dynamic>> items);
typedef ShuffleImages =
    Future<List<String>?> Function(List<String> images);

class ItemListingsPage extends StatefulWidget {
  const ItemListingsPage({
    super.key,
    required this.workspace,
    required this.accounts,
    required this.automation,
    this.automationListenable,
    required this.system,
    required this.busy,
    required this.commandMessage,
    required this.onSave,
    required this.onStart,
    this.onValidate,
    required this.onCommand,
    required this.onImproveWithAi,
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

  final ListingWorkspace workspace;
  final List<AccountSummary> accounts;
  final AutomationSummary automation;
  final ValueListenable<AutomationSummary>? automationListenable;
  final SystemMetrics system;
  final bool busy;
  final String commandMessage;
  final SaveListingGroup onSave;
  final RunCommand onStart;
  final Future<Map<String, dynamic>?> Function(Map<String, dynamic> command)?
  onValidate;
  final AutomationCommand onCommand;
  final ImproveListing onImproveWithAi;
  final BulkImproveAi? onBulkImproveAi;
  final ShuffleImages? onShuffleImages;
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

  @override
  State<ItemListingsPage> createState() => _ItemListingsPageState();
}

class _ItemListingsPageState extends State<ItemListingsPage> with AutomaticKeepAliveClientMixin {
  @override
  bool get wantKeepAlive => true;

  final titles = TextEditingController();
  final count = TextEditingController(text: '1');
  final price = TextEditingController();
  final description = TextEditingController();
  final locations = TextEditingController();
  final tags = TextEditingController();
  final selectedAccounts = <String>{};
  final images = <String>[];

  String selectedGroup = '';
  String automationKey = 'thunder_fast_listings';
  String executionMode = 'DRAFT_PUBLISH';
  String publishStrategy = 'batch';
  String category = 'Miscellaneous';
  String condition = 'New';
  String availability = 'List as Single Item';
  String descriptionMode = 'Rotate';
  String tagMode = 'Rotate';
  String imageStrategy = 'Unique-First';
  int imagesPerListing = 1;
  Map<String, dynamic> originalGroup = const {};

Future<void> _loadDemoPack() async {
    setState(() {});
    try {
      if (widget.backend != null) {
        final res = await widget.backend!.post('/v1/listing-workspace/load-demo-pack', {});
        if (res['ok'] == true) {
          if (!mounted) return;
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(res['message'] as String? ?? 'Demo 50x Thunder Pack loaded! 10 multi-niche items ready to test.'),
              backgroundColor: AppColors.mint,
            ),
          );
          final gName = res['group_name'] as String? ?? 'Demo 50x Thunder Pack';
          _loadGroup(gName);
          return;
        }
      }
    } catch (e) {
      debugPrint('Error loading demo pack from backend: $e');
    }

    final ok = await widget.onSave('Demo 50x Thunder Pack', {
      'mode': 'products',
      'products': [
        {
          'title': '2022 Honda Civic Touring Edition',
          'price': '21500',
          'category': 'Vehicles',
          'condition': 'Used - Like New',
          'location': 'Dallas, Texas',
          'description': 'Pristine 2022 Honda Civic Touring Edition. Clean Carfax, single owner.',
          'images': <String>[],
          'tags': ['honda', 'civic', 'cars'],
        },
        {
          'title': 'Luxury 2-Bedroom Modern Apartment',
          'price': '1650',
          'category': 'Property Rentals',
          'condition': 'New',
          'location': 'Plano, Texas',
          'description': 'Spacious luxury 2-bed apartment available for immediate move-in.',
          'images': <String>[],
          'tags': ['rent', 'apartment', 'housing'],
        },
      ],
      'standard': {
        'tabs': 10,
        'tabs_to_open': 10,
        'min_price': '1650',
        'max_price': '21500',
        'category': 'Mixed',
        'condition': 'New',
        'titles': ['2022 Honda Civic Touring Edition', 'Luxury 2-Bedroom Modern Apartment'],
        'description': 'Clean condition with verified local availability.',
        'locations': ['Dallas, Texas', 'Plano, Texas'],
        'images': <String>[],
        'title_mode': 'Sequential',
        'hide_from_friends': true,
        'door_pickup': true,
        'public_meetup': true,
      },
    });

    if (ok && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Demo 50x Thunder Pack loaded! Ready for 1-minute publishing test.'),
          backgroundColor: AppColors.mint,
        ),
      );
      _loadGroup('Demo 50x Thunder Pack');
    }
  }

  Future<void> _openItemDataDialog() async {
    final payload = _buildCurrentGroupPayload();
    final result = await showDialog<bool>(
      context: context,
      builder: (ctx) => ItemDataDialog(
        groupData: payload,
        backend: widget.backend,
        onSave: (data) async {
          final ok = await widget.onSave(_effectiveGroup, data);
          if (ok && mounted) {
            setState(() {
              originalGroup = Map<String, dynamic>.from(data);
              final std = data['standard'] is Map ? Map<String, dynamic>.from(data['standard'] as Map) : <String, dynamic>{};
              titles.text = (std['titles'] is List ? (std['titles'] as List).join('\n') : std['titles'] ?? '').toString();
              count.text = '${std['tabs_to_open'] ?? std['tabs'] ?? std['quantity'] ?? 1}';
              price.text = '${std['min_price'] ?? std['price'] ?? ''}';
              description.text = (std['description'] ?? '').toString();
              locations.text = (std['locations'] is List ? (std['locations'] as List).join('\n') : std['locations'] ?? '').toString();
              tags.text = (std['tags'] is List ? (std['tags'] as List).join(', ') : std['tags'] ?? '').toString();
              category = std['category']?.toString() ?? category;
              condition = std['condition']?.toString() ?? condition;
              images
                ..clear()
                ..addAll((std['images'] as List? ?? []).map((e) => '$e'));
            });
          }
          return ok;
        },
        onImproveWithAi: widget.onImproveWithAi,
        onBulkImproveAi: widget.onBulkImproveAi,
        onShuffleImages: widget.onShuffleImages,
        onGenerateTitle: widget.onGenerateTitle,
        onGenerateDescription: widget.onGenerateDescription,
        onGenerateTags: widget.onGenerateTags,
        onGenerateImages: widget.onGenerateImages,
        onGenerateScratch: widget.onGenerateScratch,
        onGenerate20Variations: widget.onGenerate20Variations,
        onFulfillAllFromFirst: widget.onFulfillAllFromFirst,
        onGenerateTitles: widget.onGenerateTitles,
        onGenerateLocations: widget.onGenerateLocations,
        onGenerateFullPreview: widget.onGenerateFullPreview,
      ),
    );
    if (result == true && mounted) {
      setState(() {});
    }
  }

  Map<String, dynamic> _buildCurrentGroupPayload() {
    final merged = Map<String, dynamic>.from(originalGroup);
    final standard = Map<String, dynamic>.from(merged['standard'] as Map? ?? const {});
    final descTrimmed = description.text.trim();
    final descList = (descTrimmed.contains('\n---\n') || descTrimmed.contains('\r\n---\r\n'))
        ? descTrimmed
            .split(RegExp(r'[\r\n]+---[\r\n]+'))
            .map((s) => s.trim())
            .where((s) => s.isNotEmpty)
            .toList(growable: false)
        : (descTrimmed.isNotEmpty ? [descTrimmed] : const <String>[]);
    standard['tabs_to_open'] = int.tryParse(count.text) ?? (standard['tabs_to_open'] ?? 1);
    standard['tabs'] = int.tryParse(count.text) ?? (standard['tabs'] ?? 1);
    standard['price'] = price.text.trim();
    standard['min_price'] = price.text.trim();
    standard['max_price'] = price.text.trim();
    standard['category'] = category;
    standard['condition'] = condition;
    standard['availability'] = availability;
    standard['titles'] = _lines(titles.text);
    standard['description'] = descTrimmed;
    standard['descriptions'] = descList;
    standard['locations'] = _lines(locations.text);
    standard['tags'] = _lines(tags.text);
    standard['images'] = List<String>.from(images);
    merged['standard'] = standard;
    return merged;
  }

  @override
  void initState() {
    super.initState();
    if (widget.workspace.groups.isNotEmpty) {
      _loadGroup(widget.workspace.groups.first.name);
    }
    if (widget.workspace.automations.isNotEmpty) {
      automationKey = widget.workspace.automations.first.key;
    }
    if (selectedAccounts.isEmpty) {
      final ready = widget.accounts.where((a) => a.ready).map((a) => a.id);
      if (ready.isNotEmpty) {
        selectedAccounts.addAll(ready);
      } else if (widget.accounts.isNotEmpty) {
        selectedAccounts.add(widget.accounts.first.id);
      }
    }
  }

  @override
  void didUpdateWidget(covariant ItemListingsPage oldWidget) {
    super.didUpdateWidget(oldWidget);
    final names = widget.workspace.groups.map((group) => group.name).toSet();
    if (names.isNotEmpty && !names.contains(selectedGroup)) {
      _loadGroup(widget.workspace.groups.first.name);
    }
    if (!widget.workspace.automations.any(
          (item) => item.key == automationKey,
        ) &&
        widget.workspace.automations.isNotEmpty) {
      automationKey = widget.workspace.automations.first.key;
    }
    if (selectedAccounts.isEmpty) {
      final ready = widget.accounts.where((a) => a.ready).map((a) => a.id);
      if (ready.isNotEmpty) {
        selectedAccounts.addAll(ready);
      } else if (widget.accounts.isNotEmpty) {
        selectedAccounts.add(widget.accounts.first.id);
      }
    }
  }

  @override
  void dispose() {
    titles.dispose();
    count.dispose();
    price.dispose();
    description.dispose();
    locations.dispose();
    tags.dispose();
    super.dispose();
  }

  void _loadGroup(String name) {
    final group = widget.workspace.groups.firstWhere(
      (item) => item.name == name,
      orElse: () => widget.workspace.groups.first,
    );
    selectedGroup = group.name;
    originalGroup = Map<String, dynamic>.from(group.data);
    final standard = Map<String, dynamic>.from(
      originalGroup['standard'] as Map? ?? const {},
    );
    titles.text = (standard['titles'] as List? ?? const []).join('\n');
    count.text = '${standard['tabs'] ?? standard['tabs_to_open'] ?? 1}';
    price.text = '${standard['min_price'] ?? standard['price'] ?? ''}';
    description.text = '${standard['description'] ?? (standard['descriptions'] as List? ?? const []).join('\n')}';
    locations.text = (standard['locations'] as List? ?? const []).join('\n');
    tags.text = (standard['tags'] as List? ?? const []).join('\n');
    category = '${standard['category'] ?? 'Miscellaneous'}';
    condition = '${standard['condition'] ?? 'New'}';
    availability = '${standard['availability'] ?? 'List as Single Item'}';
    descriptionMode = '${standard['description_mode'] ?? 'Rotate'}';
    tagMode = '${standard['tag_mode'] ?? 'Rotate'}';
    imageStrategy = '${standard['image_strategy'] ?? 'Unique-First'}';
    imagesPerListing = (standard['images_per_listing'] as num? ?? 1).toInt().clamp(1, 10);
    images
      ..clear()
      ..addAll(
        (standard['images'] as List? ?? const []).map((item) => '$item'),
      );
  }

  List<String> _lines(String value) => value
      .split(RegExp(r'[\r\n]+'))
      .map((item) => item.trim())
      .where((item) => item.isNotEmpty)
      .toList(growable: false);

  Map<String, dynamic> _currentData() {
    final group = Map<String, dynamic>.from(originalGroup);
    final standard = Map<String, dynamic>.from(
      group['standard'] as Map? ?? const {},
    );
    standard.addAll({
      'tabs': (int.tryParse(count.text) ?? 1).clamp(1, 200),
      'tabs_to_open': (int.tryParse(count.text) ?? 1).clamp(1, 200),
      'min_price': price.text.trim(),
      'max_price': price.text.trim(),
      'price': price.text.trim(),
      'category': category,
      'condition': condition,
      'availability': availability,
      'titles': _lines(titles.text),
      'description': (description.text.trim()),
      'descriptions': (description.text.trim().contains('\n---\n') || description.text.trim().contains('\r\n---\r\n'))
          ? description.text.trim()
              .split(RegExp(r'[\r\n]+---[\r\n]+'))
              .map((s) => s.trim())
              .where((s) => s.isNotEmpty)
              .toList(growable: false)
          : (description.text.trim().isNotEmpty ? [description.text.trim()] : const <String>[]),
      'description_mode': descriptionMode,
      'locations': _lines(locations.text),
      'tags': _lines(tags.text),
      'tag_mode': tagMode,
      'image_strategy': imageStrategy,
      'images_per_listing': imagesPerListing,
      'images': List<String>.from(images),
    });
    group['standard'] = standard;
    return group;
  }

  Future<void> _importCsv() async {
    final result = await CsvImportDialog.show(context);
    if (result == null || result.importedTitles.isEmpty) return;

    setState(() {
      titles.text = result.importedTitles.join('\n');
      if (result.description != null && result.description!.isNotEmpty) {
        description.text = result.description!;
      }
      if (result.locations.isNotEmpty) {
        locations.text = result.locations.join('\n');
      }
      if (result.price != null && result.price!.isNotEmpty) {
        price.text = result.price!;
      }
      if (result.category != null && result.category!.isNotEmpty) {
        category = result.category!;
      }
      if (result.condition != null && result.condition!.isNotEmpty) {
        condition = result.condition!;
      }
    });

    await _save();
  }

  String get _effectiveGroup => selectedGroup.trim().isNotEmpty
      ? selectedGroup.trim()
      : (widget.workspace.groups.isNotEmpty
            ? widget.workspace.groups.first.name
            : 'Default');

  Future<void> _save() async {
    final data = _currentData();
    final ok = await widget.onSave(_effectiveGroup, data);
    if (ok && mounted) {
      setState(() {
        originalGroup = Map<String, dynamic>.from(data);
      });
    }
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(ok ? 'Listing data saved.' : widget.commandMessage),
        backgroundColor: ok ? AppColors.success : AppColors.danger,
      ),
    );
  }

  Widget _missingItemTile(IconData icon, String title, String subtitle, {bool isLight = false}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(6),
            decoration: BoxDecoration(
              color: AppColors.danger.withValues(alpha: 0.12),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(icon, size: 16, color: AppColors.danger),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 13,
                    color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  subtitle,
                  style: TextStyle(
                    fontSize: 11,
                    color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _start() async {
    if (selectedAccounts.isEmpty) {
      final readyAccs = widget.accounts.where((a) => a.ready).toList();
      if (readyAccs.isNotEmpty) {
        setState(() {
          selectedAccounts.addAll(readyAccs.map((a) => a.id));
        });
      } else if (widget.accounts.isNotEmpty) {
        setState(() {
          selectedAccounts.add(widget.accounts.first.id);
        });
      } else {
        showDialog(
          context: context,
          builder: (ctx) => AlertDialog(
            title: const Text('No Accounts Available'),
            content: const Text('Please add at least one Facebook account in the Accounts manager before starting automation.'),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('OK'),
              ),
            ],
          ),
        );
        return;
      }
    }

    if (executionMode == 'DRY_RUN') {
      await _dryRun();
      return;
    }

    final needsData = const {
      'thunder_fast_listings',
      'turbo_parallel_multitab',
      'smart_draft_publisher',
      'old_listings',
      'new_id_slow_listings',
      'super_slow_stealth',
      'ai_fast_listings',
      'create_drafts',
      'multi_city_multiplier',
      'delete_and_relist',
    }.contains(automationKey);

    if (needsData) {
      final currentTitles = _lines(titles.text);
      final hasProducts = (originalGroup['products'] is List && (originalGroup['products'] as List).isNotEmpty);
      final missingTitles = currentTitles.isEmpty && !hasProducts;
      final missingImages = images.isEmpty && !hasProducts;
      final missingPrice = price.text.trim().isEmpty && !hasProducts;

      if (missingTitles || missingImages || missingPrice) {
        final isLight = Theme.of(context).brightness == Brightness.light;
        showDialog(
          context: context,
          builder: (ctx) => AlertDialog(
            backgroundColor: isLight ? OmniSellerLightTokens.surface : AppColors.surfaceStrong,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(16),
              side: BorderSide(color: isLight ? OmniSellerLightTokens.border : AppColors.border),
            ),
            title: Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: Colors.amber.withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: const Icon(Icons.warning_amber_rounded, color: Colors.amber, size: 24),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Listing Data Incomplete',
                    style: TextStyle(
                      fontWeight: FontWeight.w900,
                      fontSize: 17,
                      color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                    ),
                  ),
                ),
              ],
            ),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Please provide the following required details before launching automation:',
                  style: TextStyle(
                    fontSize: 13,
                    color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textMuted,
                  ),
                ),
                const SizedBox(height: 14),
                if (missingTitles)
                  _missingItemTile(
                    Icons.title_rounded,
                    'Missing Product Titles',
                    'Enter at least one product title in the Titles field.',
                    isLight: isLight,
                  ),
                if (missingImages)
                  _missingItemTile(
                    Icons.photo_library_rounded,
                    'Missing Product Images',
                    'Attach at least 1 photo using the "+ Add Images" button.',
                    isLight: isLight,
                  ),
                if (missingPrice)
                  _missingItemTile(
                    Icons.attach_money_rounded,
                    'Missing Listing Price',
                    'Enter a price amount in the Price field (e.g. 50).',
                    isLight: isLight,
                  ),
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: OmniSellerBrand.orange.withValues(alpha: isLight ? 0.08 : 0.12),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: 0.25)),
                  ),
                  child: const Row(
                    children: [
                      Icon(Icons.auto_awesome, color: OmniSellerBrand.orange, size: 18),
                      SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'Tip: Click "Open Listing Editor" to configure products, or use AI Auto-Fulfill to generate catalogs in 1 click.',
                          style: TextStyle(fontSize: 11, color: OmniSellerBrand.orange, fontWeight: FontWeight.w700),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('Cancel', style: TextStyle(color: AppColors.textMuted)),
              ),
              FilledButton.icon(
                onPressed: () {
                  Navigator.pop(ctx);
                  _openItemDataDialog();
                },
                icon: const Icon(Icons.edit_note_rounded, size: 16),
                label: const Text('Open Listing Editor'),
              ),
            ],
          ),
        );
        return;
      }
    }

    final saved = await widget.onSave(_effectiveGroup, _currentData());
    if (!saved || !mounted) return;
    final publishing = const {
      'DRAFT_PUBLISH',
      'AUTOMATIC',
    }.contains(executionMode);
    var confirmed = !publishing;
    if (publishing) {
      confirmed =
          await showDialog<bool>(
            context: context,
            builder: (context) => AlertDialog(
              title: const Text('Start Marketplace automation?'),
              content: Text(
                'This will publish the saved listing batch on ${selectedAccounts.length} selected account(s).',
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(context, false),
                  child: const Text('Cancel'),
                ),
                FilledButton(
                  onPressed: () => Navigator.pop(context, true),
                  child: const Text('Start'),
                ),
              ],
            ),
          ) ??
          false;
    }
    if (!confirmed || !mounted) return;
    final ok = await widget.onStart({
      'requestId': DateTime.now().microsecondsSinceEpoch.toString(),
      'accountIds': selectedAccounts.toList(growable: false),
      'listingGroup': _effectiveGroup,
      'automationKey': automationKey,
      'executionMode': executionMode,
      'publishStrategy': publishStrategy,
      'confirmPublish': confirmed,
    });
    if (!mounted) return;
    if (ok) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Row(
            children: [
              const Icon(Icons.rocket_launch_rounded, color: Colors.white, size: 20),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  'Automation started for ${selectedAccounts.length} account(s). Opening browser profile...',
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
              ),
            ],
          ),
          backgroundColor: AppColors.primary,
          behavior: SnackBarBehavior.floating,
        ),
      );
    } else {
      showDialog(
        context: context,
        builder: (ctx) => AlertDialog(
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: const BorderSide(color: AppColors.border),
          ),
          title: Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: AppColors.danger.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: const Icon(Icons.error_outline_rounded, color: AppColors.danger, size: 22),
              ),
              const SizedBox(width: 12),
              const Text('Automation Could Not Start', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 16)),
            ],
          ),
          content: Text(
            widget.commandMessage.isNotEmpty
                ? widget.commandMessage
                : 'Could not launch automation. Please verify your selected accounts, proxies, and listing details.',
            style: const TextStyle(fontSize: 13),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('OK'),
            ),
          ],
        ),
      );
    }
  }

  Future<void> _dryRun() async {
    if (widget.onValidate == null) return;
    final group = _effectiveGroup;
    final saved = await widget.onSave(group, _currentData());
    if (!saved || !mounted) return;

    final report = await widget.onValidate!({
      'accountIds': selectedAccounts.toList(growable: false),
      'listingGroup': group,
      'automationKey': automationKey,
      'executionMode': executionMode == 'DRY_RUN' ? 'DRAFT_PUBLISH' : executionMode,
      'publishStrategy': publishStrategy,
    });

    if (!mounted || report == null) return;
    DryRunResultDialog.show(
      context,
      report: report,
      onStartReal: () {
        if (executionMode == 'DRY_RUN' && mounted) {
          setState(() {
            executionMode = _isCreationEngine(automationKey)
                ? 'DRAFT_PUBLISH'
                : 'AUTOMATIC';
          });
        }
        _start();
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    if (widget.workspace.groups.isEmpty) {
      return const Center(child: Text('No listing-data groups are available.'));
    }
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Item Listing Automation',
            style: Theme.of(context).textTheme.headlineLarge,
          ),
          const SizedBox(height: 7),
          const Text(
            'High-speed, anti-ban Facebook Marketplace multi-listing workflow powered by AI.',
          ),
          const SizedBox(height: 14),
          _ListingSystemStrip(system: widget.system),
          const SizedBox(height: 20),
          LayoutBuilder(
            builder: (context, constraints) {
              final stacked = constraints.maxWidth < 1050;
              final accounts = _accountsCard();
              final workspace = _workspaceCard();
              return stacked
                  ? Column(
                      children: [
                        accounts,
                        const SizedBox(height: 16),
                        workspace,
                      ],
                    )
                  : Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        SizedBox(width: 315, child: accounts),
                        const SizedBox(width: 16),
                        Expanded(child: workspace),
                      ],
                    );
            },
          ),
          const SizedBox(height: 16),
          if (widget.automationListenable != null)
            ValueListenableBuilder<AutomationSummary>(
              valueListenable: widget.automationListenable!,
              builder: (context, liveAuto, _) => _statusCard(liveAuto),
            )
          else
            _statusCard(),
        ],
      ),
    );
  }

  Widget _accountsCard() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;
    final readyAccounts = widget.accounts.where((a) => a.ready).toList();

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 24,
                height: 24,
                decoration: BoxDecoration(
                  color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: const Icon(PhosphorIcons.users, size: 13, color: OmniSellerBrand.orange),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Accounts Selection',
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                  ),
                ),
              ),
              if (readyAccounts.isNotEmpty)
                InkWell(
                  onTap: widget.automation.running
                      ? null
                      : () {
                          setState(() {
                            if (selectedAccounts.length == readyAccounts.length) {
                              selectedAccounts.clear();
                            } else {
                              selectedAccounts.addAll(readyAccounts.map((a) => a.id));
                            }
                          });
                        },
                  borderRadius: BorderRadius.circular(4),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    child: Text(
                      selectedAccounts.length == readyAccounts.length
                          ? 'Deselect All'
                          : 'Select All',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: widget.automation.running
                            ? textMuted
                            : OmniSellerBrand.orange,
                      ),
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
              color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
              borderRadius: BorderRadius.circular(5),
              border: Border.all(color: borderColor, width: 0.8),
            ),
            child: Row(
              children: [
                const Icon(PhosphorIcons.checkCircle, size: 13, color: OmniSellerDarkTokens.success),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    '${selectedAccounts.length} selected for batch execution',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
          for (final account in widget.accounts)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 2.5),
              child: InkWell(
                onTap: (account.ready && !widget.automation.running)
                    ? () => setState(() {
                          if (selectedAccounts.contains(account.id)) {
                            selectedAccounts.remove(account.id);
                          } else {
                            selectedAccounts.add(account.id);
                          }
                        })
                    : null,
                borderRadius: BorderRadius.circular(6),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                  decoration: BoxDecoration(
                    color: selectedAccounts.contains(account.id)
                        ? OmniSellerBrand.orange.withValues(alpha: 0.08)
                        : (isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset),
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(
                      color: selectedAccounts.contains(account.id)
                          ? OmniSellerBrand.orange.withValues(alpha: 0.4)
                          : borderColor,
                      width: 0.8,
                    ),
                  ),
                  child: Row(
                    children: [
                      SizedBox(
                        width: 20,
                        height: 20,
                        child: Checkbox(
                          value: selectedAccounts.contains(account.id),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
                          onChanged: (account.ready && !widget.automation.running)
                              ? (value) => setState(() {
                                    if (value == true) {
                                      selectedAccounts.add(account.id);
                                    } else {
                                      selectedAccounts.remove(account.id);
                                    }
                                  })
                              : null,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(
                              '${account.name}${account.proxy.isNotEmpty ? " • Proxy" : ""}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w600,
                                color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                              ),
                            ),
                            Text(
                              account.blocked
                                  ? 'Listing restriction saved'
                                  : account.ready
                                      ? 'Ready • ${account.group}'
                                      : 'Sign-in required',
                              style: TextStyle(
                                fontSize: 10.5,
                                color: account.blocked
                                    ? OmniSellerDarkTokens.danger
                                    : (account.ready ? OmniSellerDarkTokens.success : textMuted),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _workspaceCard() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final surfaceInset = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final isProductsMode = originalGroup['mode'] == 'products';
    final productList = isProductsMode && originalGroup['products'] is List
        ? originalGroup['products'] as List
        : [];
    final titleList = titles.text.split('\n').where((s) => s.trim().isNotEmpty).toList();
    final itemCount = isProductsMode ? productList.length : (titleList.isNotEmpty ? titleList.length : 1);
    final photoCount = isProductsMode
        ? productList.fold<int>(0, (sum, p) => sum + ((p is Map && p['images'] is List) ? (p['images'] as List).length : 0))
        : images.length;
    final locationCount = locations.text.split('\n').where((s) => s.trim().isNotEmpty).length;

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 8,
            children: [
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Container(
                    width: 24,
                    height: 24,
                    decoration: BoxDecoration(
                      color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: const Icon(PhosphorIcons.lightning, size: 13, color: OmniSellerBrand.orange),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    'Listing Group & Automation Workflow',
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                    ),
                  ),
                ],
              ),
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  OutlinedButton.icon(
                    onPressed: widget.busy ? null : _loadDemoPack,
                    style: OutlinedButton.styleFrom(
                      foregroundColor: OmniSellerBrand.orange,
                      side: BorderSide(color: OmniSellerBrand.orange.withValues(alpha: 0.5)),
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    icon: const Icon(Icons.bolt_rounded, size: 15, color: OmniSellerBrand.orange),
                    label: const Text('Load 50x Demo Pack', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 12)),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.icon(
                    onPressed: widget.busy ? null : _openItemDataDialog,
                    style: FilledButton.styleFrom(
                      backgroundColor: OmniSellerBrand.orange,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    icon: const Icon(Icons.edit_note_rounded, size: 16),
                    label: const Text('Edit Listing Data', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 14),

          // Group Selector & Controls
          Wrap(
            spacing: 10,
            runSpacing: 10,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              SizedBox(width: 210, child: _groupSelector()),
              SizedBox(width: 240, child: _automationSelector()),
              if (_isCreationEngine(automationKey)) ...[
                SizedBox(width: 215, child: _modeSelector()),
                SizedBox(width: 185, child: _strategySelector()),
              ],
            ],
          ),
          const SizedBox(height: 14),

          // Active Group Overview Inspector Panel
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: surfaceInset,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: borderColor, width: 1.0),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2.5),
                      decoration: BoxDecoration(
                        color: isLight ? Colors.white : OmniSellerDarkTokens.surface,
                        borderRadius: BorderRadius.circular(5),
                        border: Border.all(color: borderColor, width: 0.8),
                      ),
                      child: const Text(
                        'Listing Group Overview',
                        style: TextStyle(
                          color: OmniSellerBrand.orange,
                          fontWeight: FontWeight.w700,
                          fontSize: 10.5,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Group: "$selectedGroup" • $itemCount Item Draft${itemCount == 1 ? "" : "s"} • $photoCount Photos',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontWeight: FontWeight.w600,
                          fontSize: 12,
                          color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),

                // Data Metrics Summary Grid
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    _infoBadge(PhosphorIcons.bag, 'Category', category),
                    _infoBadge(PhosphorIcons.sparkle, 'Condition', condition),
                    _infoBadge(PhosphorIcons.chartLineUp, 'Price', price.text.isNotEmpty ? '\$${price.text}' : 'Flexible'),
                    _infoBadge(PhosphorIcons.globe, 'USA Locations', locationCount > 0 ? '$locationCount rotated' : 'Default US'),
                    _infoBadge(PhosphorIcons.sparkle, 'Tags', tags.text.isNotEmpty ? 'Active' : 'AI Auto'),
                  ],
                ),
                const SizedBox(height: 12),

                // Quick Action Toolbar
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    OutlinedButton.icon(
                      onPressed: widget.busy ? null : _openItemDataDialog,
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                      ),
                      icon: const Icon(PhosphorIcons.squaresFour, size: 14),
                      label: const Text('Open Full Editor', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                    ),
                    OutlinedButton.icon(
                      onPressed: widget.busy ? null : _importCsv,
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                      ),
                      icon: const Icon(PhosphorIcons.downloadSimple, size: 14),
                      label: const Text('CSV Bulk Import', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                    ),
                    OutlinedButton.icon(
                      onPressed: widget.busy ? null : _openItemDataDialog,
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                      ),
                      icon: const Icon(PhosphorIcons.package, size: 14),
                      label: const Text('Import Product Folders', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // Execution Buttons Row
          Wrap(
            spacing: 10,
            runSpacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              OutlinedButton.icon(
                onPressed: widget.busy || widget.automation.running ? null : _save,
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
                icon: const Icon(PhosphorIcons.database, size: 15),
                label: const Text('Save Listing Group', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
              ),
              OutlinedButton.icon(
                onPressed: widget.busy || widget.automation.running || widget.onValidate == null ? null : _dryRun,
                style: OutlinedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
                icon: const Icon(PhosphorIcons.shieldCheck, color: OmniSellerDarkTokens.success, size: 15),
                label: const Text('Check Setup', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
              ),
              widget.automation.running || widget.busy
                  ? FilledButton.icon(
                      onPressed: () async {
                        await widget.onCommand('stop');
                        if (mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                              content: Text('Stopping automation safely...'),
                              backgroundColor: AppColors.danger,
                            ),
                          );
                        }
                      },
                      style: FilledButton.styleFrom(
                        backgroundColor: OmniSellerDarkTokens.danger,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 9),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      ),
                      icon: const Icon(PhosphorIcons.stopCircle, size: 15, color: Colors.white),
                      label: const Text('Stop Automation', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: Colors.white)),
                    )
                  : FilledButton.icon(
                      onPressed: _start,
                      style: FilledButton.styleFrom(
                        backgroundColor: OmniSellerDarkTokens.success,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 9),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      ),
                      icon: const Icon(PhosphorIcons.playCircle, size: 15),
                      label: const Text('Start Automation', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                    ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _infoBadge(IconData icon, String label, String value) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final cardBg = isLight ? Colors.white : OmniSellerDarkTokens.surface;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: cardBg,
        borderRadius: BorderRadius.circular(6),
        border: Border.all(color: borderColor, width: 0.8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 13, color: OmniSellerBrand.orange),
          const SizedBox(width: 5),
          Text(
            '$label: ',
            style: TextStyle(
              color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
              fontSize: 10.5,
            ),
          ),
          Text(
            value,
            style: TextStyle(
              fontWeight: FontWeight.w600,
              fontSize: 10.5,
              color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
            ),
          ),
        ],
      ),
    );
  }

  Widget _statusCard([AutomationSummary? liveState]) {
    final state = liveState ?? widget.automation;
    final isLight = Theme.of(context).brightness == Brightness.light;
    final progress = state.total <= 0
        ? 0.0
        : (state.current / state.total).clamp(0.0, 1.0);
    final hasFailed = state.failed > 0 || state.needsAttention > 0;
    final statusColor = state.paused
        ? OmniSellerDarkTokens.warning
        : (state.running
            ? OmniSellerBrand.orange
            : (hasFailed
                ? (state.published > 0 ? OmniSellerDarkTokens.warning : OmniSellerDarkTokens.danger)
                : OmniSellerDarkTokens.success));

    String displayStage = state.stage;
    if (!state.running) {
      if (state.published > 0 && !hasFailed) {
        displayStage = 'Completed (${state.published} Published)';
      } else if (state.published > 0 && hasFailed) {
        displayStage = 'Completed (${state.published} Published, ${state.failed + state.needsAttention} Needs Attention)';
      } else if (state.stage == 'Failed' || state.stage == 'failed') {
        displayStage = 'Failed (${state.current}/${state.total} Attempted)';
      }
    }

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  state.running
                      ? '${state.stage} • ${state.currentAccount}'
                      : displayStage,
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                  ),
                ),
              ),
              StatusPill(
                label: state.paused
                    ? 'PAUSED'
                    : (state.running ? 'RUNNING' : (hasFailed ? (state.published > 0 ? 'PARTIAL' : 'ATTENTION') : 'READY')),
                color: statusColor,
                icon: state.paused
                    ? PhosphorIcons.pauseCircle
                    : (state.running
                          ? PhosphorIcons.arrowsClockwise
                          : (hasFailed ? PhosphorIcons.warningCircle : PhosphorIcons.checkCircle)),
              ),
            ],
          ),
          if (state.action.isNotEmpty) ...[
            const SizedBox(height: 6),
            Text(
              state.action,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                fontSize: 12,
                color: isLight
                    ? OmniSellerLightTokens.textSecondary
                    : OmniSellerDarkTokens.textSecondary,
              ),
            ),
          ],
          const SizedBox(height: 10),
          ClipRRect(
            borderRadius: BorderRadius.circular(3),
            child: LinearProgressIndicator(
              value: progress,
              minHeight: 4,
              backgroundColor: isLight ? const Color(0xFFE2E8F0) : OmniSellerDarkTokens.surfaceInset,
              valueColor: AlwaysStoppedAnimation<Color>(statusColor),
            ),
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Text(
                'Progress: ${state.current} / ${state.total} (${(progress * 100).toStringAsFixed(0)}%)',
                style: TextStyle(
                  color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                  fontSize: 11.5,
                ),
              ),
              if (state.published > 0 || state.draftsSaved > 0) ...[
                const SizedBox(width: 8),
                Text(
                  '• ${state.published} published • ${state.draftsSaved} drafts',
                  style: TextStyle(
                    color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                    fontSize: 11.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
              const Spacer(),
              if (state.running) ...[
                OutlinedButton.icon(
                  onPressed: () => widget.onCommand(state.paused ? 'resume' : 'pause'),
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                  ),
                  icon: Icon(
                    state.paused ? PhosphorIcons.playCircle : PhosphorIcons.pauseCircle,
                    size: 14,
                    color: OmniSellerBrand.orange,
                  ),
                  label: Text(
                    state.paused ? 'Resume' : 'Pause',
                    style: const TextStyle(color: OmniSellerBrand.orange, fontSize: 11),
                  ),
                ),
                const SizedBox(width: 8),
                OutlinedButton.icon(
                  onPressed: () => widget.onCommand('stop'),
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                  ),
                  icon: const Icon(PhosphorIcons.stopCircle, size: 14, color: AppColors.danger),
                  label: const Text('Stop', style: TextStyle(color: AppColors.danger, fontSize: 11)),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }

  Widget _groupSelector() => AppDropdown<String>(
    label: 'Listing Group',
    value: selectedGroup,
    items: widget.workspace.groups
        .map((g) => DropdownItem(value: g.name, label: g.name))
        .toList(),
    onChanged: (v) {
      if (v != null) {
        _loadGroup(v);
      }
    },
  );

  bool _isCreationEngine(String key) =>
      const {
        'thunder_fast_listings',
        'turbo_parallel_multitab',
        'smart_draft_publisher',
        'old_listings',
        'new_id_slow_listings',
        'super_slow_stealth',
        'ai_fast_listings',
        'create_drafts',
        'multi_city_multiplier',
        'delete_and_relist',
      }.contains(key);

  Widget _automationSelector() => AppDropdown<String>(
    label: 'Automation Engine',
    value: automationKey,
    items: widget.workspace.automations
        .where((a) => a.key != 'warm_up')
        .map((a) => DropdownItem(value: a.key, label: a.name))
        .toList(),
    onChanged: (v) => setState(() => automationKey = v ?? automationKey),
  );

  Widget _modeSelector() => AppDropdown<String>(
    label: 'Execution Mode',
    value: executionMode,
    maxMenuHeight: 380,
    items: const [
      DropdownItem(value: 'DRAFT_PUBLISH', label: 'Full Automatic Draft Publish'),
      DropdownItem(value: 'AUTOMATIC', label: 'Direct Automatic Publish'),
      DropdownItem(value: 'DRAFTS', label: 'Drafts Only (No Publish)'),
      DropdownItem(value: 'REVIEW', label: 'Interactive Review & Manual Publish'),
      DropdownItem(value: 'DRY_RUN', label: 'Dry Run Diagnostic'),
    ],
    onChanged: (v) => setState(() => executionMode = v ?? executionMode),
  );

  Widget _strategySelector() => AppDropdown<String>(
    label: 'Publish Strategy',
    value: publishStrategy,
    items: const [
      DropdownItem(value: 'batch', label: 'Batch Publish (Fast)'),
      DropdownItem(value: 'sequential', label: 'Sequential (Safe)'),
    ],
    onChanged: (v) => setState(() => publishStrategy = v ?? publishStrategy),
  );
}

class _ListingSystemStrip extends StatelessWidget {
  const _ListingSystemStrip({required this.system});
  final SystemMetrics system;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
      decoration: BoxDecoration(
        color: surfaceColor,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: borderColor, width: 1.0),
      ),
      child: Row(
        children: [
          const Icon(PhosphorIcons.terminal, size: 15, color: OmniSellerBrand.orange),
          const SizedBox(width: 8),
          Text(
            'RAM: ${system.ramPercent.toStringAsFixed(0)}% • Engine: ${system.backendStatus}',
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
            ),
          ),
          const Spacer(),
          const Icon(PhosphorIcons.shieldCheck, size: 15, color: OmniSellerDarkTokens.success),
          const SizedBox(width: 6),
          const Text(
            'Anti-Ban Guard Active',
            style: TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w700,
              color: OmniSellerDarkTokens.success,
            ),
          ),
        ],
      ),
    );
  }
}
