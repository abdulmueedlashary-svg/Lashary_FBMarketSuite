"""Add _loadDemoPack method and button to flutter_frontend/lib/pages/item_listings_page.dart."""

from pathlib import Path

page_path = Path("G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/item_listings_page.dart")
text = page_path.read_text(encoding="utf-8")

# 1. Add _loadDemoPack method right after _openItemDataDialog
method_code = '''
  Future<void> _loadDemoPack() async {
    setState(() {});
    try {
      if (widget.backend != null) {
        final res = await widget.backend!.post('/v1/listing-workspace/load-demo-pack', {});
        if (res['ok'] == true) {
          if (!mounted) return;
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(res['message'] as String? ?? '⚡ Demo 50x Thunder Pack loaded! 10 multi-niche items ready to test.'),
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
          content: Text('⚡ Demo 50x Thunder Pack loaded! Ready for 1-minute publishing test.'),
          backgroundColor: AppColors.mint,
        ),
      );
      _loadGroup('Demo 50x Thunder Pack');
    }
  }
'''

if "_loadDemoPack()" not in text:
    marker = "  Future<void> _openItemDataDialog() async {"
    if marker in text:
        text = text.replace(marker, method_code.strip() + "\n\n" + marker)
        print("Added _loadDemoPack method!")

# 2. Add Button next to Edit Listing Data button
old_button = """              FilledButton.icon(
                onPressed: widget.busy ? null : _openItemDataDialog,
                style: FilledButton.styleFrom(
                  backgroundColor: OmniSellerBrand.orange,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
                icon: const Icon(Icons.edit_note_rounded, size: 16),
                label: const Text('Edit Listing Data', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
              ),"""

new_buttons = """              OutlinedButton.icon(
                onPressed: widget.busy ? null : _loadDemoPack,
                style: OutlinedButton.styleFrom(
                  foregroundColor: OmniSellerBrand.orange,
                  side: BorderSide(color: OmniSellerBrand.orange.withValues(alpha: 0.5)),
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
                icon: const Icon(Icons.bolt_rounded, size: 15, color: OmniSellerBrand.orange),
                label: const Text('⚡ Load 50x Demo Pack', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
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
              ),"""

if old_button in text:
    text = text.replace(old_button, new_buttons)
    print("Added Load 50x Demo Pack button!")
else:
    print("Checking with normalized line endings...")
    text_n = text.replace("\r\n", "\n")
    old_button_n = old_button.replace("\r\n", "\n")
    new_buttons_n = new_buttons.replace("\r\n", "\n")
    if old_button_n in text_n:
        text = text_n.replace(old_button_n, new_buttons_n)
        print("Added Load 50x Demo Pack button with normalized line endings!")

page_path.write_text(text, encoding="utf-8")
print("item_listings_page.dart updated successfully!")
