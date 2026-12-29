import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../theme/app_theme.dart';
import '../widgets/app_dropdown.dart';
import '../widgets/glass_card.dart';

class ScrapeDataPage extends StatefulWidget {
  const ScrapeDataPage({
    super.key,
    required this.accounts,
    required this.busy,
    required this.onStart,
  });

  final List<AccountSummary> accounts;
  final bool busy;
  final Future<bool> Function(Map<String, dynamic> command) onStart;

  @override
  State<ScrapeDataPage> createState() => _ScrapeDataPageState();
}

class _ScrapeDataPageState extends State<ScrapeDataPage> {
  final _urlsCtrl = TextEditingController();
  final _outputCtrl = TextEditingController(text: 'marketplace_data.csv');
  String? _selectedAccountId;
  bool _isStarting = false;

  final _fields = <String, bool>{
    'title': true,
    'price': true,
    'description': true,
    'condition': true,
    'image': true,
    'page_text': false,
  };

  final _fieldLabels = <String, String>{
    'title': 'Item Title',
    'price': 'Item Price',
    'description': 'Description Text',
    'condition': 'Item Condition',
    'image': 'Main Image URL',
    'page_text': 'Full Visible Page Text',
  };

  @override
  void initState() {
    super.initState();
    if (widget.accounts.isNotEmpty) {
      _selectedAccountId = widget.accounts.first.id;
    }
  }

  @override
  void dispose() {
    _urlsCtrl.dispose();
    _outputCtrl.dispose();
    super.dispose();
  }

  Future<void> _chooseOutputFile() async {
    // ignore: deprecated_member_use
    final selectedDir = await FilePicker.getDirectoryPath(
      dialogTitle: 'Choose directory for CSV export',
    );
    if (selectedDir != null && selectedDir.isNotEmpty) {
      setState(() => _outputCtrl.text = '$selectedDir\\marketplace_data.csv');
    }
  }

  Future<void> _handleStart() async {
    final account = widget.accounts.where((a) => a.id == _selectedAccountId).firstOrNull;
    if (account == null) {
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please select an active Facebook account first.')),
      );
      return;
    }

    final urls = _urlsCtrl.text
        .split('\n')
        .map((s) => s.trim())
        .where((s) => s.isNotEmpty)
        .toList();

    if (urls.isEmpty) {
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter at least one Facebook Marketplace URL.')),
      );
      return;
    }

    final selectedFields = _fields.entries.where((e) => e.value).map((e) => e.key).toList();
    if (selectedFields.isEmpty) {
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please select at least one field to scrape.')),
      );
      return;
    }

    setState(() => _isStarting = true);
    try {
      final command = <String, dynamic>{
        'automationKey': 'scrape_listing',
        'accountId': account.id,
        'executionMode': 'AUTOMATIC',
        'publishStrategy': 'sequential',
        'urls': urls,
        'fields': selectedFields,
        'outputCsv': _outputCtrl.text.trim(),
      };

      await widget.onStart(command);
    } finally {
      if (mounted) setState(() => _isStarting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isBusy = widget.busy || _isStarting;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Scrape Marketplace Data', style: Theme.of(context).textTheme.headlineLarge),
          const SizedBox(height: 6),
          const Text(
            'Collect structured product titles, prices, descriptions, and photos from Facebook Marketplace into CSV.',
            style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
          ),
          const SizedBox(height: 20),

          GlassCard(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  AppDropdown<String>(
                    label: 'Account Profile',
                    value: _selectedAccountId ?? (widget.accounts.isNotEmpty ? widget.accounts.first.id : ''),
                    items: widget.accounts
                        .map((a) => DropdownItem(value: a.id, label: '${a.name} (${a.group})'))
                        .toList(),
                    onChanged: (v) => setState(() => _selectedAccountId = v),
                  ),
                  const SizedBox(height: 16),

                  const Text('Marketplace Item or Group URLs (one per line):', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                  const SizedBox(height: 8),
                  TextField(
                    controller: _urlsCtrl,
                    maxLines: 5,
                    decoration: const InputDecoration(
                      hintText: 'https://www.facebook.com/marketplace/item/123456789\nhttps://www.facebook.com/marketplace/item/987654321',
                    ),
                  ),
                  const SizedBox(height: 16),

                  const Text('Fields to Collect:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 16,
                    runSpacing: 8,
                    children: _fields.keys.map((k) {
                      return InkWell(
                        onTap: () => setState(() => _fields[k] = !(_fields[k] ?? false)),
                        borderRadius: BorderRadius.circular(8),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Checkbox(
                                value: _fields[k] ?? false,
                                onChanged: (v) => setState(() => _fields[k] = v ?? false),
                              ),
                              Text(_fieldLabels[k] ?? k, style: const TextStyle(fontSize: 13)),
                            ],
                          ),
                        ),
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 16),

                  const Text('Output CSV File:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _outputCtrl,
                          decoration: const InputDecoration(hintText: r'C:\path\to\marketplace_data.csv'),
                        ),
                      ),
                      const SizedBox(width: 10),
                      OutlinedButton.icon(
                        onPressed: _chooseOutputFile,
                        icon: const Icon(Icons.folder_open_rounded, size: 16),
                        label: const Text('Browse'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 20),

                  SizedBox(
                    width: double.infinity,
                    height: 48,
                    child: FilledButton.icon(
                      onPressed: isBusy ? null : _handleStart,
                      style: FilledButton.styleFrom(
                        backgroundColor: AppColors.primary,
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                      ),
                      icon: isBusy
                          ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                          : const Icon(Icons.download_rounded, size: 18),
                      label: const Text('Start Data Extraction', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14)),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
