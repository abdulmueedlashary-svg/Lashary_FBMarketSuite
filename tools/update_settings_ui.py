import re

file_path = r'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/settings_page.dart'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add omni_icons import if missing
if "import '../theme/omni_icons.dart';" not in content:
    content = content.replace("import '../theme/app_theme.dart';", "import '../theme/app_theme.dart';\nimport '../theme/omni_icons.dart';")

# 2. Upgrade _Heading class
new_heading = """class _Heading extends StatelessWidget {
  const _Heading({required this.icon, required this.title, this.iconColor});

  final IconData icon;
  final String title;
  final Color? iconColor;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final color = iconColor ?? OmniSellerBrand.orange;

    return Row(
      children: [
        Container(
          width: 26,
          height: 26,
          decoration: BoxDecoration(
            color: color.withValues(alpha: 0.12),
            borderRadius: BorderRadius.circular(6),
          ),
          child: Icon(icon, size: 14, color: color),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            title,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              fontSize: 13.5,
              fontWeight: FontWeight.w700,
              color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
            ),
          ),
        ),
      ],
    );
  }
}"""

content = re.sub(
    r'class _Heading extends StatelessWidget\s*\{.*?Widget build\(BuildContext context\).*?\}\s*\}',
    new_heading,
    content,
    flags=re.DOTALL
)

# 3. Upgrade _fingerprintRow
old_fp_row = """  Widget _fingerprintRow(String label, String value) {

    return Row(

      crossAxisAlignment: CrossAxisAlignment.start,

      children: [

        SizedBox(

          width: 130,

          child: Text(

            label,

            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 11, color: AppColors.cyan),

          ),

        ),

        Expanded(

          child: Text(

            value,

            style: const TextStyle(fontSize: 11, color: Colors.white, fontFamily: 'monospace'),

            overflow: TextOverflow.ellipsis,

          ),

        ),

      ],

    );

  }"""

new_fp_row = """  Widget _fingerprintRow(String label, String value) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: 130,
          child: Text(
            label,
            style: TextStyle(
              fontWeight: FontWeight.w600,
              fontSize: 11,
              color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
            ),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: TextStyle(
              fontSize: 11,
              color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
              fontFamily: 'monospace',
            ),
            overflow: TextOverflow.ellipsis,
          ),
        ),
      ],
    );
  }"""

if old_fp_row in content:
    content = content.replace(old_fp_row, new_fp_row)
else:
    content = re.sub(
        r'  Widget _fingerprintRow\(String label, String value\) \{.*?return Row\(.*?\);\s*\}',
        new_fp_row,
        content,
        flags=re.DOTALL
    )

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated settings_page.dart successfully!")
