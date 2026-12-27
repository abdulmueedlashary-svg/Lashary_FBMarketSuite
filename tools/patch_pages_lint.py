def patch_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()

    text = text.replace("import '../services/url_launcher_service.dart';\n", "")
    text = text.replace("import '../services/url_launcher_service.dart';\r\n", "")
    text = text.replace("String _selectedNiche = 'Vehicles';", "final String _selectedNiche = 'Vehicles';")
    text = text.replace("OmniSellerLightTokens.textPrimary", "OmniSellerLightTokens.text")
    text = text.replace("OmniSellerLightTokens.surfaceRaised", "OmniSellerLightTokens.surface")
    text = text.replace("OmniSellerDarkTokens.surfaceRaised", "OmniSellerDarkTokens.surface")
    text = text.replace("OmniSellerLightTokens.textTertiary", "OmniSellerLightTokens.textMuted")
    text = text.replace("activeColor: OmniSellerBrand.orange,", "activeThumbColor: OmniSellerBrand.orange,")
    text = text.replace("value: _selectedGroupUrl", "initialValue: _selectedGroupUrl")
    text = text.replace("value: _selectedVoiceId,", "initialValue: _selectedVoiceId,")
    text = text.replace("separatorBuilder: (_, __)", "separatorBuilder: (_, _)")

    with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(text)
    print('Patched', path)

patch_file('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/ai_video_studio_page.dart')
patch_file('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/group_suite_page.dart')
