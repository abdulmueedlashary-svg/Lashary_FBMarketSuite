import 'dart:convert';
import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/app_dropdown.dart';
import '../widgets/empty_state_view.dart';
import '../widgets/glass_card.dart';
import '../widgets/lashary_context_menu.dart';

typedef SaveListingGroup =
    Future<bool> Function(String name, Map<String, dynamic> data);
typedef DeleteListingGroup = Future<bool> Function(String name);

class InventoryPage extends StatefulWidget {
  const InventoryPage({
    super.key,
    required this.workspace,
    required this.busy,
    required this.commandMessage,
    required this.onSaveGroup,
    this.onDeleteGroup,
  });

  final ListingWorkspace workspace;
  final bool busy;
  final String commandMessage;
  final SaveListingGroup onSaveGroup;
  final DeleteListingGroup? onDeleteGroup;

  @override
  State<InventoryPage> createState() => _InventoryPageState();
}

class _InventoryPageState extends State<InventoryPage> {
  String _searchQuery = '';
  String _modeFilter = 'All';

  Future<void> _backupToSsd() async {
    final groups = widget.workspace.groups;
    if (groups.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('No listing groups available to backup.'),
          backgroundColor: AppColors.warning,
        ),
      );
      return;
    }

    // ignore: deprecated_member_use
    final selectedDir = await FilePicker.getDirectoryPath(
      dialogTitle: 'Select Backup Destination Folder (SSD / Drive)',
    );
    if (selectedDir == null || selectedDir.trim().isEmpty) return;

    final backupData = {
      'version': '1.1',
      'app': 'OmniSeller',
      'created_at': DateTime.now().toIso8601String(),
      'group_count': groups.length,
      'groups': groups.map((g) => {
        'name': g.name,
        'mode': g.mode,
        'data': g.data,
      }).toList(),
    };

    try {
      final savePath = '$selectedDir${Platform.pathSeparator}Lashary_Workspace_Backup_${DateTime.now().millisecondsSinceEpoch}.json';
      final file = File(savePath);
      await file.writeAsString(const JsonEncoder.withIndent('  ').convert(backupData));
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Workspace backup saved successfully: ${file.path}'),
            backgroundColor: AppColors.success,
            duration: const Duration(seconds: 5),
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to save backup: $e'), backgroundColor: AppColors.danger),
        );
      }
    }
  }

  Future<void> _restoreBackup() async {
    final pickedFiles = await FilePicker.pickFiles(
      dialogTitle: 'Select Workspace Backup JSON File',
      type: FileType.custom,
      allowedExtensions: ['json'],
    );
    if (pickedFiles.isEmpty) return;
    final path = pickedFiles.first.path;
    if (path == null) return;

    try {
      final file = File(path);
      if (!file.existsSync()) return;
      final content = await file.readAsString();
      final dynamic decoded = jsonDecode(content);

      List<dynamic>? rawGroups;
      if (decoded is Map && decoded['groups'] is List) {
        rawGroups = decoded['groups'] as List;
      } else if (decoded is List) {
        rawGroups = decoded;
      }

      if (rawGroups == null || rawGroups.isEmpty) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('No valid groups found in backup file.'), backgroundColor: AppColors.warning),
          );
        }
        return;
      }

      int restoredCount = 0;
      for (final item in rawGroups) {
        if (item is Map) {
          final name = (item['name'] ?? 'Restored Group ${restoredCount + 1}').toString();
          final groupData = item['data'] is Map ? Map<String, dynamic>.from(item['data'] as Map) : Map<String, dynamic>.from(item);
          final ok = await widget.onSaveGroup(name, groupData);
          if (ok) restoredCount++;
        }
      }

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Successfully restored $restoredCount listing groups from backup!'),
            backgroundColor: AppColors.success,
            duration: const Duration(seconds: 5),
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to restore backup: $e'), backgroundColor: AppColors.danger),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final groups = widget.workspace.groups;
    final totalItems = groups.fold<int>(
      0,
      (sum, g) => sum + (g.listingCount > 0 ? g.listingCount : 1),
    );

    final filteredGroups = groups.where((g) {
      if (_modeFilter != 'All' && g.mode != _modeFilter) {
        return false;
      }
      if (_searchQuery.isEmpty) return true;
      final q = _searchQuery.toLowerCase();
      return g.name.toLowerCase().contains(q) ||
          g.mode.toLowerCase().contains(q);
    }).toList();

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 16,
            runSpacing: 10,
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              ConstrainedBox(
                constraints: const BoxConstraints(minWidth: 240),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Listing Inventory & Groups',
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const SizedBox(height: 7),
                    const Text(
                      'Manage persisted listing groups, standard inventories, and product payloads.',
                    ),
                  ],
                ),
              ),
              StatusPill(
                label: '${groups.length} Groups • $totalItems Items',
                color: OmniSellerBrand.orange,
                icon: Icons.inventory_2_rounded,
              ),
            ],
          ),
          if (widget.commandMessage.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 14),
              child: Text(
                widget.commandMessage,
                style: const TextStyle(
                  color: AppColors.warning,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          const SizedBox(height: 20),

          // Search and filters bar
          GlassCard(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            child: Wrap(
              spacing: 12,
              runSpacing: 10,
              crossAxisAlignment: WrapCrossAlignment.center,
              alignment: WrapAlignment.spaceBetween,
              children: [
                ConstrainedBox(
                  constraints: const BoxConstraints(minWidth: 240, maxWidth: 360),
                  child: TextField(
                    style: TextStyle(
                      color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                      fontSize: 13,
                    ),
                    decoration: InputDecoration(
                      hintText: 'Search listing groups by name or category...',
                      hintStyle: const TextStyle(
                        color: AppColors.textMuted,
                        fontSize: 13,
                      ),
                      prefixIcon: const Icon(
                        Icons.search_rounded,
                        size: 18,
                        color: OmniSellerBrand.orange,
                      ),
                      isDense: true,
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 10,
                      ),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide(
                          color: AppColors.border.withValues(alpha: 0.5),
                        ),
                      ),
                    ),
                    onChanged: (v) => setState(() => _searchQuery = v.trim()),
                  ),
                ),
                SizedBox(
                  width: 160,
                  child: AppDropdown<String>(
                    value: _modeFilter,
                    items: const [
                      DropdownItem(value: 'All', label: 'All Modes'),
                      DropdownItem(
                        value: 'standard',
                        label: 'Standard Items',
                        icon: Icons.shopping_bag_rounded,
                      ),
                      DropdownItem(
                        value: 'vehicle',
                        label: 'Vehicles',
                        icon: Icons.directions_car_rounded,
                      ),
                      DropdownItem(
                        value: 'property',
                        label: 'Properties',
                        icon: Icons.apartment_rounded,
                      ),
                    ],
                    onChanged: (v) {
                      if (v != null) setState(() => _modeFilter = v);
                    },
                  ),
                ),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    OutlinedButton.icon(
                      onPressed: _restoreBackup,
                      icon: const Icon(Icons.file_upload_outlined, size: 15),
                      label: const Text('Restore Backup', style: TextStyle(fontSize: 12)),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: _backupToSsd,
                      icon: const Icon(Icons.save_as_rounded, size: 15),
                      label: const Text('Backup (SSD)', style: TextStyle(fontSize: 12)),
                    ),
                    FilledButton.icon(
                      onPressed: () => _showCreateGroupDialog(context),
                      icon: const Icon(Icons.add_rounded, size: 16),
                      label: const Text('New Group', style: TextStyle(fontSize: 12)),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          if (filteredGroups.isEmpty)
            EmptyStateView(
              icon: PhosphorIconsRegular.package,
              iconColor: OmniIconColors.mintGreen,
              title: _searchQuery.isNotEmpty || _modeFilter != 'All'
                  ? 'No matching listing groups'
                  : 'No listing groups yet',
              message: _searchQuery.isNotEmpty || _modeFilter != 'All'
                  ? 'Try clearing the search query or mode filter.'
                  : 'Create new listing groups in the Item Listings workspace.',
            )
          else
            Column(
              children: [
                for (final g in filteredGroups) ...[
                  LasharyContextMenuRegion(
                    items: [
                      ContextMenuItem(
                        label: 'Inspect Details',
                        icon: Icons.visibility_rounded,
                        onTap: () => _showInspectDialog(context, g),
                      ),
                      ContextMenuItem(
                        label: 'Clone Group',
                        icon: Icons.copy_rounded,
                        onTap: () => _showCloneDialog(context, g),
                      ),
                      ContextMenuItem(
                        label: 'Copy Group Name',
                        icon: Icons.text_fields_rounded,
                        onTap: () => UrlLauncherService.copyToClipboard(g.name),
                      ),
                      if (widget.onDeleteGroup != null && g.name != 'Default')
                        ContextMenuItem(
                          label: 'Delete Group',
                          icon: Icons.delete_forever_rounded,
                          isDestructive: true,
                          dividerBefore: true,
                          onTap: () => _showDeleteDialog(context, g),
                        ),
                    ],
                    child: GlassCard(
                      padding: const EdgeInsets.all(18),
                      child: Row(
                        children: [
                          Container(
                            width: 32,
                            height: 32,
                            decoration: BoxDecoration(
                              color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                              borderRadius: BorderRadius.circular(8),
                              border: Border.all(
                                color: OmniSellerBrand.orange.withValues(alpha: 0.25),
                                width: 1,
                              ),
                            ),
                            child: const Icon(
                              PhosphorIcons.package,
                              size: 16,
                              color: OmniSellerBrand.orange,
                            ),
                          ),
                          const SizedBox(width: 14),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Text(
                                      g.name,
                                      style: TextStyle(
                                        fontSize: 13.5,
                                        fontWeight: FontWeight.w700,
                                        color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                                        letterSpacing: -0.2,
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    Container(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 6,
                                        vertical: 2,
                                      ),
                                      decoration: BoxDecoration(
                                        color: isLight
                                            ? OmniSellerLightTokens.surfaceInset
                                            : OmniSellerDarkTokens.surfaceInset,
                                        borderRadius: BorderRadius.circular(4),
                                        border: Border.all(
                                          color: isLight
                                              ? OmniSellerLightTokens.border
                                              : OmniSellerDarkTokens.controlBorder,
                                          width: 1,
                                        ),
                                      ),
                                      child: Text(
                                        g.mode.toUpperCase(),
                                        style: TextStyle(
                                          color: isLight
                                              ? OmniSellerLightTokens.textSecondary
                                              : AppColors.textSecondary,
                                          fontSize: 10,
                                          fontWeight: FontWeight.w600,
                                          letterSpacing: 0.5,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  '${g.listingCount} item(s) configured in group',
                                  style: const TextStyle(
                                    color: AppColors.textMuted,
                                    fontSize: 12,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          Row(
                            children: [
                              OutlinedButton.icon(
                                onPressed: () => _showInspectDialog(context, g),
                                icon: const Icon(
                                  Icons.visibility_rounded,
                                  size: 16,
                                ),
                                label: const Text('Inspect'),
                              ),
                              const SizedBox(width: 8),
                              OutlinedButton.icon(
                                onPressed: () => _showCloneDialog(context, g),
                                icon: const Icon(Icons.copy_rounded, size: 16),
                                label: const Text('Clone'),
                              ),
                              if (widget.onDeleteGroup != null &&
                                  g.name != 'Default') ...[
                                const SizedBox(width: 8),
                                OutlinedButton.icon(
                                  style: OutlinedButton.styleFrom(
                                    foregroundColor: AppColors.danger,
                                    side: BorderSide(
                                      color: AppColors.danger.withValues(
                                        alpha: 0.4,
                                      ),
                                    ),
                                  ),
                                  onPressed: widget.busy
                                      ? null
                                      : () => _showDeleteDialog(context, g),
                                  icon: const Icon(
                                    Icons.delete_outline_rounded,
                                    size: 16,
                                  ),
                                  label: const Text('Delete'),
                                ),
                              ],
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                ],
              ],
            ),
        ],
      ),
    );
  }

  void _showInspectDialog(BuildContext context, ListingGroupSummary group) {
    final rawData = group.data;
    final std = rawData['standard'] as Map? ?? {};
    final titles = List<String>.from(std['titles'] as List? ?? const []);
    final locations = List<String>.from(std['locations'] as List? ?? const []);
    final price = std['price']?.toString() ?? '';
    final description = std['description']?.toString() ?? '';

    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(
          'Inventory Group: ${group.name}',
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
        content: SizedBox(
          width: 520,
          child: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'Mode: ${group.mode.toUpperCase()}',
                  style: const TextStyle(
                    color: AppColors.cyan,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 10),
                if (price.isNotEmpty)
                  Text(
                    'Default Price: \$$price',
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                if (locations.isNotEmpty)
                  Text(
                    'Locations: ${locations.join(", ")}',
                    style: const TextStyle(color: AppColors.textMuted),
                  ),
                const SizedBox(height: 14),
                const Text(
                  'Titles in Group:',
                  style: TextStyle(fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 6),
                if (titles.isEmpty)
                  const Text(
                    'No titles in this group.',
                    style: TextStyle(color: AppColors.textMuted),
                  )
                else
                  for (int i = 0; i < titles.length; i++)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 2),
                      child: Text(
                        '${i + 1}. ${titles[i]}',
                        style: const TextStyle(fontSize: 13),
                      ),
                    ),
                if (description.isNotEmpty) ...[
                  const SizedBox(height: 14),
                  const Text(
                    'Description Preview:',
                    style: TextStyle(fontWeight: FontWeight.w800),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(
                      color: AppColors.textMuted,
                      fontSize: 12,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
        actions: [
          FilledButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  Future<void> _showCreateGroupDialog(BuildContext context) async {
    await showDialog<void>(
      context: context,
      builder: (ctx) => OwnedTextControllerDialog(
        builder: (controller) => AlertDialog(
          title: const Text(
            'Create Listing Group',
            style: TextStyle(fontWeight: FontWeight.w700),
          ),
          content: SizedBox(
            width: 400,
            child: TextField(
              controller: controller,
              autofocus: true,
              decoration: const InputDecoration(
                labelText: 'Group Name',
                hintText: 'e.g. Electronics, Tools, Furniture',
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () async {
                final newName = controller.text.trim();
                if (newName.isNotEmpty) {
                  Navigator.of(ctx).pop();
                  await widget.onSaveGroup(
                    newName,
                    const {
                      'mode': 'standard',
                      'standard': {
                        'tabs': 1,
                        'min_price': '',
                        'max_price': '',
                        'category': 'Miscellaneous',
                        'condition': 'New',
                        'titles': <String>[],
                        'description': '',
                        'locations': <String>[],
                        'images': <String>[],
                      },
                    },
                  );
                }
              },
              child: const Text('Create Group'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _showCloneDialog(BuildContext context, ListingGroupSummary group) async {
    await showDialog<void>(
      context: context,
      builder: (ctx) => OwnedTextControllerDialog(
        initialText: '${group.name}_copy',
        builder: (controller) => AlertDialog(
          title: const Text(
            'Clone Listing Group',
            style: TextStyle(fontWeight: FontWeight.w700),
          ),
          content: SizedBox(
            width: 400,
            child: TextField(
              controller: controller,
              decoration: const InputDecoration(labelText: 'New Group Name'),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () async {
                final newName = controller.text.trim();
                if (newName.isNotEmpty) {
                  Navigator.of(ctx).pop();
                  await widget.onSaveGroup(
                    newName,
                    Map<String, dynamic>.from(group.data),
                  );
                }
              },
              child: const Text('Clone Group'),
            ),
          ],
        ),
      ),
    );
  }

  void _showDeleteDialog(BuildContext context, ListingGroupSummary group) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(
          'Delete Listing Group "${group.name}"?',
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
        content: Text(
          'Are you sure you want to permanently delete the listing group "${group.name}"? '
          'This will remove its saved configuration from local workspace storage. '
          'This action cannot be undone.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Cancel'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppColors.danger),
            onPressed: () async {
              Navigator.of(ctx).pop();
              if (widget.onDeleteGroup != null) {
                await widget.onDeleteGroup!(group.name);
              }
            },
            child: const Text('Delete Group'),
          ),
        ],
      ),
    );
  }
}
