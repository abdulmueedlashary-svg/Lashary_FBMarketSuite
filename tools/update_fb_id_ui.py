def update_fb_id():
    path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\pages\fb_id_creation_page.dart'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Import omni_icons
    if "import '../theme/omni_icons.dart';" not in content:
        content = content.replace(
            "import '../theme/app_theme.dart';",
            "import '../theme/app_theme.dart';\nimport '../theme/omni_icons.dart';"
        )

    # Replace header container
    old_header = """                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      color: AppColors.success.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: AppColors.success.withValues(alpha: 0.4)),
                    ),
                    child: const Icon(
                      Icons.person_add_alt_1_rounded,
                      color: AppColors.success,
                      size: 24,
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
                              'Facebook ID Creator Studio',
                              style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                                    fontWeight: FontWeight.w900,
                                  ),
                            ),
                            const SizedBox(width: 10),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                              decoration: BoxDecoration(
                                color: AppColors.success.withValues(alpha: 0.15),
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(color: AppColors.success.withValues(alpha: 0.35)),
                              ),
                              child: const Text(
                                'v1.5 AUTOMATION',
                                style: TextStyle(
                                  color: AppColors.success,
                                  fontSize: 10,
                                  fontWeight: FontWeight.w800,
                                ),
                              ),
                            ),
                          ],
                        ),"""

    new_header = """                  Container(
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
                      PhosphorIcons.userCirclePlus,
                      size: 16,
                      color: OmniSellerBrand.orange,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Text(
                              'Facebook ID Creator Studio',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w700,
                                color: Theme.of(context).brightness == Brightness.light
                                    ? OmniSellerLightTokens.text
                                    : AppColors.textPrimary,
                                letterSpacing: -0.3,
                              ),
                            ),
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                              decoration: BoxDecoration(
                                color: Theme.of(context).brightness == Brightness.light
                                    ? OmniSellerLightTokens.surfaceInset
                                    : OmniSellerDarkTokens.surfaceInset,
                                borderRadius: BorderRadius.circular(4),
                                border: Border.all(
                                  color: Theme.of(context).brightness == Brightness.light
                                      ? OmniSellerLightTokens.border
                                      : OmniSellerDarkTokens.controlBorder,
                                  width: 1,
                                ),
                              ),
                              child: Text(
                                'v1.5 AUTOMATION',
                                style: TextStyle(
                                  color: Theme.of(context).brightness == Brightness.light
                                      ? OmniSellerLightTokens.textSecondary
                                      : AppColors.textSecondary,
                                  fontSize: 9.5,
                                  fontWeight: FontWeight.w600,
                                  letterSpacing: 0.5,
                                ),
                              ),
                            ),
                          ],
                        ),"""

    if old_header in content:
        content = content.replace(old_header, new_header)
        print("Updated header")
    else:
        print("old_header not found")

    # Replace big action button
    old_btn = """              SizedBox(
                width: double.infinity,
                height: 48,
                child: _isCreating
                    ? FilledButton.icon(
                        style: FilledButton.styleFrom(
                          backgroundColor: AppColors.danger,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                        ),
                        onPressed: _handleStopCreation,
                        icon: const Icon(Icons.stop_rounded, size: 20),
                        label: const Text(
                          'HALT ACCOUNT CREATOR',
                          style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 0.6),
                        ),
                      )
                    : Container(
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(12),
                          color: const Color(0xFF10B981),
                        ),
                        child: ElevatedButton.icon(
                          style: ElevatedButton.styleFrom(
                            backgroundColor: Colors.transparent,
                            shadowColor: Colors.transparent,
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                          onPressed: _handleStartCreation,
                          icon: const Icon(Icons.rocket_launch_rounded, color: Colors.white, size: 18),
                          label: const Text(
                            'START AUTOMATED CREATION',
                            style: TextStyle(color: Colors.white, fontWeight: FontWeight.w900, letterSpacing: 0.6),
                          ),
                        ),
                      ),
              ),"""

    new_btn = """              SizedBox(
                width: double.infinity,
                height: 42,
                child: _isCreating
                    ? FilledButton.icon(
                        style: FilledButton.styleFrom(
                          backgroundColor: AppColors.danger,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                        onPressed: _handleStopCreation,
                        icon: const Icon(PhosphorIcons.stopCircle, size: 16),
                        label: const Text(
                          'Halt Account Creator',
                          style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                        ),
                      )
                    : FilledButton.icon(
                        style: FilledButton.styleFrom(
                          backgroundColor: OmniSellerBrand.orange,
                          foregroundColor: Colors.white,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                        onPressed: _handleStartCreation,
                        icon: const Icon(PhosphorIcons.playCircle, size: 16),
                        label: const Text(
                          'Start Automated Creation',
                          style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                        ),
                      ),
              ),"""

    if old_btn in content:
        content = content.replace(old_btn, new_btn)
        print("Updated big action button")
    else:
        print("old_btn not found")

    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(content)

if __name__ == '__main__':
    update_fb_id()
