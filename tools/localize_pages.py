"""Publish single-language Pages routes from the existing translated articles."""

import re
import sys
from html import escape
from pathlib import Path


METADATA = {
    "support": {
        "en": ("Support", "Get help with Tekrar, troubleshoot an issue, or contact support."),
        "ar": ("الدعم", "دعم تطبيق Tekrar والمساعدة في حل المشكلات والتواصل."),
    },
    "privacy": {
        "en": ("Privacy Policy", "The privacy policy for Tekrar on iOS and Android."),
        "ar": ("سياسة الخصوصية", "سياسة خصوصية تطبيق Tekrar على آي أو إس وأندرويد."),
    },
}


def localized_page(site: Path, page: str, language: str, source: str) -> None:
    title, description = METADATA[page][language]
    direction = ' dir="rtl"' if language == "ar" else ""
    pattern = rf'    <article id="{language}" lang="{language}"{direction}>.*?</article>'
    articles = re.findall(pattern, source, flags=re.DOTALL)
    if len(articles) != 1:
        raise ValueError(f"Expected one {language} article in {page}/index.html")

    related = "privacy" if page == "support" else "support"
    old_link = f'href="../{related}/#{language}"'
    if old_link not in articles[0]:
        raise ValueError(f"Missing related page link in {page}/{language}")
    article = articles[0].replace(old_link, f'href="../{related}/"')
    nav_label = "Languages" if language == "en" else "اللغة"
    en_current = ' aria-current="page"' if language == "en" else ""
    ar_current = ' aria-current="page"' if language == "ar" else ""

    destination = site / language / page / "index.html"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        f"""<!doctype html>
<html lang="{language}"{direction}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(description)}">
  <title>{escape(title)} · Tekrar</title>
  <link rel="stylesheet" href="../../tekrar.css">
  <link rel="alternate" hreflang="tr" href="../../{page}/">
  <link rel="alternate" hreflang="en" href="../../en/{page}/">
  <link rel="alternate" hreflang="ar" href="../../ar/{page}/">
</head>
<body>
  <header>
    <span class="brand">Tekrar</span>
    <nav aria-label="{nav_label}">
      <a href="../../{page}/" lang="tr">Türkçe</a>
      <a href="../../en/{page}/" lang="en"{en_current}>English</a>
      <a href="../../ar/{page}/" lang="ar"{ar_current}>العربية</a>
    </nav>
  </header>
  <main>
{article}
  </main>
</body>
</html>
""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    site = Path(sys.argv[1])
    for page, languages in METADATA.items():
        source = (site / page / "index.html").read_text(encoding="utf-8")
        for language in languages:
            localized_page(site, page, language, source)
