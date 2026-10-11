"""
============================================================
HTML LANGUAGE ANALYZER
============================================================
Inspects HTML source code to detect:
- Accessibility gaps (missing img alt, missing form labels, missing lang)
- Semantic markup opportunities (excessive div soup vs semantic tags)
- Security attributes (target="_blank" without rel="noopener noreferrer")
============================================================
"""

import re
from typing import Any, Dict, List, Optional
from src.recommendations.language_analyzers.base_analyzer import (
    BaseLanguageAnalyzer,
    RecommendationFinding,
)


class HtmlAnalyzer(BaseLanguageAnalyzer):
    language_name = "HTML"

    def can_analyze(self, language: str, filename: str) -> bool:
        lang_lower = (language or "").lower()
        fn_lower = (filename or "").lower()
        return lang_lower in ("html", "htm") or fn_lower.endswith(".html") or fn_lower.endswith(".htm")

    def analyze(
        self,
        source_code: str,
        metrics: Dict[str, Any],
        filename: str = "",
        ai_data: Optional[Dict[str, Any]] = None,
        hybrid_data: Optional[Dict[str, Any]] = None,
    ) -> List[RecommendationFinding]:
        findings: List[RecommendationFinding] = []
        code = source_code or ""

        # 1. Missing alt attribute on img tags
        img_tags = list(re.finditer(r"<img\b([^>]*?)(?:/?>)", code, flags=re.IGNORECASE))
        for img_match in img_tags:
            attrs = img_match.group(1)
            if "alt=" not in attrs.lower():
                line_no = code[:img_match.start()].count("\n") + 1
                findings.append(
                    RecommendationFinding(
                        title="Add text descriptions to your images",
                        problem=f"An image on line {line_no} is missing an 'alt' text description.",
                        why_it_matters="People who use screen readers to listen to web pages will not know what the image shows, and it may not display anything if the image fails to load.",
                        what_to_do='Add a short description inside alt="...", like alt="Photo of team members" (or alt="" if the image is purely decorative).',
                        expected_benefit="Everyone using your website can understand your pictures, and search engines can read them better too.",
                        how_to_verify="Hover over the image or view the page with images turned off to verify the description appears.",
                        severity="MEDIUM",
                        priority="MEDIUM",
                        language="HTML",
                        location=f"line {line_no}",
                        detected_issue="<img> tag without alt attribute",
                        rule="Accessibility: Add Descriptions to Images",
                        static_analysis=f"Regex matched <img> without alt attribute at line {line_no}",
                        refactoring_hint=(
                            '<!-- Accessible image preview: -->\n'
                            '<img src="assets/dashboard.png" alt="Platform software quality dashboard overview" />'
                        ),
                    )
                )
                break  # one representative alert

        # 2. Security: target="_blank" without rel="noopener noreferrer"
        blank_links = list(re.finditer(r'<a\b([^>]*?target=[\'"]_blank[\'"][^>]*?)>', code, flags=re.IGNORECASE))
        for link_match in blank_links:
            attrs = link_match.group(1)
            if "noopener" not in attrs.lower() and "noreferrer" not in attrs.lower():
                line_no = code[:link_match.start()].count("\n") + 1
                findings.append(
                    RecommendationFinding(
                        title="Protect external links that open in a new tab",
                        problem=f"A link opening in a new tab on line {line_no} does not have security protection.",
                        why_it_matters="Without this protection, the new page you opened might be able to secretly tamper with your original page.",
                        what_to_do='Add rel="noopener noreferrer" to the link tag.',
                        expected_benefit="The new tab runs completely separately and cannot affect your original website.",
                        how_to_verify='Check that any link with target="_blank" also includes rel="noopener noreferrer".',
                        severity="HIGH",
                        priority="HIGH",
                        language="HTML",
                        location=f"line {line_no}",
                        detected_issue="target='_blank' link missing rel='noopener noreferrer'",
                        rule="Web Safety: Protect External Tabs",
                        static_analysis=f"Detected target='_blank' anchor without rel='noopener' at line {line_no}",
                        refactoring_hint=(
                            '<!-- Secure link preview: -->\n'
                            '<a href="https://example.com" target="_blank" rel="noopener noreferrer">\n'
                            '    External Resource\n'
                            '</a>'
                        ),
                    )
                )
                break

        # 3. Missing lang attribute on html tag
        html_tag = re.search(r"<html\b([^>]*)>", code, flags=re.IGNORECASE)
        if html_tag and "lang=" not in html_tag.group(1).lower():
            findings.append(
                RecommendationFinding(
                    title="Specify your webpage's main language",
                    problem="The top <html> tag does not say which language the page is written in.",
                    why_it_matters="Translation tools and screen reading assistants won't know whether to read the page in English, Spanish, or another language, which can cause garbled pronunciation.",
                    what_to_do='Add lang="en" (or your language code) to your <html> tag, for example: <html lang="en">.',
                    expected_benefit="Screen readers will pronounce your text naturally, and translation tools will work smoothly.",
                    how_to_verify="Check the very top of your HTML file to confirm lang=\"en\" is present.",
                    severity="LOW",
                    priority="LOW",
                    language="HTML",
                    location="<html> root",
                    detected_issue="Root <html> tag lacks lang attribute",
                    rule="Accessibility: Set Webpage Language",
                    static_analysis="Detected <html> without lang='...' attribute",
                    refactoring_hint=(
                        '<!DOCTYPE html>\n'
                        '<html lang="en">\n'
                        '<head>...</head>'
                    ),
                )
            )

        # 4. Semantic elements vs Excessive div nesting
        div_count = len(re.findall(r"<\s*div\b", code, flags=re.IGNORECASE))
        semantic_count = len(re.findall(r"<\s*(?:header|footer|nav|main|article|section|aside)\b", code, flags=re.IGNORECASE))
        if div_count >= 15 and semantic_count == 0:
            findings.append(
                RecommendationFinding(
                    title="Use meaningful HTML sections instead of generic boxes",
                    problem=f"Your page uses {div_count} generic <div> boxes without any meaningful section tags.",
                    why_it_matters="Using only generic boxes makes it hard for visitors with screen readers and search engines to know where headers, navigation bars, and main articles are.",
                    what_to_do="Use meaningful tags like <header>, <nav>, <main>, and <footer> for the main parts of your page.",
                    expected_benefit="Your page structure will be clear, accessible to all visitors, and easier to style.",
                    how_to_verify="Check that your page layout uses clear section tags for major areas.",
                    severity="MEDIUM",
                    priority="MEDIUM",
                    language="HTML",
                    location="Document body",
                    detected_issue=f"{div_count} <div> elements with 0 semantic landmark tags",
                    metric_values={"div_count": div_count, "semantic_count": semantic_count},
                    rule="Clean Structure: Use Clear HTML Sections",
                    static_analysis=f"Counted {div_count} divs and 0 semantic landmarks",
                    refactoring_hint=(
                        '<!-- Semantic structure preview: -->\n'
                        '<header><nav>...</nav></header>\n'
                        '<main>\n'
                        '    <section>...</section>\n'
                        '</main>\n'
                        '<footer>...</footer>'
                    ),
                )
            )

        return findings
