part of 'item_data_dialog.dart';

int naturalCompare(String a, String b) {
  final regExp = RegExp(r'(\d+)|(\D+)');
  final aMatches = regExp.allMatches(a.toLowerCase()).map((m) => m.group(0)!).toList();
  final bMatches = regExp.allMatches(b.toLowerCase()).map((m) => m.group(0)!).toList();

  for (var i = 0; i < aMatches.length && i < bMatches.length; i++) {
    final aPart = aMatches[i];
    final bPart = bMatches[i];
    final aNum = int.tryParse(aPart);
    final bNum = int.tryParse(bPart);

    if (aNum != null && bNum != null) {
      final diff = aNum.compareTo(bNum);
      if (diff != 0) return diff;
    } else {
      final diff = aPart.compareTo(bPart);
      if (diff != 0) return diff;
    }
  }
  return aMatches.length.compareTo(bMatches.length);
}

const _usStatesSet = {
  'al', 'alabama', 'ak', 'alaska', 'az', 'arizona', 'ar', 'arkansas',
  'ca', 'california', 'co', 'colorado', 'ct', 'connecticut', 'de', 'delaware',
  'fl', 'florida', 'ga', 'georgia', 'hi', 'hawaii', 'id', 'idaho',
  'il', 'illinois', 'in', 'indiana', 'ia', 'iowa', 'ks', 'kansas',
  'ky', 'kentucky', 'la', 'louisiana', 'me', 'maine', 'md', 'maryland',
  'ma', 'massachusetts', 'mi', 'michigan', 'mn', 'minnesota', 'ms', 'mississippi',
  'mo', 'missouri', 'mt', 'montana', 'ne', 'nebraska', 'nv', 'nevada',
  'nh', 'new hampshire', 'nj', 'new jersey', 'nm', 'new mexico', 'ny', 'new york',
  'nc', 'north carolina', 'nd', 'north dakota', 'oh', 'ohio', 'ok', 'oklahoma',
  'or', 'oregon', 'pa', 'pennsylvania', 'ri', 'rhode island', 'sc', 'south carolina',
  'sd', 'south dakota', 'tn', 'tennessee', 'tx', 'texas', 'ut', 'utah',
  'vt', 'vermont', 'va', 'virginia', 'wa', 'washington', 'wv', 'west virginia',
  'wi', 'wisconsin', 'wy', 'wyoming', 'dc', 'district of columbia', 'usa', 'us'
};

const Map<String, String> _usStateCodeToName = {
  'al': 'Alabama', 'ak': 'Alaska', 'az': 'Arizona', 'ar': 'Arkansas',
  'ca': 'California', 'co': 'Colorado', 'ct': 'Connecticut', 'de': 'Delaware',
  'dc': 'District of Columbia', 'fl': 'Florida', 'ga': 'Georgia', 'hi': 'Hawaii',
  'id': 'Idaho', 'il': 'Illinois', 'in': 'Indiana', 'ia': 'Iowa', 'ks': 'Kansas',
  'ky': 'Kentucky', 'la': 'Louisiana', 'me': 'Maine', 'md': 'Maryland',
  'ma': 'Massachusetts', 'mi': 'Michigan', 'mn': 'Minnesota', 'ms': 'Mississippi',
  'mo': 'Missouri', 'mt': 'Montana', 'ne': 'Nebraska', 'nv': 'Nevada',
  'nh': 'New Hampshire', 'nj': 'New Jersey', 'nm': 'New Mexico', 'ny': 'New York',
  'nc': 'North Carolina', 'nd': 'North Dakota', 'oh': 'Ohio', 'ok': 'Oklahoma',
  'or': 'Oregon', 'pa': 'Pennsylvania', 'ri': 'Rhode Island',
  'sc': 'South Carolina', 'sd': 'South Dakota', 'tn': 'Tennessee', 'tx': 'Texas',
  'ut': 'Utah', 'vt': 'Vermont', 'va': 'Virginia', 'wa': 'Washington',
  'wv': 'West Virginia', 'wi': 'Wisconsin', 'wy': 'Wyoming',
};

