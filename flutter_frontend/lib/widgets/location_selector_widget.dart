import 'dart:async';
import 'package:flutter/material.dart';
import '../services/backend_service.dart';

const Map<String, String> _usStateCodeToFullName = {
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

String normalizeLocationString(String input) {
  final clean = input.trim();
  if (clean.isEmpty) return '';
  final parts = clean.split(',').map((p) => p.trim()).where((p) => p.isNotEmpty).toList();
  if (parts.length == 1) {
    final lower = parts[0].toLowerCase();
    if (_usStateCodeToFullName.containsKey(lower)) {
      return _usStateCodeToFullName[lower]!;
    }
    return clean;
  }
  if (parts.length == 2) {
    final stLower = parts[1].toLowerCase();
    if (_usStateCodeToFullName.containsKey(stLower)) {
      return '${parts[0]}, ${_usStateCodeToFullName[stLower]!}';
    }
  }
  return clean;
}

class LocationSettingsData {
  final String locationMode; // 'STRUCTURED' | 'CUSTOM'
  final String countryId; // 'US'
  final String stateId; // e.g. 'TX'
  final String stateName; // e.g. 'Texas'
  final String cityTargetingMode; // 'AUTOMATIC' | 'MANUAL'
  final List<String> selectedCityIds;
  final String customLocationText;
  final List<String> targetLocations;

  const LocationSettingsData({
    this.locationMode = 'STRUCTURED',
    this.countryId = 'US',
    this.stateId = 'TX',
    this.stateName = 'Texas',
    this.cityTargetingMode = 'AUTOMATIC',
    this.selectedCityIds = const [],
    this.customLocationText = '',
    this.targetLocations = const [],
  });

  LocationSettingsData copyWith({
    String? locationMode,
    String? countryId,
    String? stateId,
    String? stateName,
    String? cityTargetingMode,
    List<String>? selectedCityIds,
    String? customLocationText,
    List<String>? targetLocations,
  }) {
    return LocationSettingsData(
      locationMode: locationMode ?? this.locationMode,
      countryId: countryId ?? this.countryId,
      stateId: stateId ?? this.stateId,
      stateName: stateName ?? this.stateName,
      cityTargetingMode: cityTargetingMode ?? this.cityTargetingMode,
      selectedCityIds: selectedCityIds ?? this.selectedCityIds,
      customLocationText: customLocationText ?? this.customLocationText,
      targetLocations: targetLocations ?? this.targetLocations,
    );
  }

  factory LocationSettingsData.fromJson(Map<String, dynamic> json) {
    return LocationSettingsData(
      locationMode: json['location_mode']?.toString() ?? 'STRUCTURED',
      countryId: json['country_id']?.toString() ?? 'US',
      stateId: json['state_id']?.toString() ?? json['state_code']?.toString() ?? 'TX',
      stateName: json['state_name']?.toString() ?? 'Texas',
      cityTargetingMode: json['city_targeting_mode']?.toString() ?? 'AUTOMATIC',
      selectedCityIds: (json['selected_city_ids'] as List? ?? [])
          .map((e) => e.toString())
          .toList(),
      customLocationText: json['custom_location_text']?.toString() ?? '',
      targetLocations: (json['target_locations'] as List? ?? [])
          .map((e) => e.toString())
          .toList(),
    );
  }

  Map<String, dynamic> toJson() => {
    'location_mode': locationMode,
    'country_id': countryId,
    'state_id': stateId,
    'state_code': stateId,
    'state_name': stateName,
    'city_targeting_mode': cityTargetingMode,
    'selected_city_ids': selectedCityIds,
    'custom_location_text': customLocationText,
    'target_locations': targetLocations,
  };
}

class LocationSelectorWidget extends StatefulWidget {
  const LocationSelectorWidget({
    super.key,
    required this.backend,
    this.initialData,
    required this.onChanged,
    this.showPreflightCard = true,
    this.compact = false,
  });

  final BackendClient backend;
  final LocationSettingsData? initialData;
  final ValueChanged<LocationSettingsData> onChanged;
  final bool showPreflightCard;
  final bool compact;

  @override
  State<LocationSelectorWidget> createState() => _LocationSelectorWidgetState();
}

class _LocationSelectorWidgetState extends State<LocationSelectorWidget> {
  late String _locationMode;
  late String _selectedStateCode;
  late String _selectedStateName;
  late String _cityTargetingMode;
  late Set<String> _selectedCityIds;
  late TextEditingController _customLocCtrl;
  late TextEditingController _searchCtrl;

  List<Map<String, dynamic>> _states = [];
  List<Map<String, dynamic>> _allCitiesForState = [];
  List<Map<String, dynamic>> _filteredCities = [];
  Map<String, dynamic>? _preflight;

  bool _loadingStates = false;
  bool _loadingCities = false;
  Timer? _searchDebounce;

  @override
  void initState() {
    super.initState();
    final init = widget.initialData ?? const LocationSettingsData();
    _locationMode = init.locationMode;
    _selectedStateCode = init.stateId.isNotEmpty ? init.stateId : 'TX';
    _selectedStateName = init.stateName.isNotEmpty ? init.stateName : 'Texas';
    _cityTargetingMode = init.cityTargetingMode;
    _selectedCityIds = Set<String>.from(init.selectedCityIds);
    _customLocCtrl = TextEditingController(text: init.customLocationText);
    _searchCtrl = TextEditingController();

    _loadStates();
  }

  @override
  void dispose() {
    _searchDebounce?.cancel();
    _customLocCtrl.dispose();
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadStates() async {
    setState(() => _loadingStates = true);
    try {
      final states = await widget.backend.getLocationStates(country: 'US');
      if (mounted) {
        states.sort((a, b) {
          final na = (a['state_name'] as String? ?? '').toLowerCase();
          final nb = (b['state_name'] as String? ?? '').toLowerCase();
          return na.compareTo(nb);
        });

        setState(() {
          _states = states;
          _loadingStates = false;
          if (!_states.any((s) => s['state_code'] == _selectedStateCode)) {
            if (_states.isNotEmpty) {
              final defaultMatch = _states.firstWhere(
                (s) => s['state_code'] == 'TX',
                orElse: () => _states.first,
              );
              _selectedStateCode = defaultMatch['state_code'] as String? ?? 'TX';
              _selectedStateName = defaultMatch['state_name'] as String? ?? 'Texas';
            }
          } else {
            final matched = _states.firstWhere((s) => s['state_code'] == _selectedStateCode);
            _selectedStateName = matched['state_name'] as String? ?? _selectedStateName;
          }
        });
        await _loadCitiesForState(_selectedStateCode);
      }
    } catch (_) {
      if (mounted) setState(() => _loadingStates = false);
    }
  }

  Future<void> _loadCitiesForState(String stateCode) async {
    setState(() => _loadingCities = true);
    try {
      final cities = await widget.backend.getLocationCities(state: stateCode, limit: 2000);
      if (mounted) {
        setState(() {
          _allCitiesForState = cities;
          _applySearchFilter();
          _loadingCities = false;
        });
        _updatePreflight();
      }
    } catch (_) {
      if (mounted) setState(() => _loadingCities = false);
    }
  }

  void _applySearchFilter() {
    final query = _searchCtrl.text.trim().toLowerCase();
    if (query.isEmpty) {
      _filteredCities = List.from(_allCitiesForState);
    } else {
      _filteredCities = _allCitiesForState.where((c) {
        final name = (c['city_name'] as String? ?? '').toLowerCase();
        final norm = (c['normalized_name'] as String? ?? '').toLowerCase();
        return name.contains(query) || norm.contains(query);
      }).toList();
    }
  }

  void _onSearchChanged(String val) {
    _searchDebounce?.cancel();
    _searchDebounce = Timer(const Duration(milliseconds: 150), () {
      if (mounted) {
        setState(() => _applySearchFilter());
      }
    });
  }

  void _updatePreflight() {
    List<String> targetList = [];
    if (_locationMode == 'CUSTOM') {
      final lines = _customLocCtrl.text
          .split(RegExp(r'[\r\n]+'))
          .map((e) => e.trim())
          .where((e) => e.isNotEmpty)
          .map((e) => normalizeLocationString(e))
          .toList();
      targetList = lines.isNotEmpty ? lines : ['United States'];
      setState(() {
        _preflight = {
          'country': 'United States',
          'state': '',
          'location_mode': 'Custom Location',
          'cities_available': targetList.length,
          'cities_selected': targetList.length,
          'first_target': targetList.isNotEmpty ? targetList.first : '',
          'second_target': targetList.length > 1 ? targetList[1] : '',
          'third_target': targetList.length > 2 ? targetList[2] : '',
          'allocation': 'Custom Location List',
        };
      });
    } else {
      final isAuto = _cityTargetingMode == 'AUTOMATIC';
      final activeCities = isAuto || _selectedCityIds.isEmpty
          ? _allCitiesForState
          : _allCitiesForState.where((c) => _selectedCityIds.contains(c['city_id'])).toList();

      targetList = activeCities.map((c) {
        final cName = c['city_name'] as String? ?? '';
        final sName = _selectedStateName.isNotEmpty
            ? _selectedStateName
            : (_usStateCodeToFullName[(c['state_code'] as String? ?? '').toLowerCase()] ??
                c['state_name'] as String? ??
                c['state_code'] as String? ??
                _selectedStateCode);
        return '$cName, $sName';
      }).toList();

      final totalAvail = _allCitiesForState.length;
      final totalSel = isAuto ? totalAvail : _selectedCityIds.length;

      setState(() {
        _preflight = {
          'country': 'United States',
          'state': _selectedStateName,
          'state_code': _selectedStateCode,
          'location_mode': isAuto ? 'Automatic Population Ranking' : 'Manual Selection',
          'cities_available': totalAvail,
          'cities_selected': totalSel,
          'first_target': targetList.isNotEmpty ? targetList.first : '',
          'second_target': targetList.length > 1 ? targetList[1] : '',
          'third_target': targetList.length > 2 ? targetList[2] : '',
          'allocation': 'Population Rank (Census Vintage 2025)',
        };
      });
    }

    _notifyParent(targetList);
  }

  void _notifyParent(List<String> targetList) {
    final data = LocationSettingsData(
      locationMode: _locationMode,
      countryId: 'US',
      stateId: _selectedStateCode,
      stateName: _selectedStateName,
      cityTargetingMode: _cityTargetingMode,
      selectedCityIds: _selectedCityIds.toList(),
      customLocationText: _customLocCtrl.text.trim(),
      targetLocations: targetList,
    );
    widget.onChanged(data);
  }

  String _formatPopulation(dynamic pop) {
    if (pop == null) return '0';
    final int val = pop is int ? pop : int.tryParse(pop.toString()) ?? 0;
    final s = val.toString();
    final buffer = StringBuffer();
    for (int i = 0; i < s.length; i++) {
      if (i > 0 && (s.length - i) % 3 == 0) {
        buffer.write(',');
      }
      buffer.write(s[i]);
    }
    return buffer.toString();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        // 1. Top Header Banner
        _buildHeaderBanner(theme, isLight),
        const SizedBox(height: 12),

        // 2. Mode Selector Bar
        _buildModeSelector(theme, isLight),
        const SizedBox(height: 12),

        // 3. Main Content
        if (_locationMode == 'STRUCTURED') ...[
          _buildStructuredControls(theme, isLight),
        ] else ...[
          _buildCustomControls(theme, isLight),
        ],

        // 4. Pre-Flight Summary Card
        if (widget.showPreflightCard) ...[
          const SizedBox(height: 12),
          _buildPreflightCard(theme, isLight),
        ],
      ],
    );
  }

  Widget _buildHeaderBanner(ThemeData theme, bool isLight) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: isLight ? Colors.blue.shade50 : const Color(0xFF132338),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isLight ? Colors.blue.shade200 : const Color(0xFF1E3A5F),
        ),
      ),
      child: Row(
        children: [
          const Text('USA', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900)),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Text(
                      'United States Marketplace Locations',
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
                    ),
                    const SizedBox(width: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                      decoration: BoxDecoration(
                        color: isLight ? Colors.blue.shade600 : Colors.blue.shade700,
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: const Text(
                        'US ONLY',
                        style: TextStyle(color: Colors.white, fontSize: 9, fontWeight: FontWeight.bold),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  'U.S. Census Bureau Vintage 2025 official population estimates (19,533 places across 50 states + DC)',
                  style: TextStyle(
                    fontSize: 11,
                    color: isLight ? Colors.blue.shade900 : Colors.blue.shade200,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildModeSelector(ThemeData theme, bool isLight) {
    return SegmentedButton<String>(
      segments: const [
        ButtonSegment(
          value: 'STRUCTURED',
          label: Text('Structured (US Census 2025)'),
          icon: Icon(Icons.analytics_outlined, size: 16),
        ),
        ButtonSegment(
          value: 'CUSTOM',
          label: Text('Custom Locations'),
          icon: Icon(Icons.edit_location_alt_outlined, size: 16),
        ),
      ],
      selected: {_locationMode},
      onSelectionChanged: (val) {
        setState(() => _locationMode = val.first);
        _updatePreflight();
      },
    );
  }

  Widget _buildStructuredControls(ThemeData theme, bool isLight) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Controls Row: Target State (Left) + Targeting Mode (Right)
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Target State Dropdown
            Expanded(
              flex: 6,
              child: _loadingStates
                  ? Container(
                      height: 52,
                      decoration: BoxDecoration(
                        color: isLight ? Colors.grey.shade100 : Colors.white10,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: const Center(
                        child: SizedBox(
                          height: 18,
                          width: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        ),
                      ),
                    )
                  : DropdownButtonFormField<String>(
                      key: ValueKey('state_dd_${_selectedStateCode}_${_states.length}'),
                      initialValue: _states.any((s) => s['state_code'] == _selectedStateCode)
                          ? _selectedStateCode
                          : (_states.isNotEmpty ? _states.first['state_code'] as String : null),
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Target US State',
                        prefixIcon: Icon(Icons.map_outlined, size: 20),
                        border: OutlineInputBorder(),
                        contentPadding: EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                      ),
                      items: _states.map((s) {
                        final code = s['state_code'] as String? ?? '';
                        final sName = s['state_name'] as String? ?? '';
                        final sCount = s['city_count'] ?? 0;
                        return DropdownMenuItem<String>(
                          value: code,
                          child: Text(
                            '$sName ($code) • ${_formatPopulation(sCount)} cities',
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 13),
                          ),
                        );
                      }).toList(),
                      onChanged: (val) {
                        if (val != null && val != _selectedStateCode) {
                          final match = _states.firstWhere(
                            (s) => s['state_code'] == val,
                            orElse: () => {},
                          );
                          setState(() {
                            _selectedStateCode = val;
                            _selectedStateName = match['state_name'] as String? ?? val;
                            _selectedCityIds.clear();
                          });
                          _loadCitiesForState(val);
                        }
                      },
                    ),
            ),
            const SizedBox(width: 10),

            // City Targeting Mode Toggle
            Expanded(
              flex: 5,
              child: SegmentedButton<String>(
                style: const ButtonStyle(
                  visualDensity: VisualDensity.compact,
                ),
                segments: const [
                  ButtonSegment(
                    value: 'AUTOMATIC',
                    label: Text('Auto Rank', style: TextStyle(fontSize: 11)),
                  ),
                  ButtonSegment(
                    value: 'MANUAL',
                    label: Text('Manual Pick', style: TextStyle(fontSize: 11)),
                  ),
                ],
                selected: {_cityTargetingMode},
                onSelectionChanged: (val) {
                  setState(() => _cityTargetingMode = val.first);
                  _updatePreflight();
                },
              ),
            ),
          ],
        ),
        const SizedBox(height: 10),

        // Body: Automatic vs Manual Selection
        if (_cityTargetingMode == 'MANUAL') ...[
          _buildManualCityPicker(theme, isLight),
        ] else ...[
          _buildAutomaticPreviewChips(theme, isLight),
        ],
      ],
    );
  }

  Widget _buildAutomaticPreviewChips(ThemeData theme, bool isLight) {
    final top6 = _allCitiesForState.take(6).toList();

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: isLight ? Colors.green.shade50 : const Color(0xFF0E2718),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isLight ? Colors.green.shade300 : const Color(0xFF1B4D2E),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.auto_graph_rounded, size: 16, color: Colors.green),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Automatic Population Ranking for $_selectedStateName',
                  style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: Colors.green.withValues(alpha: 0.2),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  '${_formatPopulation(_allCitiesForState.length)} Cities Available',
                  style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Colors.green),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            'Listings will be allocated strictly in descending Census Vintage 2025 population order. Parallel accounts and tabs receive unique, isolated snapshots.',
            style: TextStyle(
              fontSize: 11,
              color: isLight ? Colors.green.shade900 : Colors.green.shade200,
            ),
          ),
          const SizedBox(height: 10),
          if (_loadingCities)
            const Center(
              child: Padding(
                padding: EdgeInsets.all(12),
                child: SizedBox(
                  height: 20,
                  width: 20,
                  child: CircularProgressIndicator(strokeWidth: 2),
                ),
              ),
            )
          else ...[
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: top6.map((c) {
                final rankNum = c['population_rank'] ?? 0;
                final cityName = c['city_name'] as String? ?? '';
                final popNum = c['population'];
                return Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: isLight ? Colors.white : Colors.black26,
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(
                      color: isLight ? Colors.green.shade200 : Colors.green.shade800,
                    ),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
                        decoration: BoxDecoration(
                          color: Colors.green.shade700,
                          borderRadius: BorderRadius.circular(3),
                        ),
                        child: Text(
                          '#$rankNum',
                          style: const TextStyle(color: Colors.white, fontSize: 9, fontWeight: FontWeight.bold),
                        ),
                      ),
                      const SizedBox(width: 6),
                      Text(
                        cityName,
                        style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold),
                      ),
                      const SizedBox(width: 4),
                      Text(
                        '(${_formatPopulation(popNum)})',
                        style: TextStyle(
                          fontSize: 10,
                          color: isLight ? Colors.grey.shade700 : Colors.grey.shade400,
                        ),
                      ),
                    ],
                  ),
                );
              }).toList(),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildManualCityPicker(ThemeData theme, bool isLight) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: isLight ? Colors.grey.shade50 : Colors.white.withValues(alpha: 0.02),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isLight ? Colors.grey.shade300 : Colors.white.withValues(alpha: 0.12),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _searchCtrl,
                  decoration: InputDecoration(
                    hintText: 'Search cities in $_selectedStateName...',
                    prefixIcon: const Icon(Icons.search, size: 18),
                    suffixIcon: _searchCtrl.text.isNotEmpty
                        ? IconButton(
                            icon: const Icon(Icons.clear, size: 16),
                            onPressed: () {
                              _searchCtrl.clear();
                              _applySearchFilter();
                              setState(() {});
                            },
                          )
                        : null,
                    isDense: true,
                    border: const OutlineInputBorder(),
                    contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                  ),
                  onChanged: (val) {
                    _onSearchChanged(val);
                    setState(() {});
                  },
                ),
              ),
              const SizedBox(width: 8),
              OutlinedButton.icon(
                icon: const Icon(Icons.done_all, size: 14),
                label: Text('All (${_allCitiesForState.length})', style: const TextStyle(fontSize: 11)),
                onPressed: () {
                  setState(() {
                    for (final c in _allCitiesForState) {
                      final cid = c['city_id'] as String? ?? '';
                      if (cid.isNotEmpty) _selectedCityIds.add(cid);
                    }
                  });
                  _updatePreflight();
                },
              ),
              const SizedBox(width: 6),
              OutlinedButton.icon(
                icon: const Icon(Icons.remove_done, size: 14),
                label: const Text('Clear', style: TextStyle(fontSize: 11)),
                onPressed: () {
                  setState(() => _selectedCityIds.clear());
                  _updatePreflight();
                },
              ),
            ],
          ),
          const SizedBox(height: 8),

          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                '${_selectedCityIds.length} of ${_allCitiesForState.length} cities selected',
                style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold),
              ),
              Text(
                'Strictly allocated in descending population rank order',
                style: TextStyle(
                  fontSize: 10,
                  color: isLight ? Colors.grey.shade600 : Colors.grey.shade400,
                  fontStyle: FontStyle.italic,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),

          _loadingCities
              ? const Padding(
                  padding: EdgeInsets.all(24),
                  child: Center(
                    child: SizedBox(
                      height: 24,
                      width: 24,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    ),
                  ),
                )
              : Container(
                  height: 180,
                  decoration: BoxDecoration(
                    color: isLight ? Colors.white : Colors.black26,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(
                      color: isLight ? Colors.grey.shade300 : Colors.white12,
                    ),
                  ),
                  child: _filteredCities.isEmpty
                      ? Center(
                          child: Text(
                            _searchCtrl.text.isNotEmpty
                                ? 'No cities match "${_searchCtrl.text}" in $_selectedStateName'
                                : 'No cities available for $_selectedStateName',
                            style: const TextStyle(fontSize: 12),
                          ),
                        )
                      : ListView.builder(
                          itemCount: _filteredCities.length,
                          itemBuilder: (ctx, i) {
                            final c = _filteredCities[i];
                            final id = c['city_id'] as String? ?? '';
                            final name = c['city_name'] as String? ?? '';
                            final rank = c['population_rank'] ?? (i + 1);
                            final pop = c['population'];
                            final isChecked = _selectedCityIds.contains(id);

                            return CheckboxListTile(
                              value: isChecked,
                              dense: true,
                              visualDensity: VisualDensity.compact,
                              title: Row(
                                children: [
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                    decoration: BoxDecoration(
                                      color: isLight ? Colors.grey.shade200 : Colors.white12,
                                      borderRadius: BorderRadius.circular(4),
                                    ),
                                    child: Text(
                                      '#$rank',
                                      style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold),
                                    ),
                                  ),
                                  const SizedBox(width: 8),
                                  Expanded(
                                    child: Text(
                                      name,
                                      style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                                    ),
                                  ),
                                  Text(
                                    'Pop: ${_formatPopulation(pop)}',
                                    style: TextStyle(
                                      fontSize: 11,
                                      color: isLight ? Colors.grey.shade700 : Colors.grey.shade400,
                                    ),
                                  ),
                                ],
                              ),
                              onChanged: (checked) {
                                setState(() {
                                  if (checked == true) {
                                    _selectedCityIds.add(id);
                                  } else {
                                    _selectedCityIds.remove(id);
                                  }
                                });
                                _updatePreflight();
                              },
                            );
                          },
                        ),
                ),
        ],
      ),
    );
  }

  Widget _buildCustomControls(ThemeData theme, bool isLight) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        TextField(
          controller: _customLocCtrl,
          maxLines: 4,
          decoration: const InputDecoration(
            labelText: 'Custom Locations (one per line)',
            hintText: 'e.g.\nHouston, TX\nDallas, TX\nMiami, FL',
            border: OutlineInputBorder(),
          ),
          onChanged: (_) => _updatePreflight(),
        ),
        const SizedBox(height: 6),
        Text(
          'Custom location strings will be resolved directly with Facebook Marketplace autocomplete.',
          style: TextStyle(
            fontSize: 11,
            color: isLight ? Colors.grey.shade600 : Colors.grey.shade400,
          ),
        ),
      ],
    );
  }

  Widget _buildPreflightCard(ThemeData theme, bool isLight) {
    if (_preflight == null) return const SizedBox.shrink();

    final state = _preflight!['state'] as String? ?? _selectedStateName;
    final stateCode = _preflight!['state_code'] as String? ?? _selectedStateCode;
    final mode = _preflight!['location_mode'] as String? ?? '';
    final selCount = _preflight!['cities_selected'] ?? 0;
    final t1 = _preflight!['first_target'] as String? ?? '';
    final t2 = _preflight!['second_target'] as String? ?? '';
    final t3 = _preflight!['third_target'] as String? ?? '';

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: isLight ? const Color(0xFFF1F5F9) : const Color(0xFF141F2E),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isLight ? Colors.blueGrey.shade200 : const Color(0xFF1E324A),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.flight_takeoff_outlined, size: 15, color: theme.colorScheme.primary),
              const SizedBox(width: 8),
              const Text(
                'Pre-Flight Campaign Location Summary',
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 11),
              ),
              const Spacer(),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: theme.colorScheme.primary.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  _locationMode == 'STRUCTURED' ? '$state ($stateCode)' : 'Custom',
                  style: TextStyle(
                    fontSize: 10,
                    fontWeight: FontWeight.bold,
                    color: theme.colorScheme.primary,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Row(
            children: [
              Expanded(
                child: Text(
                  'Mode: $mode • ${_formatPopulation(selCount)} target locations',
                  style: TextStyle(
                    fontSize: 11,
                    color: isLight ? Colors.grey.shade800 : Colors.grey.shade300,
                  ),
                ),
              ),
            ],
          ),
          if (t1.isNotEmpty) ...[
            const SizedBox(height: 4),
            Text(
              'Targets: $t1${t2.isNotEmpty ? '  •  $t2' : ''}${t3.isNotEmpty ? '  •  $t3' : ''}',
              style: TextStyle(
                fontSize: 10,
                color: isLight ? Colors.grey.shade600 : Colors.grey.shade400,
                fontStyle: FontStyle.italic,
              ),
              overflow: TextOverflow.ellipsis,
            ),
          ],
        ],
      ),
    );
  }
}
