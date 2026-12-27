import re

def update_inventory():
    path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\pages\inventory_page.dart'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Replace group card row container
    old_row = """                          Container(
                            width: 44,
                            height: 44,
                            decoration: BoxDecoration(
                              color: AppColors.success.withValues(alpha: 0.15),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: const Icon(
                              Icons.inventory_2_rounded,
                              color: AppColors.success,
                            ),
                          ),
                          const SizedBox(width: 16),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Text(
                                      g.name,
                                      style: const TextStyle(
                                        fontSize: 16,
                                        fontWeight: FontWeight.w900,
                                      ),
                                    ),
                                    const SizedBox(width: 10),
                                    Container(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 8,
                                        vertical: 3,
                                      ),
                                      decoration: BoxDecoration(
                                        color: AppColors.cyan.withValues(
                                          alpha: 0.15,
                                        ),
                                        borderRadius: BorderRadius.circular(6),
                                      ),
                                      child: Text(
                                        g.mode.toUpperCase(),
                                        style: const TextStyle(
                                          color: AppColors.cyan,
                                          fontSize: 11,
                                          fontWeight: FontWeight.w700,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 6),
                                Text(
                                  '${g.listingCount} item(s) configured in group',
                                  style: const TextStyle(
                                    color: AppColors.textMuted,
                                    fontSize: 12,
                                  ),
                                ),
                              ],
                            ),
                          ),"""

    new_row = """                          Container(
                            width: 32,
                            height: 32,
                            decoration: BoxDecoration(
                              color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                              borderRadius: BorderRadius.circular(8),
                              border: Border.all(
                                color: OmniSellerBrand.orange.withValues(alpha: 0.25),
                                width: 1,
                              ),
                            ),
                            child: const Icon(
                              PhosphorIcons.package,
                              size: 16,
                              color: OmniSellerBrand.orange,
                            ),
                          ),
                          const SizedBox(width: 14),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Text(
                                      g.name,
                                      style: TextStyle(
                                        fontSize: 13.5,
                                        fontWeight: FontWeight.w700,
                                        color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                                        letterSpacing: -0.2,
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    Container(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 6,
                                        vertical: 2,
                                      ),
                                      decoration: BoxDecoration(
                                        color: isLight
                                            ? OmniSellerLightTokens.surfaceInset
                                            : OmniSellerDarkTokens.surfaceInset,
                                        borderRadius: BorderRadius.circular(4),
                                        border: Border.all(
                                          color: isLight
                                              ? OmniSellerLightTokens.border
                                              : OmniSellerDarkTokens.controlBorder,
                                          width: 1,
                                        ),
                                      ),
                                      child: Text(
                                        g.mode.toUpperCase(),
                                        style: TextStyle(
                                          color: isLight
                                              ? OmniSellerLightTokens.textSecondary
                                              : AppColors.textSecondary,
                                          fontSize: 10,
                                          fontWeight: FontWeight.w600,
                                          letterSpacing: 0.5,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  '${g.listingCount} item(s) configured in group',
                                  style: const TextStyle(
                                    color: AppColors.textMuted,
                                    fontSize: 12,
                                  ),
                                ),
                              ],
                            ),
                          ),"""

    if old_row in content:
        content = content.replace(old_row, new_row)
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(content)
        print("Updated inventory_page.dart successfully")
    else:
        print("old_row not found in inventory_page.dart")

if __name__ == '__main__':
    update_inventory()
