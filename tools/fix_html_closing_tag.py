from pathlib import Path

html_path = Path("G:/Saas Softwares/Lashary_FBMarketSuite/web/product_site/index.html")
content = html_path.read_text(encoding="utf-8")

content = content.replace("      </div></div>\n    </div>\n  </section>", "      </div>\n    </div>\n  </section>")
content = content.replace("      </div></div>\r\n    </div>\r\n  </section>", "      </div>\r\n    </div>\r\n  </section>")

html_path.write_text(content, encoding="utf-8")
print("Fixed extra div tag in index.html!")