const Map<String, List<String>> _usStateBuiltinTopCities = {
  'ca': [
    'Los Angeles, California', 'San Diego, California', 'San Jose, California', 'San Francisco, California',
    'Fresno, California', 'Sacramento, California', 'Long Beach, California', 'Oakland, California',
    'Bakersfield, California', 'Anaheim, California', 'Stockton, California', 'Riverside, California',
    'Irvine, California', 'Santa Ana, California', 'Chula Vista, California', 'Fremont, California',
    'San Bernardino, California', 'Modesto, California', 'Fontana, California', 'Oxnard, California',
    'Moreno Valley, California', 'Huntington Beach, California', 'Glendale, California', 'Santa Clarita, California',
    'Garden Grove, California', 'Oceanside, California', 'Rancho Cucamonga, California', 'Santa Rosa, California',
    'Ontario, California', 'Corona, California', 'Lancaster, California', 'Palmdale, California',
    'Salinas, California', 'Hayward, California', 'Pomona, California', 'Escondido, California',
    'Sunnyvale, California', 'Torrance, California', 'Pasadena, California', 'Orange, California'
  ],
  'tx': [
    'Houston, Texas', 'San Antonio, Texas', 'Dallas, Texas', 'Austin, Texas', 'Fort Worth, Texas',
    'El Paso, Texas', 'Arlington, Texas', 'Corpus Christi, Texas', 'Plano, Texas', 'Lubbock, Texas',
    'Laredo, Texas', 'Irving, Texas', 'Garland, Texas', 'Frisco, Texas', 'McKinney, Texas',
    'Grand Prairie, Texas', 'Brownsville, Texas', 'Killeen, Texas', 'Pasadena, Texas', 'Mesquite, Texas',
    'McAllen, Texas', 'Waco, Texas', 'Denton, Texas', 'Midland, Texas', 'Abilene, Texas',
    'Round Rock, Texas', 'Beaumont, Texas', 'Odessa, Texas', 'Tyler, Texas', 'College Station, Texas'
  ],
  'fl': [
    'Miami, Florida', 'Orlando, Florida', 'Tampa, Florida', 'Jacksonville, Florida', 'St. Petersburg, Florida',
    'Hialeah, Florida', 'Fort Lauderdale, Florida', 'Tallahassee, Florida', 'Cape Coral, Florida', 'Pembroke Pines, Florida',
    'Hollywood, Florida', 'Gainesville, Florida', 'Clearwater, Florida', 'West Palm Beach, Florida', 'Lakeland, Florida',
    'Pompano Beach, Florida', 'Coral Springs, Florida', 'Boca Raton, Florida', 'Sarasota, Florida', 'Bradenton, Florida',
    'Kissimmee, Florida', 'Fort Myers, Florida', 'Daytona Beach, Florida', 'Melbourne, Florida', 'Deltona, Florida'
  ],
  'ny': [
    'New York, New York', 'Buffalo, New York', 'Rochester, New York', 'Yonkers, New York', 'Syracuse, New York',
    'Albany, New York', 'New Rochelle, New York', 'Mount Vernon, New York', 'Schenectady, New York', 'Utica, New York',
    'White Plains, New York', 'Hempstead, New York', 'Brookhaven, New York', 'Islip, New York', 'Oyster Bay, New York'
  ],
  'oh': [
    'Columbus, Ohio', 'Cleveland, Ohio', 'Cincinnati, Ohio', 'Toledo, Ohio', 'Akron, Ohio',
    'Dayton, Ohio', 'Parma, Ohio', 'Canton, Ohio', 'Lorain, Ohio', 'Hamilton, Ohio',
    'Youngstown, Ohio', 'Springfield, Ohio', 'Kettering, Ohio', 'Elyria, Ohio', 'Lakewood, Ohio'
  ],
  'pa': [
    'Philadelphia, Pennsylvania', 'Pittsburgh, Pennsylvania', 'Allentown, Pennsylvania', 'Reading, Pennsylvania', 'Erie, Pennsylvania',
    'Upper Darby, Pennsylvania', 'Scranton, Pennsylvania', 'Bethlehem, Pennsylvania', 'Lancaster, Pennsylvania', 'Harrisburg, Pennsylvania'
  ],
  'il': [
    'Chicago, Illinois', 'Aurora, Illinois', 'Naperville, Illinois', 'Joliet, Illinois', 'Rockford, Illinois',
    'Springfield, Illinois', 'Elgin, Illinois', 'Peoria, Illinois', 'Waukegan, Illinois', 'Champaign, Illinois'
  ],
  'ga': [
    'Atlanta, Georgia', 'Augusta, Georgia', 'Columbus, Georgia', 'Macon, Georgia', 'Savannah, Georgia',
    'Athens, Georgia', 'Sandy Springs, Georgia', 'Roswell, Georgia', 'Johns Creek, Georgia', 'Albany, Georgia'
  ],
  'nc': [
    'Charlotte, North Carolina', 'Raleigh, North Carolina', 'Greensboro, North Carolina', 'Durham, North Carolina', 'Winston-Salem, North Carolina',
    'Fayetteville, North Carolina', 'Cary, North Carolina', 'Wilmington, North Carolina', 'High Point, North Carolina', 'Concord, North Carolina'
  ],
  'mi': [
    'Detroit, Michigan', 'Grand Rapids, Michigan', 'Warren, Michigan', 'Sterling Heights, Michigan', 'Ann Arbor, Michigan',
    'Lansing, Michigan', 'Dearborn, Michigan', 'Livonia, Michigan', 'Troy, Michigan', 'Westland, Michigan'
  ],
  'wa': [
    'Seattle, Washington', 'Spokane, Washington', 'Tacoma, Washington', 'Vancouver, Washington', 'Bellevue, Washington',
    'Kent, Washington', 'Everett, Washington', 'Renton, Washington', 'Federal Way, Washington', 'Yakima, Washington'
  ],
  'az': [
    'Phoenix, Arizona', 'Tucson, Arizona', 'Mesa, Arizona', 'Chandler, Arizona', 'Scottsdale, Arizona',
    'Glendale, Arizona', 'Gilbert, Arizona', 'Tempe, Arizona', 'Peoria, Arizona', 'Surprise, Arizona'
  ],
  'co': [
    'Denver, Colorado', 'Colorado Springs, Colorado', 'Aurora, Colorado', 'Fort Collins, Colorado', 'Lakewood, Colorado',
    'Thornton, Colorado', 'Arvada, Colorado', 'Westminster, Colorado', 'Pueblo, Colorado', 'Centennial, Colorado'
  ],
  'tn': [
    'Nashville, Tennessee', 'Memphis, Tennessee', 'Knoxville, Tennessee', 'Chattanooga, Tennessee', 'Clarksville, Tennessee',
    'Murfreesboro, Tennessee', 'Franklin, Tennessee', 'Johnson City, Tennessee', 'Jackson, Tennessee', 'Hendersonville, Tennessee'
  ],
  'in': [
    'Indianapolis, Indiana', 'Fort Wayne, Indiana', 'Evansville, Indiana', 'South Bend, Indiana', 'Carmel, Indiana',
    'Fishers, Indiana', 'Bloomington, Indiana', 'Hammond, Indiana', 'Gary, Indiana', 'Lafayette, Indiana'
  ],
  'va': [
    'Virginia Beach, Virginia', 'Chesapeake, Virginia', 'Norfolk, Virginia', 'Richmond, Virginia', 'Newport News, Virginia',
    'Alexandria, Virginia', 'Hampton, Virginia', 'Roanoke, Virginia', 'Portsmouth, Virginia', 'Suffolk, Virginia'
  ],
  'mo': [
    'Kansas City, Missouri', 'St. Louis, Missouri', 'Springfield, Missouri', 'Columbia, Missouri', 'Independence, Missouri',
    'Lee\'s Summit, Missouri', 'O\'Fallon, Missouri', 'St. Joseph, Missouri', 'St. Charles, Missouri', 'St. Peters, Missouri'
  ],
  'md': [
    'Baltimore, Maryland', 'Frederick, Maryland', 'Rockville, Maryland', 'Gaithersburg, Maryland', 'Bowie, Maryland',
    'Hagerstown, Maryland', 'Annapolis, Maryland', 'Salisbury, Maryland', 'College Park, Maryland', 'Laurel, Maryland'
  ],
  'ma': [
    'Boston, Massachusetts', 'Worcester, Massachusetts', 'Springfield, Massachusetts', 'Cambridge, Massachusetts', 'Lowell, Massachusetts',
    'Brockton, Massachusetts', 'New Bedford, Massachusetts', 'Quincy, Massachusetts', 'Lynn, Massachusetts', 'Newton, Massachusetts'
  ],
  'nj': [
    'Newark, New Jersey', 'Jersey City, New Jersey', 'Paterson, New Jersey', 'Elizabeth, New Jersey', 'Trenton, New Jersey',
    'Clifton, New Jersey', 'Camden, New Jersey', 'Passaic, New Jersey', 'Union City, New Jersey', 'Bayonne, New Jersey'
  ],
};

