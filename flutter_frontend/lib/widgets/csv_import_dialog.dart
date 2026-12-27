import 'dart:io';
import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import '../theme/app_theme.dart';

class CsvImportResult {
  const CsvImportResult({
    required this.importedTitles,
    this.price,
    this.description,
    this.category,
    this.condition,
    this.locations = const [],
    this.images = const [],
    required this.validRows,
    required this.invalidRows,
  });

  final List<String> importedTitles;
  final String? price;
  final String? description;
  final String? category;
  final String? condition;
  final List<String> locations;
  final List<String> images;
  final int validRows;
  final int invalidRows;
}

class CsvImportDialog extends StatefulWidget {
  const CsvImportDialog({super.key});

  static Future<CsvImportResult?> show(BuildContext context) async {
    final pickerResult = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: const ['csv', 'txt'],
      dialogTitle: 'Select CSV / TXT listing file',
    );
    if (pickerResult.isEmpty || pickerResult.first.path == null) return null;
    final file = File(pickerResult.first.path!);
    if (!context.mounted) return null;

    return showDialog<CsvImportResult>(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => CsvImportDialogWidget(file: file),
    );
  }

  @override
  State<CsvImportDialog> createState() => _CsvImportDialogState();
}

class _CsvImportDialogState extends State<CsvImportDialog> {
  @override
  Widget build(BuildContext context) => const SizedBox();
}

class CsvImportDialogWidget extends StatefulWidget {
  const CsvImportDialogWidget({super.key, required this.file});
  final File file;

  @override
  State<CsvImportDialogWidget> createState() => _CsvImportDialogWidgetState();
}

class _CsvImportDialogWidgetState extends State<CsvImportDialogWidget> {
  List<List<String>> _allRows = [];
  List<String> _headers = [];
  final Map<String, int> _columnMappings = {}; // Field name -> CSV column index
  bool _loading = true;
  String _error = '';

  static const _supportedFields = [
    'title',
    'price',
    'description',
    'category',
    'condition',
    'quantity',
    'location',
    'image_path',
  ];

  bool _deduplicate = false;

  @override
  void initState() {
    super.initState();
    _loadFile();
  }

  Future<void> _loadFile() async {
    try {
      String content = await widget.file.readAsString();
      if (content.startsWith('\uFEFF')) {
        content = content.substring(1); // Strip UTF-8 BOM
      }

      if (content.trim().isEmpty) {
        setState(() {
          _loading = false;
          _error = 'Selected file is empty.';
        });
        return;
      }

      final parsed = _parseFullCsv(content);
      if (parsed.isEmpty) {
        setState(() {
          _loading = false;
          _error = 'No data rows found in file.';
        });
        return;
      }

      // Check if first row is header
      final firstRow = parsed.first;
      final bool hasHeader = firstRow.any((col) {
        final lower = col.toLowerCase();
        return lower.contains('title') ||
            lower.contains('price') ||
            lower.contains('name') ||
            lower.contains('desc') ||
            lower.contains('cat') ||
            lower.contains('loc') ||
            lower.contains('photo') ||
            lower.contains('image');
      });

      List<List<String>> dataRows;
      if (hasHeader) {
        _headers = firstRow.map((h) => h.trim()).toList();
        dataRows = parsed.skip(1).toList();
      } else {
        _headers = List.generate(firstRow.length, (i) => 'Column ${i + 1}');
        dataRows = parsed;
      }

      // Auto-detect mappings with comprehensive fuzzy keyword matching
      for (int i = 0; i < _headers.length; i++) {
        final h = _headers[i].toLowerCase().replaceAll(
          RegExp(r'[^a-z0-9]'),
          '',
        );
        if (h.contains('title') ||
            h.contains('name') ||
            h.contains('product') ||
            h.contains('item') ||
            h.contains('headline') ||
            h.contains('label') ||
            h.contains('adtitle')) {
          _columnMappings.putIfAbsent('title', () => i);
        } else if (h.contains('price') ||
            h.contains('cost') ||
            h.contains('amount') ||
            h.contains('rate') ||
            h.contains('retail') ||
            h.contains('usd') ||
            h.contains('value')) {
          _columnMappings.putIfAbsent('price', () => i);
        } else if (h.contains('desc') ||
            h.contains('detail') ||
            h.contains('body') ||
            h.contains('about') ||
            h.contains('notes') ||
            h.contains('text') ||
            h.contains('info') ||
            h.contains('copy')) {
          _columnMappings.putIfAbsent('description', () => i);
        } else if (h.contains('cat') || h.contains('type') || h.contains('dept') || h.contains('classification')) {
          _columnMappings.putIfAbsent('category', () => i);
        } else if (h.contains('cond') || h.contains('quality') || h.contains('state') || h.contains('status')) {
          _columnMappings.putIfAbsent('condition', () => i);
        } else if (h.contains('loc') ||
            h.contains('city') ||
            h.contains('zip') ||
            h.contains('postal') ||
            h.contains('area') ||
            h.contains('market') ||
            h.contains('state') ||
            h.contains('town')) {
          _columnMappings.putIfAbsent('location', () => i);
        } else if (h.contains('img') ||
            h.contains('photo') ||
            h.contains('picture') ||
            h.contains('pic') ||
            h.contains('gallery') ||
            h.contains('media') ||
            h.contains('file') ||
            h.contains('folder')) {
          _columnMappings.putIfAbsent('image_path', () => i);
        }
      }

      // Ensure at least title defaults to first column if unmapped
      if (!_columnMappings.containsKey('title') && _headers.isNotEmpty) {
        _columnMappings['title'] = 0;
      }

      setState(() {
        _allRows = dataRows;
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _loading = false;
        _error = 'Failed to parse file: $e';
      });
    }
  }

