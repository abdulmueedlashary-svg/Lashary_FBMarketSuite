import os

def update_item_data_dialog():
    path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\widgets\item_data_dialog.dart'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Add _currentProductLocationCtrl declaration
    old_ctrl_decl = "  final _productLocationsCtrl = TextEditingController();\n  final _pTagsCtrl = TextEditingController();"
    new_ctrl_decl = "  final _productLocationsCtrl = TextEditingController();\n  final _currentProductLocationCtrl = TextEditingController();\n  final _pTagsCtrl = TextEditingController();"
    if old_ctrl_decl in content:
        content = content.replace(old_ctrl_decl, new_ctrl_decl)
        print("Added _currentProductLocationCtrl declaration")
    else:
        print("Could not find old_ctrl_decl")

    # 2. Add listener in initState
    old_init = "    _productLocationsCtrl.addListener(() {\n      if (mounted) setState(() {});\n    });"
    new_init = """    _productLocationsCtrl.addListener(() {
      if (mounted) setState(() {});
    });
    _currentProductLocationCtrl.addListener(() {
      if (mounted) setState(() {});
    });"""
    if old_init in content:
        content = content.replace(old_init, new_init)
        print("Added _currentProductLocationCtrl listener in initState")
    else:
        print("Could not find old_init")

    # 3. Add dispose
    old_disp = "    _productLocationsCtrl.dispose();\n    _pTagsCtrl.dispose();"
    new_disp = "    _productLocationsCtrl.dispose();\n    _currentProductLocationCtrl.dispose();\n    _pTagsCtrl.dispose();"
    if old_disp in content:
        content = content.replace(old_disp, new_disp)
        print("Added _currentProductLocationCtrl dispose")
    else:
        print("Could not find old_disp")

    # 4. Update _syncSelectedProductToFields
    old_sync = """    _pDescCtrl.text = (p['description'] ?? '').toString();
    _pTagsCtrl.text = (p['tags'] is List ? (p['tags'] as List).join(', ') : p['tags'] ?? '').toString();
    _pImages = p['images'] is List ? List<String>.from(p['images'] as List) : [];"""

    new_sync = """    _pDescCtrl.text = (p['description'] ?? '').toString();
    _pTagsCtrl.text = (p['tags'] is List ? (p['tags'] as List).join(', ') : p['tags'] ?? '').toString();
    _pImages = p['images'] is List ? List<String>.from(p['images'] as List) : [];
    final existingLoc = p['location'] ?? (p['locations'] is List && (p['locations'] as List).isNotEmpty ? p['locations'][0] : p['locations'] ?? '');
    _currentProductLocationCtrl.text = (existingLoc ?? '').toString().trim();"""

    if old_sync in content:
        content = content.replace(old_sync, new_sync)
        print("Updated _syncSelectedProductToFields")
    else:
        print("Could not find old_sync")

    # 5. Update _saveCurrentProductFields
    old_save_fields = """  void _saveCurrentProductFields() {
    if (_products.isEmpty || _selectedProductIndex >= _products.length) return;
    final existingLoc = _products[_selectedProductIndex]['location'] ?? _products[_selectedProductIndex]['locations'];
    final locStr = existingLoc is List && existingLoc.isNotEmpty ? existingLoc[0].toString() : (existingLoc ?? '').toString();
    _products[_selectedProductIndex] = {
      'title': _pTitleCtrl.text.trim(),
      'price': _pPriceCtrl.text.trim(),
      'category': _pCategory,
      'condition': _pCondition,
      'availability': _pAvailability,
      'description': _pDescCtrl.text.trim(),
      'tags': _pTagsCtrl.text.trim(),
      'location': locStr,
      'locations': locStr.isNotEmpty ? [locStr] : <String>[],"""

    new_save_fields = """  void _saveCurrentProductFields() {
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
      'locations': locStr.isNotEmpty ? [locStr] : <String>[],"""

    if old_save_fields in content:
        content = content.replace(old_save_fields, new_save_fields)
        print("Updated _saveCurrentProductFields")
    else:
        print("Could not find old_save_fields")

    # 6. Update _applyStateCitiesToProducts
    old_apply_cities = """      for (int i = 0; i < _products.length; i++) {
        final assigned = cities[i % cities.length];
        _products[i]['location'] = assigned;
        _products[i]['locations'] = [assigned];
      }
      _productLocationsCtrl.text = cities.take(_products.length).join('\\n');
      if (_selectedProductIndex >= 0 && _selectedProductIndex < _products.length) {
        _productLocationsCtrl.text = (_products[_selectedProductIndex]['location'] ?? '').toString();
      }"""

    new_apply_cities = """      for (int i = 0; i < _products.length; i++) {
        final assigned = cities[i % cities.length];
        _products[i]['location'] = assigned;
        _products[i]['locations'] = [assigned];
      }
      _productLocationsCtrl.text = cities.join('\\n');
      if (_selectedProductIndex >= 0 && _selectedProductIndex < _products.length) {
        _currentProductLocationCtrl.text = (_products[_selectedProductIndex]['location'] ?? '').toString();
      }"""

    if old_apply_cities in content:
        content = content.replace(old_apply_cities, new_apply_cities)
        print("Updated _applyStateCitiesToProducts")
    else:
        print("Could not find old_apply_cities")

    # 7. Update _autoArrangeLocations
    old_auto_arrange = """      for (int i = 0; i < _products.length; i++) {
        final assigned = locations[i % locations.length];
        _products[i]['location'] = assigned;
        _products[i]['locations'] = [assigned];
      }
      if (_selectedProductIndex >= 0 && _selectedProductIndex < _products.length) {
        _productLocationsCtrl.text = (_products[_selectedProductIndex]['location'] ?? '').toString();
      }"""

    new_auto_arrange = """      for (int i = 0; i < _products.length; i++) {
        final assigned = locations[i % locations.length];
        _products[i]['location'] = assigned;
        _products[i]['locations'] = [assigned];
      }
      if (_selectedProductIndex >= 0 && _selectedProductIndex < _products.length) {
        _currentProductLocationCtrl.text = (_products[_selectedProductIndex]['location'] ?? '').toString();
      }"""

    if old_auto_arrange in content:
        content = content.replace(old_auto_arrange, new_auto_arrange)
        print("Updated _autoArrangeLocations")
    else:
        print("Could not find old_auto_arrange")

    # 8. Update _handleSave payload to include locations and product_locations at top level
    old_handle_save = """      'standard': {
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
        'titles': _titlesCtrl.text.split('\\n').map((s) => s.trim()).where((s) => s.isNotEmpty).toList(),
        'description': _descCtrl.text.trim(),
        'locations': _locationsCtrl.text.split('\\n').map((s) => s.trim()).where((s) => s.isNotEmpty).toList(),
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
    };"""

    new_handle_save = """      'standard': {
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
        'titles': _titlesCtrl.text.split('\\n').map((s) => s.trim()).where((s) => s.isNotEmpty).toList(),
        'description': _descCtrl.text.trim(),
        'locations': _locationsCtrl.text.split('\\n').map((s) => s.trim()).where((s) => s.isNotEmpty).toList(),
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
    };"""

    if old_handle_save in content:
        content = content.replace(old_handle_save, new_handle_save)
        print("Updated _handleSave")
    else:
        print("Could not find old_handle_save")

    # 9. In Product List item, show assigned location badge
    old_list_item = """                                  Text(
                                    '$imgCount photos · \\$${p['price'] ?? '0'}',
                                    style: const TextStyle(color: AppColors.textMuted, fontSize: 10),
                                  ),"""

    new_list_item = """                                  Row(
                                    children: [
                                      Text(
                                        '$imgCount photos · \\$${p['price'] ?? '0'}',
                                        style: const TextStyle(color: AppColors.textMuted, fontSize: 10),
                                      ),
                                      if ((p['location'] ?? (p['locations'] is List && (p['locations'] as List).isNotEmpty ? p['locations'][0] : '')).toString().trim().isNotEmpty) ...[
                                        const SizedBox(width: 4),
                                        const Text('·', style: TextStyle(color: AppColors.textMuted, fontSize: 10)),
                                        const SizedBox(width: 4),
                                        Expanded(
                                          child: Text(
                                            '📍 ${(p['location'] ?? (p['locations'] is List && (p['locations'] as List).isNotEmpty ? p['locations'][0] : '')).toString().trim()}',
                                            maxLines: 1,
                                            overflow: TextOverflow.ellipsis,
                                            style: const TextStyle(
                                              color: OmniSellerBrand.orange,
                                              fontSize: 9.5,
                                              fontWeight: FontWeight.w600,
                                            ),
                                          ),
                                        ),
                                      ],
                                    ],
                                  ),"""

    if old_list_item in content:
        content = content.replace(old_list_item, new_list_item)
        print("Updated list item in sidebar")
    else:
        print("Could not find old_list_item")

    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(content)

if __name__ == '__main__':
    update_item_data_dialog()