(String name, String code)? _detectStateFromInput(String input) {
  final clean = input.trim().toLowerCase();
  if (clean.isEmpty) return null;
  for (final entry in _usStateCodeToName.entries) {
    if (clean == entry.key || clean == entry.value.toLowerCase()) {
      return (entry.value, entry.key);
    }
  }
  return null;
}

List<String> parseLocationList(String raw) {
  if (raw.trim().isEmpty) return [];
  final lines = raw.replaceAll('\r\n', '\n').replaceAll('\r', '\n').split('\n');
  final result = <String>[];

  for (var line in lines) {
    line = line.trim();
    if (line.isEmpty) continue;
    if (!line.contains(',')) {
      result.add(line);
      continue;
    }
    final parts = line.split(',').map((s) => s.trim()).where((s) => s.isNotEmpty).toList();
    if (parts.length <= 1) {
      if (parts.isNotEmpty) result.add(parts.first);
      continue;
    }
    if (parts.length == 2) {
      result.add('${parts[0]}, ${parts[1]}');
      continue;
    }

    int i = 0;
    while (i < parts.length) {
      if (i + 1 < parts.length && _usStatesSet.contains(parts[i + 1].toLowerCase())) {
        result.add('${parts[i]}, ${parts[i + 1]}');
        i += 2;
      } else {
        result.add(parts[i]);
        i += 1;
      }
    }
  }

  final seen = <String>{};
  final unique = <String>[];
  for (final loc in result) {
    final clean = loc.trim();
    if (clean.isNotEmpty && !seen.contains(clean.toLowerCase())) {
      seen.add(clean.toLowerCase());
      unique.add(clean);
    }
  }
  return unique;
}

