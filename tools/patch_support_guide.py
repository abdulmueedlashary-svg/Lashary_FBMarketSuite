from pathlib import Path

path = Path(r"G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\pages\support_pages.dart")
code = path.read_text(encoding="utf-8")

old_guide = '''            // Operational Guide Card
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Safe Marketplace Operation Guidelines',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w900,
                      color: headingColor,
                    ),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    '1. Add and save your Facebook accounts. Passwords are saved with Windows DPAPI encryption.\\n'
                    '2. Each profile operates inside its own isolated browser profile container.\\n'
                    '3. Save your listing data, titles, prices, descriptions, and images in Listing Groups.\\n'
                    '4. Test workflows using "Validate / Dry Run" before triggering live marketplace actions.\\n'
                    '5. Always respect Facebook listing rates and avoid publishing excessive items within short intervals.\\n'
                    '6. If Facebook requests a CAPTCHA or identity challenge, solve it manually in the browser container.',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      height: 1.6,
                      fontSize: 13,
                    ),
                  ),
                ],
              ),
            ),'''

new_guide = '''            // Operational Guide Card
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.menu_book_rounded, color: OmniSellerBrand.orange, size: 20),
                      const SizedBox(width: 10),
                      Text(
                        'OmniSeller Operational Manual & Speed Guide',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w900,
                          color: headingColor,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Text(
                    'Quick-Start 4-Step Listing Workflow:',
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w700,
                      color: headingColor,
                    ),
                  ),
                  const SizedBox(height: 6),
                  const Text(
                    '1. Accounts: Add your Facebook profiles in the Accounts tab. Each profile runs in its own isolated browser directory.\\n'
                    '2. Product Folders: In Item Listings, enter your products or use the State Distributor to paste locations across folders.\\n'
                    '3. Speed Engine: Choose \"FB Thunder Blazing Fast Listings\" or \"FB Turbo Multi-Tab Direct Listing\" for maximum speed.\\n'
                    '4. Launch: Click Start Automation. The bot opens parallel tabs, saves drafts concurrently, sets locations, and publishes in ~1 minute per ID.',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      height: 1.6,
                      fontSize: 13,
                    ),
                  ),
                  const SizedBox(height: 14),
                  const Divider(color: AppColors.border),
                  const SizedBox(height: 12),
                  Text(
                    'Thunder Blast 50x Ultra-Speed Features:',
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w700,
                      color: headingColor,
                    ),
                  ),
                  const SizedBox(height: 6),
                  const Text(
                    '• Zero Typing Delays: Eliminates slow letter-by-letter typing. Text fields are filled instantly via direct DOM dispatch.\\n'
                    '• 20-Tab Parallel Concurrency: Multi-tab worker pool launches and drafts up to 20 listings at once.\\n'
                    '• Instantaneous Location Injection: Fast in-state geolocation resolution with 0.0s delay between tab advances.\\n'
                    '• Anti-Stutter Resource Protection: Automatically blocks heavy background videos and tracking beacons to save 60% CPU and RAM.',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      height: 1.6,
                      fontSize: 13,
                    ),
                  ),
                  const SizedBox(height: 14),
                  const Divider(color: AppColors.border),
                  const SizedBox(height: 12),
                  Text(
                    'Safe Operation & Account Protection:',
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w700,
                      color: headingColor,
                    ),
                  ),
                  const SizedBox(height: 6),
                  const Text(
                    '• Isolated Containers: Passwords and session cookies are secured with Windows DPAPI encryption inside independent containers.\\n'
                    '• Proxy Separation: Assign unique proxies to each Facebook account to prevent cross-account association.\\n'
                    '• Checkpoints: If Facebook triggers a security verification or CAPTCHA, solve it directly in the open browser container.\\n'
                    '• Full Manual: Read the comprehensive User Manual and setup guides in docs/USER_MANUAL_GUIDE.md.',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      height: 1.6,
                      fontSize: 13,
                    ),
                  ),
                ],
              ),
            ),'''

assert old_guide in code, "old_guide not found in support_pages.dart"
code = code.replace(old_guide, new_guide, 1)
path.write_text(code, encoding="utf-8")
print("Updated support_pages.dart with complete manual guide!")
