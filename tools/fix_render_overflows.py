# Fix ai_video_studio_page.dart
with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/ai_video_studio_page.dart', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Top pills Row -> Wrap
text = text.replace(
    """                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),""",
    """                          Wrap(
                            spacing: 8,
                            runSpacing: 4,
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),"""
)

# 2. Card title Row -> Expanded text
text = text.replace(
    """                                  const Icon(Icons.movie_creation_rounded, size: 18, color: OmniSellerBrand.orange),
                                  const SizedBox(width: 8),
                                  Text(
                                    'Create AI Product Showcase Video',""",
    """                                  const Icon(Icons.movie_creation_rounded, size: 18, color: OmniSellerBrand.orange),
                                  const SizedBox(width: 8),
                                  Expanded(
                                    child: Text(
                                      'Create AI Product Showcase Video',"""
)
text = text.replace(
    """                                      color: isLight ? OmniSellerLightTokens.text : Colors.white,
                                    ),
                                  ),
                                ],
                              ),""",
    """                                      color: isLight ? OmniSellerLightTokens.text : Colors.white,
                                    ),
                                  ),
                                ],
                              ),"""
)

# 3. Script label & button Row -> Wrap
text = text.replace(
    """                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  const Text('Narration Script & Pitch:', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                                  TextButton.icon(""",
    """                              Wrap(
                                alignment: WrapAlignment.spaceBetween,
                                crossAxisAlignment: WrapCrossAlignment.center,
                                children: [
                                  const Text('Narration Script & Pitch:', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                                  TextButton.icon("""
)

# 4. Video action buttons Row -> Wrap
text = text.replace(
    """                                                Row(
                                                  children: [
                                                    ElevatedButton.icon(
                                                      onPressed: () => _postVideoToMarketplace(vid),""",
    """                                                Wrap(
                                                  spacing: 8,
                                                  runSpacing: 6,
                                                  children: [
                                                    ElevatedButton.icon(
                                                      onPressed: () => _postVideoToMarketplace(vid),"""
)

with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/ai_video_studio_page.dart', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text)
print('Updated ai_video_studio_page.dart')


# Fix group_suite_page.dart
with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/group_suite_page.dart', 'r', encoding='utf-8') as f:
    gtext = f.read()

# 1. Top pills Row -> Wrap
gtext = gtext.replace(
    """                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),""",
    """                          Wrap(
                            spacing: 8,
                            runSpacing: 4,
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),"""
)

# 2. Search & Auto-Join Groups title Row -> Expanded
gtext = gtext.replace(
    """                Row(
                  children: [
                    const Icon(Icons.search_rounded, size: 18, color: OmniSellerBrand.orange),
                    const SizedBox(width: 8),
                    Text(
                      'Search & Auto-Join Groups',""",
    """                Row(
                  children: [
                    const Icon(Icons.search_rounded, size: 18, color: OmniSellerBrand.orange),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Search & Auto-Join Groups',"""
)
gtext = gtext.replace(
    """                        color: isLight ? OmniSellerLightTokens.text : Colors.white,
                      ),
                    ),
                  ],
                ),""",
    """                        color: isLight ? OmniSellerLightTokens.text : Colors.white,
                      ),
                    ),
                  ],
                ),"""
)

with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/group_suite_page.dart', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(gtext)
print('Updated group_suite_page.dart')