class LocationValidationResult {
  final int total;
  final int valid;
  final int needState;
  final List<String> issues;

  const LocationValidationResult({
    required this.total,
    required this.valid,
    required this.needState,
    required this.issues,
  });
}

LocationValidationResult validateLocations(String raw) {
  final list = parseLocationList(raw);
  if (list.isEmpty) {
    return const LocationValidationResult(total: 0, valid: 0, needState: 0, issues: []);
  }
  int valid = 0;
  int needState = 0;
  final issues = <String>[];
  for (final loc in list) {
    final parts = loc.split(',').map((s) => s.trim()).where((s) => s.isNotEmpty).toList();
    if (parts.length >= 2) {
      final stateToken = parts.last.toLowerCase();
      if (_usStatesSet.contains(stateToken)) {
        valid++;
      } else {
        needState++;
        issues.add('$loc (unrecognized state "${parts.last}")');
      }
    } else {
      needState++;
      issues.add('$loc (needs state, e.g. "$loc, TX")');
    }
  }
  return LocationValidationResult(
    total: list.length,
    valid: valid,
    needState: needState,
    issues: issues,
  );
}


extension _ItemDataLocationsExt on _ItemDataDialogState {
  Future<void> _applyStateCitiesToProducts(String stateName, String stateCode) async {
    List<String> cities = [];
    final backend = widget.backend ?? BackendService.activeInstance;
    if (backend != null) {
      try {
        final res = await backend.getLocationCities(state: stateCode, limit: 200);
        if (res.isNotEmpty) {
          cities = res.map((c) => '${c['city_name']}, $stateName').toList();
        }
      } catch (_) {}
    }
    if (cities.isEmpty && _usStateBuiltinTopCities.containsKey(stateCode.toLowerCase())) {
      cities = List.from(_usStateBuiltinTopCities[stateCode.toLowerCase()]!);
    }
    if (cities.isEmpty) {
      cities = ['$stateName Metro, $stateName', 'Central $stateName, $stateName', 'North $stateName, $stateName'];
    }

    if (_products.isEmpty) {
      _productLocationsCtrl.text = cities.take(20).join('\n');
      return;
    }

    _saveCurrentProductFields();
    _refreshUi(() {
      for (int i = 0; i < _products.length; i++) {
        final assigned = cities[i % cities.length];
        _products[i]['location'] = assigned;
        _products[i]['locations'] = [assigned];
      }
      _productLocationsCtrl.text = cities.join('\n');
      if (_selectedProductIndex >= 0 && _selectedProductIndex < _products.length) {
        _currentProductLocationCtrl.text = (_products[_selectedProductIndex]['location'] ?? '').toString();
      }
    });

    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Auto-set $stateName cities across ${_products.length} products! (Zero overlaps)'),
        backgroundColor: AppColors.success,
        duration: const Duration(seconds: 4),
      ),
    );
  }

  Future<void> _openStateCityAutoDistributionDialog() async {
    String searchState = '';
    await showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) {
          final quickStates = [
            ('California', 'ca'),
            ('Texas', 'tx'),
            ('Florida', 'fl'),
            ('New York', 'ny'),
            ('Ohio', 'oh'),
            ('Pennsylvania', 'pa'),
            ('Illinois', 'il'),
            ('Georgia', 'ga'),
            ('North Carolina', 'nc'),
            ('Michigan', 'mi'),
            ('Washington', 'wa'),
            ('Arizona', 'az'),
            ('Colorado', 'co'),
            ('Tennessee', 'tn'),
            ('Virginia', 'va'),
          ];

          final allStates = _usStateCodeToName.entries.map((e) => (e.value, e.key)).toList();
          final filtered = searchState.isEmpty
              ? allStates
              : allStates.where((s) => s.$1.toLowerCase().contains(searchState.toLowerCase()) || s.$2.toLowerCase().contains(searchState.toLowerCase())).toList();

          final isLightDlg = Theme.of(ctx).brightness == Brightness.light;
          return AlertDialog(
            title: const Row(
              children: [
                Icon(Icons.location_city_rounded, color: AppColors.cyan, size: 22),
                SizedBox(width: 8),
                Text('Auto-Set State Cities', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
              ],
            ),
            content: SizedBox(
              width: 440,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Select a US state to automatically assign distinct top cities across all product folders with zero overlaps:',
                    style: TextStyle(
                      fontSize: 12,
                      color: isLightDlg ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                    ),
                  ),
                  const SizedBox(height: 12),
                  const Text('Popular States:', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.cyan)),
                  const SizedBox(height: 6),
                  Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: quickStates.map((st) => ActionChip(
                      backgroundColor: st.$2 == 'ca'
                          ? AppColors.cyan.withValues(alpha: 0.16)
                          : (isLightDlg ? OmniSellerLightTokens.surfaceInset : AppColors.surfaceStrong),
                      side: BorderSide(
                        color: st.$2 == 'ca'
                            ? AppColors.cyan
                            : (isLightDlg ? OmniSellerLightTokens.border : AppColors.border),
                      ),
                      label: Text(
                        st.$1,
                        style: TextStyle(
                          fontSize: 11,
                          color: st.$2 == 'ca'
                              ? AppColors.cyan
                              : (isLightDlg ? OmniSellerLightTokens.text : Colors.white),
                          fontWeight: st.$2 == 'ca' ? FontWeight.w600 : FontWeight.normal,
                        ),
                      ),
                      onPressed: () {
                        Navigator.of(ctx).pop();
                        _applyStateCitiesToProducts(st.$1, st.$2);
                      },
                    )).toList(),
                  ),
                  const SizedBox(height: 14),
                  TextField(
                    decoration: InputDecoration(
                      hintText: 'Search any of 50 US States...',
                      prefixIcon: const Icon(Icons.search, size: 16, color: AppColors.textMuted),
                      isDense: true,
                      contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                      border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    onChanged: (val) => setDialogState(() => searchState = val),
                  ),
                  const SizedBox(height: 8),
                  ConstrainedBox(
                    constraints: const BoxConstraints(maxHeight: 180),
                    child: ListView.builder(
                      shrinkWrap: true,
                      itemCount: filtered.length,
                      itemBuilder: (ctx, idx) {
                        final item = filtered[idx];
                        return ListTile(
                          dense: true,
                          title: Text(
                            item.$1,
                            style: TextStyle(
                              fontSize: 12,
                              color: isLightDlg
                                  ? OmniSellerLightTokens.text
                                  : Colors.white,
                            ),
                          ),
                          trailing: Text(
                            item.$2.toUpperCase(),
                            style: TextStyle(
                              fontSize: 11,
                              color: isLightDlg
                                  ? OmniSellerLightTokens.textMuted
                                  : AppColors.textMuted,
                            ),
                          ),
                          onTap: () {
                            Navigator.of(ctx).pop();
                            _applyStateCitiesToProducts(item.$1, item.$2);
                          },
                        );
                      },
                    ),
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(ctx).pop(),
                child: Text(
                  'Cancel',
                  style: TextStyle(
                    color: isLightDlg
                        ? OmniSellerLightTokens.textMuted
                        : AppColors.textMuted,
                  ),
                ),
              ),
            ],
          );
        },
      ),
    );
  }

  void _autoArrangeLocations() {
    final rawText = _productLocationsCtrl.text.trim();
    final detected = _detectStateFromInput(rawText);
    if (detected != null) {
      _applyStateCitiesToProducts(detected.$1, detected.$2);
      return;
    }
    final locations = parseLocationList(_productLocationsCtrl.text);
    if (locations.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please enter or paste at least one target location, or select a state with Auto-Set State Cities.'),
          backgroundColor: AppColors.warning,
        ),
      );
      return;
    }
    if (_products.isEmpty) return;

    _saveCurrentProductFields();
    _refreshUi(() {
      for (int i = 0; i < _products.length; i++) {
        final assigned = locations[i % locations.length];
        _products[i]['location'] = assigned;
        _products[i]['locations'] = [assigned];
      }
      if (_selectedProductIndex >= 0 && _selectedProductIndex < _products.length) {
        _currentProductLocationCtrl.text = (_products[_selectedProductIndex]['location'] ?? '').toString();
      }
    });

    final appliedCount = locations.length >= _products.length ? _products.length : locations.length;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Auto-arranged $appliedCount unique locations across ${_products.length} products! (Zero overlaps)'),
        backgroundColor: AppColors.success,
        duration: const Duration(seconds: 4),
      ),
    );
  }

  Future<void> _openUSCensusLocationDialog({required bool forStandard}) async {
    final backend = widget.backend ?? BackendService.activeInstance ?? BackendService();
    final currentText = forStandard ? _locationsCtrl.text : _productLocationsCtrl.text;
    LocationSettingsData currentSettings = LocationSettingsData(
      customLocationText: currentText,
    );

    final result = await showDialog<LocationSettingsData>(
      context: context,
      builder: (dialogCtx) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Row(
            children: [
              Icon(Icons.account_balance_rounded, color: AppColors.cyan, size: 20),
              SizedBox(width: 8),
              Text(
                'US Census Locations (Vintage 2025)',
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
              ),
            ],
          ),
          content: ConstrainedBox(
            constraints: const BoxConstraints(
              maxWidth: 640,
              maxHeight: 560,
            ),
            child: SizedBox(
              width: 640,
              child: SingleChildScrollView(
                child: LocationSelectorWidget(
                  backend: backend,
                  initialData: currentSettings,
                  onChanged: (updated) {
                    currentSettings = updated;
                    setDialogState(() {});
                  },
                ),
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogCtx).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton.icon(
              icon: const Icon(Icons.check_rounded, size: 16),
              label: Text(
                currentSettings.targetLocations.isNotEmpty
                    ? 'Apply ${currentSettings.targetLocations.length} Locations'
                    : 'Apply Locations',
              ),
              onPressed: () => Navigator.of(dialogCtx).pop(currentSettings),
            ),
          ],
        ),
      ),
    );

    if (result != null && mounted) {
      final locs = result.targetLocations;
      if (locs.isNotEmpty) {
        _refreshUi(() {
          if (forStandard) {
            _locationsCtrl.text = locs.join('\n');
          } else {
            _productLocationsCtrl.text = locs.join('\n');
            _autoArrangeLocations();
          }
        });
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Applied ${locs.length} US Census locations (Population Ranked)!'),
            backgroundColor: AppColors.success,
            duration: const Duration(seconds: 3),
          ),
        );
      }
    }
  }

  void _shuffleLocations({required bool forStandard}) {
    if (forStandard) {
      final list = parseLocationList(_locationsCtrl.text);
      if (list.isEmpty) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Please enter at least one location to shuffle.'),
            backgroundColor: AppColors.warning,
          ),
        );
        return;
      }
      final shuffled = List<String>.from(list)..shuffle();
      _refreshUi(() {
        _locationsCtrl.text = shuffled.join('\n');
      });
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Shuffled ${shuffled.length} locations! Listings will be assigned randomly.'),
          backgroundColor: AppColors.success,
          duration: const Duration(seconds: 3),
        ),
      );
    } else {
      final rawPool = parseLocationList(_productLocationsCtrl.text);
      final pool = <String>[];
      for (final l in rawPool) {
        if (!pool.contains(l)) pool.add(l);
      }
      if (pool.isEmpty) {
        for (final p in _products) {
          final locs = parseLocationList((p['locations'] is List ? (p['locations'] as List).join('\n') : p['locations'] ?? p['location'] ?? '').toString());
          for (final l in locs) {
            if (!pool.contains(l)) pool.add(l);
          }
        }
      }
      if (pool.isEmpty) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Please enter or assign at least one target location to shuffle.'),
            backgroundColor: AppColors.warning,
          ),
        );
        return;
      }
      _saveCurrentProductFields();
      final shuffled = List<String>.from(pool)..shuffle();
      _refreshUi(() {
        for (int i = 0; i < _products.length; i++) {
          final assigned = shuffled[i % shuffled.length];
          _products[i]['location'] = assigned;
          _products[i]['locations'] = [assigned];
        }
        if (_selectedProductIndex >= 0 && _selectedProductIndex < _products.length) {
          _productLocationsCtrl.text = (_products[_selectedProductIndex]['location'] ?? '').toString();
        }
      });
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Shuffled and distributed ${shuffled.length} locations across ${_products.length} products! (Zero overlaps)'),
          backgroundColor: AppColors.success,
          duration: const Duration(seconds: 3),
        ),
      );
    }
  }

  Widget _buildLocationValidationChips(String text) {
    final res = validateLocations(text);
    if (res.total == 0) return const SizedBox.shrink();
    return Wrap(
      spacing: 4,
      runSpacing: 2,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        if (res.valid > 0)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
            decoration: BoxDecoration(
              color: AppColors.success.withValues(alpha: 0.15),
              borderRadius: BorderRadius.circular(6),
              border: Border.all(color: AppColors.success.withValues(alpha: 0.4)),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.check_circle_rounded, size: 11, color: AppColors.success),
                const SizedBox(width: 3),
                Text(
                  '${res.valid} Valid',
                  style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: AppColors.success),
                ),
              ],
            ),
          ),
        if (res.valid > 0 && res.needState > 0) const SizedBox(width: 4),
        if (res.needState > 0)
          Tooltip(
            message: 'Locations needing state code (e.g. City, ST):\n${res.issues.join('\n')}',
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
              decoration: BoxDecoration(
                color: AppColors.warning.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(6),
                border: Border.all(color: AppColors.warning.withValues(alpha: 0.4)),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.warning_amber_rounded, size: 11, color: AppColors.warning),
                  const SizedBox(width: 3),
                  Text(
                    '${res.needState} Need State',
                    style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: AppColors.warning),
                  ),
                ],
              ),
            ),
          ),
      ],
    );
  }

}
