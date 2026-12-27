def update_ppc():
    path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\pages\pay_per_call_page.dart'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Add import if missing
    if "import '../theme/omni_icons.dart';" not in content:
        content = content.replace(
            "import '../theme/app_theme.dart';",
            "import '../theme/app_theme.dart';\nimport '../theme/omni_icons.dart';"
        )

    # Badges replacement
    old_badges = """                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: AppColors.mint.withValues(alpha: 0.15),
                                  borderRadius: BorderRadius.circular(6),
                                  border: Border.all(color: AppColors.mint.withValues(alpha: 0.3)),
                                ),
                                child: const Text(
                                  'COMMERCIAL ARBITRAGE OS',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.w900,
                                    color: AppColors.mint,
                                    letterSpacing: 1.2,
                                  ),
                                ),
                              ),
                              const SizedBox(width: 8),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: AppColors.primary.withValues(alpha: 0.15),
                                  borderRadius: BorderRadius.circular(6),
                                  border: Border.all(color: AppColors.primary.withValues(alpha: 0.3)),
                                ),
                                child: const Text(
                                  'HIGH PAYOUT (\$40 - \$160/CALL)',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.w900,
                                    color: AppColors.primary,
                                    letterSpacing: 1.1,
                                  ),
                                ),
                              ),"""

    new_badges = """                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                                  borderRadius: BorderRadius.circular(6),
                                  border: Border.all(
                                    color: OmniSellerBrand.orange.withValues(alpha: 0.35),
                                    width: 1,
                                  ),
                                ),
                                child: const Text(
                                  'COMMERCIAL ARBITRAGE OS',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.w700,
                                    color: OmniSellerBrand.orange,
                                    letterSpacing: 0.6,
                                  ),
                                ),
                              ),
                              const SizedBox(width: 8),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset,
                                  borderRadius: BorderRadius.circular(6),
                                  border: Border.all(
                                    color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.controlBorder,
                                    width: 1,
                                  ),
                                ),
                                child: Text(
                                  'HIGH PAYOUT (\$40 - \$160/CALL)',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.w600,
                                    color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
                                    letterSpacing: 0.5,
                                  ),
                                ),
                              ),"""

    if old_badges in content:
        content = content.replace(old_badges, new_badges)
        print("Updated badges")
    else:
        print("old_badges not found")

    # Replace simulate call button
    old_btn = """                          ElevatedButton.icon(
                            onPressed: _simulateCall,
                            icon: const Icon(Icons.phone_callback_rounded, size: 16),
                            label: const Text('Simulate Call Payout', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: AppColors.mint,
                              foregroundColor: Colors.black,
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                            ),
                          ),"""

    new_btn = """                          FilledButton.icon(
                            onPressed: _simulateCall,
                            icon: const Icon(PhosphorIcons.phoneCall, size: 15),
                            label: const Text('Simulate Call Payout', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 12)),
                            style: FilledButton.styleFrom(
                              backgroundColor: OmniSellerBrand.orange,
                              foregroundColor: Colors.white,
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                            ),
                          ),"""

    if old_btn in content:
        content = content.replace(old_btn, new_btn)
        print("Updated simulate button")
    else:
        print("old_btn not found")

    # Replace TabBar indicators
    old_tabbar = """                    child: TabBar(
                      controller: _tabController,
                      indicatorColor: AppColors.primary,
                      labelColor: AppColors.primary,"""

    new_tabbar = """                    child: TabBar(
                      controller: _tabController,
                      indicatorColor: OmniSellerBrand.orange,
                      labelColor: OmniSellerBrand.orange,"""

    if old_tabbar in content:
        content = content.replace(old_tabbar, new_tabbar)
        print("Updated TabBar")
    else:
        print("old_tabbar not found")

    # Replace _MetricCard
    old_card = """    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isLight ? Colors.white : AppColors.card,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                title,
                style: TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.w900,
                  color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
                  letterSpacing: 1.1,
                ),
              ),
              Icon(icon, size: 16, color: accentColor),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            value,
            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w900, letterSpacing: -0.5),
          ),
          const SizedBox(height: 4),
          Text(
            subtitle,
            style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
          ),
        ],
      ),
    );"""

    new_card = """    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.controlBorder,
          width: 1,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                title,
                style: TextStyle(
                  fontSize: 10.5,
                  fontWeight: FontWeight.w700,
                  color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                  letterSpacing: 0.8,
                ),
              ),
              Container(
                width: 26,
                height: 26,
                decoration: BoxDecoration(
                  color: accentColor.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Icon(icon, size: 14, color: accentColor),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            value,
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w700,
              color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
              letterSpacing: -0.5,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            subtitle,
            style: TextStyle(fontSize: 11, color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted),
          ),
        ],
      ),
    );"""

    if old_card in content:
        content = content.replace(old_card, new_card)
        print("Updated _MetricCard")
    else:
        print("old_card not found")

    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(content)

if __name__ == '__main__':
    update_ppc()
