# Patch ai_video_studio_page.dart
with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/ai_video_studio_page.dart', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Header Column -> Expanded(child: Column(...))
old_header = """                  // Page Header
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,"""

new_header = """                  // Page Header
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,"""

text = text.replace(old_header.replace('\n', '\r\n'), new_header.replace('\n', '\r\n'))
text = text.replace(old_header, new_header)

# Close Expanded before ElevatedButton
old_close = """                          ),
                        ],
                      ),
                      ElevatedButton.icon("""

new_close = """                          ),
                        ],
                      ),
                      ),
                      const SizedBox(width: 16),
                      ElevatedButton.icon("""

text = text.replace(old_close.replace('\n', '\r\n'), new_close.replace('\n', '\r\n'))
text = text.replace(old_close, new_close)

# 2. Duration ChoiceChips -> Wrap
old_duration = """                              Row(
                                children: [
                                  const Text('Duration:', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                                  const SizedBox(width: 12),
                                  ChoiceChip(
                                    label: const Text('15s (Reel)'),
                                    selected: _selectedDuration == 15,
                                    onSelected: (_) => setState(() => _selectedDuration = 15),
                                    selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                  ),
                                  const SizedBox(width: 8),
                                  ChoiceChip(
                                    label: const Text('30s (Showcase)'),
                                    selected: _selectedDuration == 30,
                                    onSelected: (_) => setState(() => _selectedDuration = 30),
                                    selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                  ),
                                  const SizedBox(width: 8),
                                  ChoiceChip(
                                    label: const Text('60s (Explainer)'),
                                    selected: _selectedDuration == 60,
                                    onSelected: (_) => setState(() => _selectedDuration = 60),
                                    selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                  ),
                                ],
                              ),"""

new_duration = """                              Wrap(
                                crossAxisAlignment: WrapCrossAlignment.center,
                                spacing: 8,
                                runSpacing: 4,
                                children: [
                                  const Text('Duration:', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                                  ChoiceChip(
                                    label: const Text('15s (Reel)'),
                                    selected: _selectedDuration == 15,
                                    onSelected: (_) => setState(() => _selectedDuration = 15),
                                    selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                  ),
                                  ChoiceChip(
                                    label: const Text('30s (Showcase)'),
                                    selected: _selectedDuration == 30,
                                    onSelected: (_) => setState(() => _selectedDuration = 30),
                                    selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                  ),
                                  ChoiceChip(
                                    label: const Text('60s (Explainer)'),
                                    selected: _selectedDuration == 60,
                                    onSelected: (_) => setState(() => _selectedDuration = 60),
                                    selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                  ),
                                ],
                              ),"""

text = text.replace(old_duration.replace('\n', '\r\n'), new_duration.replace('\n', '\r\n'))
text = text.replace(old_duration, new_duration)

with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/ai_video_studio_page.dart', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text)
print('Updated ai_video_studio_page.dart')


# Patch group_suite_page.dart
with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/group_suite_page.dart', 'r', encoding='utf-8') as f:
    gtext = f.read()

# 1. Header Column -> Expanded(child: Column(...))
old_gheader = """                  // Header
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,"""

new_gheader = """                  // Header
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,"""

gtext = gtext.replace(old_gheader.replace('\n', '\r\n'), new_gheader.replace('\n', '\r\n'))
gtext = gtext.replace(old_gheader, new_gheader)

old_gclose = """                          ),
                        ],
                      ),
                      ElevatedButton.icon("""

new_gclose = """                          ),
                        ],
                      ),
                      ),
                      const SizedBox(width: 16),
                      ElevatedButton.icon("""

gtext = gtext.replace(old_gclose.replace('\n', '\r\n'), new_gclose.replace('\n', '\r\n'))
gtext = gtext.replace(old_gclose, new_gclose)

# 2. Make left GlassCard scrollable in AutoJoiner
old_autojoin_card = """        // Left Column: Search & Join Controls
        SizedBox(
          width: 380,
          child: GlassCard(
            child: Column("""

new_autojoin_card = """        // Left Column: Search & Join Controls
        SizedBox(
          width: 380,
          child: GlassCard(
            child: SingleChildScrollView(
              child: Column("""

gtext = gtext.replace(old_autojoin_card.replace('\n', '\r\n'), new_autojoin_card.replace('\n', '\r\n'))
gtext = gtext.replace(old_autojoin_card, new_autojoin_card)

# Close SingleChildScrollView
old_end_autojoin = """                    ),
                  ),
                ],
              ),
            ),
          ),
        ),"""

new_end_autojoin = """                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),"""

gtext = gtext.replace(old_end_autojoin.replace('\n', '\r\n'), new_end_autojoin.replace('\n', '\r\n'))
gtext = gtext.replace(old_end_autojoin, new_end_autojoin)

# 3. Make left GlassCard scrollable in GroupPosting
old_post_card = """        // Left Column: Create Group Post
        SizedBox(
          width: 400,
          child: GlassCard(
            child: Column("""

new_post_card = """        // Left Column: Create Group Post
        SizedBox(
          width: 400,
          child: GlassCard(
            child: SingleChildScrollView(
              child: Column("""

gtext = gtext.replace(old_post_card.replace('\n', '\r\n'), new_post_card.replace('\n', '\r\n'))
gtext = gtext.replace(old_post_card, new_post_card)

old_end_post = """                  ),
                ),
              ),
            ),
          ),
        ),"""

new_end_post = """                  ),
                ),
              ),
            ),
          ),
        ),
      ),"""

gtext = gtext.replace(old_end_post.replace('\n', '\r\n'), new_end_post.replace('\n', '\r\n'))
gtext = gtext.replace(old_end_post, new_end_post)

# Increase SizedBox height of TabBarView from 650 to 720
gtext = gtext.replace('height: 650,', 'height: 720,')

with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/group_suite_page.dart', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(gtext)
print('Updated group_suite_page.dart')