  List<List<String>> _parseFullCsv(String content) {
    final rows = <List<String>>[];
    final currentRow = <String>[];
    final currentField = StringBuffer();
    bool inQuotes = false;

    for (int i = 0; i < content.length; i++) {
      final char = content[i];

      if (char == '"') {
        if (inQuotes && i + 1 < content.length && content[i + 1] == '"') {
          currentField.write('"');
          i++; // Skip escaped quote
        } else {
          inQuotes = !inQuotes;
        }
      } else if (char == ',' && !inQuotes) {
        currentRow.add(currentField.toString().trim());
        currentField.clear();
      } else if ((char == '\n' ||
              (char == '\r' &&
                  (i + 1 == content.length || content[i + 1] != '\n'))) &&
          !inQuotes) {
        currentRow.add(currentField.toString().trim());
        currentField.clear();
        if (currentRow.any((f) => f.isNotEmpty)) {
          rows.add(List.from(currentRow));
        }
        currentRow.clear();
      } else if (char == '\r' &&
          !inQuotes &&
          i + 1 < content.length &&
          content[i + 1] == '\n') {
        // CRLF newline
        currentRow.add(currentField.toString().trim());
        currentField.clear();
        if (currentRow.any((f) => f.isNotEmpty)) {
          rows.add(List.from(currentRow));
        }
        currentRow.clear();
        i++; // Skip \n
      } else {
        currentField.write(char);
      }
    }

    if (currentField.isNotEmpty || currentRow.isNotEmpty) {
      currentRow.add(currentField.toString().trim());
      if (currentRow.any((f) => f.isNotEmpty)) {
        rows.add(List.from(currentRow));
      }
    }

    return rows;
  }

