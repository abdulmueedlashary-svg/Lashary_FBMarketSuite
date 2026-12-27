import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../theme/app_theme.dart';
import '../widgets/app_dropdown.dart';
import '../widgets/dry_run_result_dialog.dart';
import '../widgets/glass_card.dart';

class SpecializedListingsPage extends StatefulWidget {
  const SpecializedListingsPage({
    super.key,
    required this.kind,
    required this.accounts,
    required this.settings,
    required this.busy,
    required this.message,
    required this.onRun,
    this.onValidate,
  });

  final String kind;
  final List<AccountSummary> accounts;
  final Map<String, dynamic> settings;
  final bool busy;
  final String message;
  final Future<bool> Function(Map<String, dynamic>) onRun;
  final Future<Map<String, dynamic>?> Function(Map<String, dynamic>)? onValidate;

  @override
  State<SpecializedListingsPage> createState() => _SpecializedListingsPageState();
}

class _SpecializedListingsPageState extends State<SpecializedListingsPage> {
  final title = TextEditingController(),
      price = TextEditingController(),
      description = TextEditingController(),
      locations = TextEditingController();
  final fields = <String, TextEditingController>{};
  final images = <String>[];
  String accountId = '';
  bool publish = false;
  bool get vehicle => widget.kind == 'vehicle';

  @override
  void initState() {
    super.initState();
    if (widget.accounts.isNotEmpty && accountId.isEmpty) {
      accountId = widget.accounts.first.id;
    }
    final fieldKeys = vehicle
        ? [
            'vehicle_type',
            'year',
            'make',
            'model',
            'mileage',
            'body_style',
            'exterior_color',
            'transmission',
            'fuel',
            'title_status',
          ]
        : [
            'home_type',
            'listing_type',
            'bedrooms',
            'bathrooms',
            'square_feet',
            'address',
            'laundry',
            'parking',
            'air_conditioning',
            'heating',
          ];
    for (final key in fieldKeys) {
      fields[key] = TextEditingController();
    }
  }

