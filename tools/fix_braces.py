with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/group_suite_page.dart', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Fix at 744-747:
# Replace the block around 743-748
content = "".join(lines)

target1 = """            ),
          ),
        ),
        const SizedBox(width: 16),"""

replace1 = """              ),
            ),
          ),
        ),
        const SizedBox(width: 16),"""

# In the right column end (line 838-842)
target_end1 = """              ],
            ),
          ),
        ),
      ),
      ],
    );"""

replace_end1 = """              ],
            ),
          ),
        ),
      ],
    );"""

# Fix in group posting tab (around 964-969)
target2 = """            ),
          ),
        ),
        const SizedBox(width: 16),"""

# In the right column end of posting tab (around 1040-1045)
target_end2 = """              ],
            ),
          ),
        ),
      ),
      ],
    );"""

replace_end2 = """              ],
            ),
          ),
        ),
      ],
    );"""

# Let's handle CRLF or LF
for t, r in [(target_end1, replace_end1), (target_end2, replace_end2)]:
    t_crlf = t.replace('\n', '\r\n')
    r_crlf = r.replace('\n', '\r\n')
    if t_crlf in content:
        content = content.replace(t_crlf, r_crlf)
        print('Replaced end CRLF')
    elif t in content:
        content = content.replace(t, r)
        print('Replaced end LF')

# Now add the 4th brace to the left columns
target_left1 = """                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
        const SizedBox(width: 16),"""

replace_left1 = """                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
      const SizedBox(width: 16),"""

target_left2 = """                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(width: 16),"""

replace_left2 = """                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
      const SizedBox(width: 16),"""

for t, r in [(target_left1, replace_left1), (target_left2, replace_left2)]:
    t_crlf = t.replace('\n', '\r\n')
    r_crlf = r.replace('\n', '\r\n')
    if t_crlf in content:
        content = content.replace(t_crlf, r_crlf)
        print('Replaced left CRLF')
    elif t in content:
        content = content.replace(t, r)
        print('Replaced left LF')

with open('G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/group_suite_page.dart', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(content)
print('Done!')
