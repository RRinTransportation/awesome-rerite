import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_suggestion import form

ROOT = Path(__file__).resolve().parents[1]

def invoke(issue):
    source = (ROOT / "README.md").read_text()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work / "README.md").write_text(source)
        (work / "event.json").write_text(json.dumps({"issue": issue}))
        (work / "output").write_text("")
        env = dict(os.environ, GITHUB_EVENT_PATH=str(work / "event.json"), GITHUB_OUTPUT=str(work / "output"))
        subprocess.run([sys.executable, str(ROOT / "scripts/suggestion.py")], cwd=work, env=env, check=True, capture_output=True)
        return source, (work / "README.md").read_text(), (work / "output").read_text()

class EventTests(unittest.TestCase):
    def test_valid_event_generates_one_patch(self):
        source, result, output = invoke({"title": "Resource suggestion: example", "state": "open", "body": form()})
        self.assertNotEqual(source, result)
        self.assertIn("ready=true", output)
        self.assertEqual(result.count("https://example.org/resource"), 1)

    def test_invalid_or_unrelated_events_do_not_write(self):
        for issue in [
            {"title": "Resource suggestion: example", "state": "open", "body": form(url="javascript:bad")},
            {"title": "Other", "state": "open", "body": form()},
            {"title": "Resource suggestion: example", "state": "closed", "body": form()},
        ]:
            with self.subTest(issue=issue):
                source, result, output = invoke(issue)
                self.assertEqual(source, result)
                self.assertEqual(output, "")

if __name__ == "__main__":
    unittest.main()