  @override
  void didUpdateWidget(covariant SpecializedListingsPage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.accounts.isNotEmpty && !widget.accounts.any((a) => a.id == accountId)) {
      accountId = widget.accounts.first.id;
    }
  }

  @override
  void dispose() {
    title.dispose();
    price.dispose();
    description.dispose();
    locations.dispose();
    for (final item in fields.values) {
      item.dispose();
    }
    super.dispose();
  }

  Future<void> _photos() async {
    final result = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: const ['jpg', 'jpeg', 'png', 'webp'],
    );
    if (result.isNotEmpty && mounted) {
      setState(
        () => images.addAll(
          result
              .map((item) => item.path)
              .whereType<String>()
              .where((path) => !images.contains(path)),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final label = vehicle ? 'Vehicle Listings' : 'Property Listings';
    final subtitle = vehicle
        ? 'High-precision vehicle listing builder with VIN/spec tags, mileage, and clean condition metadata.'
        : 'Structured real estate and rental property listing workflow with zoning, amenities, and layout specs.';

    final identityKeys = vehicle
        ? ['year', 'make', 'model', 'body_style', 'vehicle_type']
        : ['home_type', 'listing_type', 'address'];

    final specKeys = vehicle
        ? ['mileage', 'transmission', 'fuel', 'exterior_color', 'title_status']
        : ['bedrooms', 'bathrooms', 'square_feet', 'laundry', 'parking', 'air_conditioning', 'heating'];

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 1100),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 36,
                  height: 36,
                  decoration: BoxDecoration(
                    color: (vehicle ? AppColors.warning : AppColors.indigo).withValues(alpha: isLight ? 0.12 : 0.18),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: (vehicle ? AppColors.warning : AppColors.indigo).withValues(alpha: isLight ? 0.25 : 0.35),
                    ),
                  ),
                  child: Icon(
                    vehicle ? Icons.directions_car_rounded : Icons.apartment_rounded,
                    color: vehicle ? AppColors.warning : AppColors.indigo,
                    size: 20,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(label, style: Theme.of(context).textTheme.headlineLarge),
                      const SizedBox(height: 2),
                      Text(
                        subtitle,
                        style: TextStyle(
                          color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            if (widget.message.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 14),
                child: Text(
                  widget.message,
                  style: const TextStyle(
                    color: AppColors.warning,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            const SizedBox(height: 20),

            // Main Form Container
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  // Section 1: Target Profile
                  _sectionHeader(
                    icon: Icons.account_circle_rounded,
                    title: 'Target Facebook Account Profile',
                    subtitle: 'Select which isolated browser session will deploy this listing.',
                    isLight: isLight,
                  ),
                  const SizedBox(height: 12),
                  AppDropdown<String>(
                    label: 'Target Facebook Account Profile',
                    value: accountId.isNotEmpty
                        ? accountId
                        : (widget.accounts.isNotEmpty ? widget.accounts.first.id : ''),
                    items: widget.accounts
                        .map(
                          (a) => DropdownItem(
                            value: a.id,
                            label: '${a.name} (${a.group})',
                            badge: a.ready ? 'Ready' : 'Login Required',
                            badgeColor: a.ready ? AppColors.success : AppColors.warning,
                          ),
                        )
                        .toList(),
                    onChanged: widget.busy
                        ? (_) {}
                        : (value) {
                            if (value != null) {
                              setState(() => accountId = value);
                            }
                          },
                  ),
                  const SizedBox(height: 20),
                  const Divider(height: 1),
                  const SizedBox(height: 20),

                  // Section 2: Identity & Core Details
                  _sectionHeader(
                    icon: Icons.badge_rounded,
                    title: vehicle ? 'Vehicle Identity & Title' : 'Property Identity & Type',
                    subtitle: vehicle ? 'Year, make, model, and primary headline.' : 'Title, residence type, and physical address.',
                    isLight: isLight,
                  ),
                  const SizedBox(height: 14),
                  LayoutBuilder(
                    builder: (context, box) {
                      final width = box.maxWidth >= 720
                          ? ((box.maxWidth - 18) / 2).floorToDouble()
                          : box.maxWidth;
                      return Wrap(
                        spacing: 14,
                        runSpacing: 14,
                        children: [
                          SizedBox(
                            width: width,
                            child: TextField(
                              controller: title,
                              decoration: const InputDecoration(labelText: 'Title'),
                            ),
                          ),
                          SizedBox(
                            width: width,
                            child: TextField(
                              controller: price,
                              decoration: const InputDecoration(labelText: 'Price'),
                            ),
                          ),
                          for (final key in identityKeys)
                            if (fields.containsKey(key))
                              SizedBox(
                                width: width,
                                child: TextField(
                                  controller: fields[key],
                                  decoration: InputDecoration(labelText: _label(key)),
                                ),
                              ),
                        ],
                      );
                    },
                  ),
                  const SizedBox(height: 20),
                  const Divider(height: 1),
                  const SizedBox(height: 20),

                  // Section 3: Technical Specifications
                  _sectionHeader(
                    icon: Icons.tune_rounded,
                    title: vehicle ? 'Vehicle Specifications' : 'Property Features & Amenities',
                    subtitle: vehicle ? 'Mileage, powertrain, color, and title brand.' : 'Bedrooms, bathrooms, square footage, and climate features.',
                    isLight: isLight,
                  ),
                  const SizedBox(height: 14),
                  LayoutBuilder(
                    builder: (context, box) {
                      final width = box.maxWidth >= 720
                          ? ((box.maxWidth - 18) / 2).floorToDouble()
                          : box.maxWidth;
                      return Wrap(
                        spacing: 14,
                        runSpacing: 14,
                        children: [
                          for (final key in specKeys)
                            if (fields.containsKey(key))
                              SizedBox(
                                width: width,
                                child: TextField(
                                  controller: fields[key],
                                  decoration: InputDecoration(labelText: _label(key)),
                                ),
                              ),
                        ],
                      );
                    },
                  ),
                  const SizedBox(height: 20),
                  const Divider(height: 1),
                  const SizedBox(height: 20),

                  // Section 4: Locations & Copy
                  _sectionHeader(
                    icon: Icons.location_on_rounded,
                    title: 'Target Geography & Copy',
                    subtitle: 'Marketplace cities to rotate and detailed buyer description.',
                    isLight: isLight,
                  ),
                  const SizedBox(height: 14),
                  TextField(
                    controller: locations,
                    minLines: 2,
                    maxLines: 4,
                    decoration: const InputDecoration(
                      labelText: 'Locations',
                      helperText: 'One target location per line.',
                    ),
                  ),
                  const SizedBox(height: 14),
                  TextField(
                    controller: description,
                    minLines: 4,
                    maxLines: 8,
                    decoration: const InputDecoration(labelText: 'Description'),
                  ),
                  const SizedBox(height: 20),
                  const Divider(height: 1),
                  const SizedBox(height: 20),

                  // Section 5: Media & Photos
                  _sectionHeader(
                    icon: Icons.photo_library_rounded,
                    title: 'Media & Photo Assets',
                    subtitle: 'Upload high-resolution vehicle/property photography.',
                    isLight: isLight,
                  ),
                  const SizedBox(height: 14),
                  Wrap(
                    spacing: 12,
                    runSpacing: 10,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      OutlinedButton.icon(
                        onPressed: widget.busy ? null : _photos,
                        icon: const Icon(Icons.add_photo_alternate_outlined),
                        label: const Text('Choose photos'),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                        decoration: BoxDecoration(
                          color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
                        ),
                        child: Text(
                          '${images.length} photos selected',
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                            color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                          ),
                        ),
                      ),
                      if (images.isNotEmpty)
                        IconButton(
                          onPressed: widget.busy ? null : () => setState(images.clear),
                          icon: const Icon(Icons.clear_rounded, size: 18),
                          tooltip: 'Clear all photos',
                        ),
                    ],
                  ),
                  if (images.isNotEmpty) ...[
                    const SizedBox(height: 12),
                    SizedBox(
                      height: 72,
                      child: ListView.separated(
                        scrollDirection: Axis.horizontal,
                        itemCount: images.length,
                        separatorBuilder: (_, _) => const SizedBox(width: 8),
                        itemBuilder: (context, idx) {
                          final path = images[idx];
                          return Stack(
                            children: [
                              Container(
                                width: 72,
                                height: 72,
                                decoration: BoxDecoration(
                                  borderRadius: BorderRadius.circular(8),
                                  border: Border.all(color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border),
                                  image: DecorationImage(
                                    image: FileImage(File(path)),
                                    fit: BoxFit.cover,
                                  ),
                                ),
                              ),
                              Positioned(
                                top: 2,
                                right: 2,
                                child: InkWell(
                                  onTap: () => setState(() => images.removeAt(idx)),
                                  child: Container(
                                    padding: const EdgeInsets.all(2),
                                    decoration: const BoxDecoration(
                                      color: Colors.black87,
                                      shape: BoxShape.circle,
                                    ),
                                    child: const Icon(Icons.close, size: 12, color: Colors.white),
                                  ),
                                ),
                              ),
                            ],
                          );
                        },
                      ),
                    ),
                  ],
                  const SizedBox(height: 20),
                  const Divider(height: 1),
                  const SizedBox(height: 14),

                  // Consent & Execution Actions
                  CheckboxListTile(
                    value: publish,
                    contentPadding: EdgeInsets.zero,
                    onChanged: widget.busy
                        ? null
                        : (value) => setState(() => publish = value == true),
                    title: const Text(
                      'Publish immediately to live Marketplace feed (requires confirmation)',
                    ),
                    subtitle: Text(
                      publish
                          ? 'Execution mode: DRAFT_PUBLISH (live publish confirmed)'
                          : 'Execution mode: DRAFTS (saves draft on Facebook without publishing)',
                    ),
                  ),
                  const SizedBox(height: 12),
                  Wrap(
                    spacing: 10,
                    runSpacing: 10,
                    alignment: WrapAlignment.end,
                    children: [
                      OutlinedButton.icon(
                        onPressed: widget.busy || widget.onValidate == null
                            ? null
                            : _dryRun,
                        icon: const Icon(
                          Icons.rule_rounded,
                          size: 16,
                          color: AppColors.cyan,
                        ),
                        label: const Text('Validate / Dry Run'),
                      ),
                      FilledButton.icon(
                        onPressed: widget.busy ? null : _startReal,
                        style: FilledButton.styleFrom(
                          backgroundColor: OmniSellerBrand.orange,
                          foregroundColor: Colors.white,
                        ),
                        icon: const Icon(Icons.play_arrow_rounded),
                        label: const Text('Run listing automation'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _sectionHeader({
    required IconData icon,
    required String title,
    required String subtitle,
    required bool isLight,
  }) {
    return Row(
      children: [
        Icon(icon, size: 16, color: OmniSellerBrand.orange),
        const SizedBox(width: 8),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                ),
              ),
              Text(
                subtitle,
                style: TextStyle(
                  fontSize: 11,
                  color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Map<String, dynamic> _buildPayload() {
    final effectiveAccountId = accountId.isNotEmpty
        ? accountId
        : (widget.accounts.isNotEmpty ? widget.accounts.first.id : '');
    return {
      'action': widget.kind,
      'accountId': effectiveAccountId,
      'executionMode': publish ? 'DRAFT_PUBLISH' : 'DRAFTS',
      'confirmPublish': publish,
      'listing': {
        'title': title.text.trim(),
        'price': price.text.trim(),
        'description': description.text.trim(),
        'locations': locations.text
            .split('\n')
            .map((line) => line.trim())
            .where((line) => line.isNotEmpty)
            .toList(),
        'images': images,
        for (final entry in fields.entries) entry.key: entry.value.text.trim(),
      },
    };
  }

  Future<void> _startReal() async {
    await widget.onRun(_buildPayload());
  }

  Future<void> _dryRun() async {
    if (widget.onValidate == null) return;
    final report = await widget.onValidate!(_buildPayload());
    if (!mounted || report == null) return;
    DryRunResultDialog.show(context, report: report, onStartReal: _startReal);
  }

  String _label(String key) => key
      .split('_')
      .map(
        (word) => word.isEmpty
            ? word
            : '${word[0].toUpperCase()}${word.substring(1)}',
      )
      .join(' ');
}
