import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, "scripts")
import suggestion

def form(name="Example resource", url="https://example.org/resource", section="Vehicle Trajectory Data", description="An open resource.", check="- [X] I searched."):
    values = [("Resource name", name), ("Resource URL", url), ("Section", section), ("Description", description), ("Before submitting", check)]
    return "\n\n".join(f"### {key}\n\n{value}" for key, value in values)

class SuggestionTests(unittest.TestCase):
    def setUp(self):
        self.readme = Path("README.md").read_text()

    def test_form_sections_match_unique_headings(self):
        template = Path(".github/ISSUE_TEMPLATE/suggest-resource.yml").read_text()
        options = set(re.findall(r'^\s+- "([^"]+)"$', template, re.M))
        self.assertEqual(options, suggestion.SECTIONS)
        for section in options:
            with self.subTest(section=section):
                result = suggestion.patch(form(section=section), self.readme)
                self.assertEqual(result.count("https://example.org/resource"), 1)
                self.assertEqual(result.count("\n"), self.readme.count("\n") + 2)

    def test_reject_duplicate(self):
        with self.assertRaises(ValueError):
            suggestion.patch(form(url="https://swiftraj.com"), self.readme)

    def test_reject_bad_urls(self):
        for url in ["javascript:alert(1)", "https://user:pass@example.org/a", "https://example.org/x y", "https://example.org/<x>"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                suggestion.patch(form(url=url), self.readme)

    def test_reject_invalid_fields(self):
        for body in [form(name="A\nB"), form(section="How to Contribute?"), form(check="- [ ] no"), form(description="x" * 301), form(name="A\n\n### Injected\n\nB")]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                suggestion.patch(body, self.readme)

    def test_escape_untrusted_markup(self):
        result = suggestion.patch(form(name="X] <script>", description="A *test* {{< bad >}}"), self.readme)
        self.assertIn("&lt;script&gt;", result)
        self.assertNotIn("<script>", result)
        self.assertIn(r"\*test\*", result)
        self.assertNotIn("{{< bad >}}", result)

if __name__ == "__main__":
    unittest.main()