  String _cleanPrice(String raw) => raw.replaceAll(RegExp(r'[^\d.]'), '');

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return AlertDialog(
      backgroundColor: isLight ? OmniSellerLightTokens.surface : AppColors.surfaceStrong,
      title: Row(
        children: [
          const Icon(Icons.table_view_rounded, color: OmniSellerBrand.orange, size: 24),
          const SizedBox(width: 10),
          Text(
            'CSV Listing Import & Column Mapping',
            style: TextStyle(
              fontWeight: FontWeight.w900,
              color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
            ),
          ),
          const SizedBox(width: 12),
          if (_columnMappings.isNotEmpty)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: AppColors.success.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(6),
                border: Border.all(color: AppColors.success.withValues(alpha: 0.3)),
              ),
              child: Text(
                'Auto-Mapped ${_columnMappings.length} Fields',
                style: const TextStyle(
                  color: AppColors.success,
                  fontWeight: FontWeight.w800,
                  fontSize: 11,
                ),
              ),
            ),
        ],
      ),
      content: SizedBox(
        width: 750,
        height: 520,
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : _error.isNotEmpty
            ? Center(
                child: Text(
                  _error,
                  style: const TextStyle(color: AppColors.danger),
                ),
              )
            : _buildContent(isLight),
      ),
      actions: [
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Checkbox(
              value: _deduplicate,
              activeColor: OmniSellerBrand.orange,
              onChanged: (v) => setState(() => _deduplicate = v ?? false),
            ),
            Text(
              'Deduplicate Titles',
              style: TextStyle(
                fontSize: 12,
                color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
              ),
            ),
          ],
        ),
        const Spacer(),
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancel'),
        ),
        if (_allRows.isNotEmpty && _error.isEmpty)
          FilledButton.icon(
            onPressed: _performImport,
            style: FilledButton.styleFrom(
              backgroundColor: OmniSellerBrand.orange,
              foregroundColor: Colors.white,
            ),
            icon: const Icon(Icons.file_download_done_rounded),
            label: const Text('Import Valid Listings'),
          ),
      ],
    );
  }

  Widget _buildContent(bool isLight) {
    int validCount = 0;
    int invalidCount = 0;
    final titleCol = _columnMappings['title'];

    for (final row in _allRows) {
      if (titleCol != null &&
          titleCol < row.length &&
          row[titleCol].trim().isNotEmpty) {
        validCount++;
      } else {
        invalidCount++;
      }
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Summary bar
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          decoration: BoxDecoration(
            color: isLight ? OmniSellerLightTokens.surfaceInset : AppColors.surface,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(
              color: isLight ? OmniSellerLightTokens.border : AppColors.border,
            ),
          ),
          child: Row(
            children: [
              Text(
                'Total Rows: ${_allRows.length}',
                style: TextStyle(
                  fontWeight: FontWeight.w700,
                  color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                ),
              ),
              const SizedBox(width: 16),
              Text(
                'Valid: $validCount',
                style: const TextStyle(
                  color: AppColors.success,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(width: 16),
              Text(
                'Invalid: $invalidCount',
                style: TextStyle(
                  color: invalidCount > 0
                      ? AppColors.warning
                      : (isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted),
                  fontWeight: FontWeight.w700,
                ),
              ),
              const Spacer(),
              Text(
                widget.file.path.split(Platform.pathSeparator).last,
                style: TextStyle(
                  color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                  fontSize: 11,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 14),

        // Mapping section
        Text(
          'Field Mapping',
          style: TextStyle(
            fontWeight: FontWeight.w800,
            fontSize: 13,
            color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 12,
          runSpacing: 10,
          children: [
            for (final field in _supportedFields)
              SizedBox(
                width: 165,
                child: DropdownButtonFormField<int?>(
                  isDense: true,
                  initialValue: _columnMappings[field],
                  decoration: InputDecoration(
                    labelText: field.toUpperCase(),
                    contentPadding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 8,
                    ),
                  ),
                  items: [
                    DropdownMenuItem<int?>(
                      value: null,
                      child: Text(
                        '— None —',
                        style: TextStyle(
                          color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                          fontSize: 11,
                        ),
                      ),
                    ),
                    for (int i = 0; i < _headers.length; i++)
                      DropdownMenuItem<int?>(
                        value: i,
                        child: Text(
                          '${_headers[i]} (Col ${i + 1})',
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 11,
                            color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                          ),
                        ),
                      ),
                  ],
                  onChanged: (idx) {
                    setState(() {
                      if (idx == null) {
                        _columnMappings.remove(field);
                      } else {
                        _columnMappings[field] = idx;
                      }
                    });
                  },
                ),
              ),
          ],
        ),
        const SizedBox(height: 14),

        // Preview Table
        Text(
          'Data Preview (First 5 Rows)',
          style: TextStyle(
            fontWeight: FontWeight.w800,
            fontSize: 13,
            color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
          ),
        ),
        const SizedBox(height: 6),
        Expanded(
          child: Container(
            decoration: BoxDecoration(
              color: isLight
                  ? OmniSellerLightTokens.surfaceInset
                  : AppColors.background.withValues(alpha: 0.5),
              borderRadius: BorderRadius.circular(10),
              border: Border.all(
                color: isLight ? OmniSellerLightTokens.border : AppColors.border,
              ),
            ),
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: SingleChildScrollView(
                child: DataTable(
                  headingRowHeight: 36,
                  dataRowMinHeight: 32,
                  dataRowMaxHeight: 40,
                  columns: [
                    DataColumn(
                      label: Text(
                        'Row #',
                        style: TextStyle(
                          fontWeight: FontWeight.w800,
                          fontSize: 11,
                          color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                        ),
                      ),
                    ),
                    for (int i = 0; i < _headers.length; i++)
                      DataColumn(
                        label: Text(
                          '${_headers[i]} (${_getFieldMappedTo(i)})',
                          style: const TextStyle(
                            fontWeight: FontWeight.w800,
                            fontSize: 11,
                            color: OmniSellerBrand.orange,
                          ),
                        ),
                      ),
                  ],
                  rows: [
                    for (
                      int r = 0;
                      r < (_allRows.length > 5 ? 5 : _allRows.length);
                      r++
                    )
                      DataRow(
                        cells: [
                          DataCell(
                            Text(
                              '${r + 1}',
                              style: TextStyle(
                                fontSize: 11,
                                color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                              ),
                            ),
                          ),
                          for (int c = 0; c < _headers.length; c++)
                            DataCell(
                              Text(
                                c < _allRows[r].length ? _allRows[r][c] : '',
                                style: TextStyle(
                                  fontSize: 11,
                                  color:
                                      c == _columnMappings['title'] &&
                                              (c >= _allRows[r].length ||
                                                  _allRows[r][c].trim().isEmpty)
                                          ? AppColors.danger
                                          : (isLight ? OmniSellerLightTokens.text : Colors.white),
                                ),
                              ),
                            ),
                        ],
                      ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }

  String _getFieldMappedTo(int colIndex) {
    for (final entry in _columnMappings.entries) {
      if (entry.value == colIndex) return entry.key;
    }
    return 'Ignored';
  }

  void _performImport() {
    final titleCol = _columnMappings['title'];
    if (titleCol == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please map a column to TITLE before importing.'),
        ),
      );
      return;
    }

    final priceCol = _columnMappings['price'];
    final descCol = _columnMappings['description'];
    final catCol = _columnMappings['category'];
    final condCol = _columnMappings['condition'];
    final locCol = _columnMappings['location'];
    final imgCol = _columnMappings['image_path'];

    final importedTitles = <String>[];
    final locations = <String>{};
    final validImages = <String>[];
    String? firstPrice;
    String? firstDesc;
    String? firstCat;
    String? firstCond;
    int validRows = 0;
    int invalidRows = 0;

    for (final row in _allRows) {
      if (titleCol >= row.length || row[titleCol].trim().isEmpty) {
        invalidRows++;
        continue;
      }
      validRows++;
      final title = row[titleCol].trim();
      importedTitles.add(title);

      if (priceCol != null &&
          priceCol < row.length &&
          firstPrice == null &&
          row[priceCol].trim().isNotEmpty) {
        firstPrice = _cleanPrice(row[priceCol].trim());
      }
      if (descCol != null &&
          descCol < row.length &&
          firstDesc == null &&
          row[descCol].trim().isNotEmpty) {
        firstDesc = row[descCol].trim();
      }
      if (catCol != null &&
          catCol < row.length &&
          firstCat == null &&
          row[catCol].trim().isNotEmpty) {
        firstCat = row[catCol].trim();
      }
      if (condCol != null &&
          condCol < row.length &&
          firstCond == null &&
          row[condCol].trim().isNotEmpty) {
        firstCond = row[condCol].trim();
      }
      if (locCol != null &&
          locCol < row.length &&
          row[locCol].trim().isNotEmpty) {
        locations.add(row[locCol].trim());
      }
      if (imgCol != null &&
          imgCol < row.length &&
          row[imgCol].trim().isNotEmpty) {
        final imgPath = row[imgCol].trim();
        if (imgPath.startsWith('http://') || imgPath.startsWith('https://')) {
          // Remote URLs are not imported automatically
        } else {
          final f = File(imgPath);
          if (f.existsSync() && !validImages.contains(imgPath)) {
            validImages.add(imgPath);
          }
        }
      }
    }

    final finalTitles = _deduplicate
        ? importedTitles.toSet().toList()
        : importedTitles;

    final result = CsvImportResult(
      importedTitles: finalTitles,
      price: firstPrice,
      description: firstDesc,
      category: firstCat,
      condition: firstCond,
      locations: locations.toList(),
      images: validImages,
      validRows: validRows,
      invalidRows: invalidRows,
    );

    Navigator.of(context).pop(result);
  }
}
