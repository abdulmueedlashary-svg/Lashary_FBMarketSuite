path = r'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/accounts_page.dart'
with open(path, 'rb') as f:
    raw = f.read().decode('utf-8')

# normalize CRLF to LF first
text = raw.replace('\r\n', '\n')

old_part = """          // Index tag
          Text(
            '',
            style: TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w700,
              color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
            ),
          ),
          const SizedBox(width: 10),

          // Account Identity
          Expanded(
            flex: 3,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Flexible(
                      child: Text(
                        account.name.isNotEmpty && account.name != 'Default'
                            ? account.name
                            : (account.group.isNotEmpty ? account.group : 'Account '),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                        ),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                      decoration: BoxDecoration(
                        color: isLight ? const Color(0xFFE2E8F0) : OmniSellerDarkTokens.surfaceInset,
                        borderRadius: BorderRadius.circular(4),
                        border: Border.all(color: borderColor, width: 0.8),
                      ),
                      child: Text(
                        account.group.isNotEmpty ? account.group : 'Default Group',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.w600,
                          color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  ' •  • Last: ',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: 11,
                    color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 10),

          // Trust & Health Meter Pill
          InkWell(
            onTap: onShowHealth,
            borderRadius: BorderRadius.circular(6),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
              decoration: BoxDecoration(
                color: trust.color.withValues(alpha: 0.10),
                borderRadius: BorderRadius.circular(6),
                border: Border.all(color: trust.color.withValues(alpha: 0.35), width: 0.8),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    ' • %',
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.w700,
                      color: trust.color,
                    ),
                  ),
                  const SizedBox(width: 5),
                  SizedBox(
                    width: 28,
                    height: 3.5,
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(2),
                      child: LinearProgressIndicator(
                        value: trust.score / 100.0,
                        backgroundColor: isLight ? Colors.black12 : Colors.white12,
                        valueColor: AlwaysStoppedAnimation<Color>(trust.color),
                      ),
                    ),
                  ),
                  const SizedBox(width: 4),
                  Text(
                    'Cap: /d',
                    style: TextStyle(
                      fontSize: 9.5,
                      fontWeight: FontWeight.w600,
                      color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ),"""

new_part = """          // Index tag
          Text(
            '#$index',
            style: TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w700,
              color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
            ),
          ),
          const SizedBox(width: 10),

          // Account Identity
          Expanded(
            flex: 3,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Flexible(
                      child: Text(
                        account.name.isNotEmpty && account.name != 'Default'
                            ? account.name
                            : (account.group.isNotEmpty ? account.group : 'Account #$index'),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                        ),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                      decoration: BoxDecoration(
                        color: isLight ? const Color(0xFFE2E8F0) : OmniSellerDarkTokens.surfaceInset,
                        borderRadius: BorderRadius.circular(4),
                        border: Border.all(color: borderColor, width: 0.8),
                      ),
                      child: Text(
                        account.group.isNotEmpty ? account.group : 'Default Group',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.w600,
                          color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  '$loginMethodLabel • $idLabel • Last: $lastAct',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: 11,
                    color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 10),

          // Trust & Health Meter Pill
          InkWell(
            onTap: onShowHealth,
            borderRadius: BorderRadius.circular(6),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
              decoration: BoxDecoration(
                color: trust.color.withValues(alpha: 0.10),
                borderRadius: BorderRadius.circular(6),
                border: Border.all(color: trust.color.withValues(alpha: 0.35), width: 0.8),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    '${trust.stageLabel} • ${trust.score}%',
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.w700,
                      color: trust.color,
                    ),
                  ),
                  const SizedBox(width: 5),
                  SizedBox(
                    width: 28,
                    height: 3.5,
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(2),
                      child: LinearProgressIndicator(
                        value: trust.score / 100.0,
                        backgroundColor: isLight ? Colors.black12 : Colors.white12,
                        valueColor: AlwaysStoppedAnimation<Color>(trust.color),
                      ),
                    ),
                  ),
                  const SizedBox(width: 4),
                  Text(
                    'Cap: ${trust.dailyCap}/d',
                    style: TextStyle(
                      fontSize: 9.5,
                      fontWeight: FontWeight.w600,
                      color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ),"""

assert old_part in text, "old_part not found!"
text = text.replace(old_part, new_part)

with open(path, 'wb') as f:
    f.write(text.encode('utf-8'))

print("Updated accounts_page.dart successfully!")
