import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import update_profile as u

def repo(name, **kwargs):
    return {"name": name, "private": False, "visibility": "public",
            "owner": {"login": "ArtuursG"}, "language": "Python", **kwargs}

class TestProfile(unittest.TestCase):
    def test_public_only_and_academic(self):
        repos = [repo("METEO"), repo("CodeAC"), repo("new-project", topics=["academic"]),
                 {"name":"do-not-publish","private":True}, repo("artuursg")]
        result = u.catalog(repos)
        self.assertIn("03 / Academic archive", result)
        self.assertIn("CodeAC", result)
        self.assertIn("new-project", result)
        self.assertNotIn("do-not-publish", result)
        self.assertIn("ci.yml/badge.svg", result)
    def test_dashboard_groups_and_count(self):
        repos = [repo("METEO"), repo("Python"), repo("HomeWorks_Coding_C"),
                 repo("Other-App"), {"name":"my-private","private":True}]
        result = u.catalog(repos)
        for group in ("01 / Featured applications", "02 / Experiments & learning",
                      "03 / Academic archive", "Other public projects"):
            self.assertIn(group, result)
        self.assertIn("HomeWorks_Coding_C", result)
        self.assertNotIn("my-private", result)
        self.assertNotIn("·", result)
        self.assertIn("| **4** |", u.summary(repos))

    def test_update_only_marker(self):
        text = "Intro\n<!-- PROJECTS:START -->\nold\n<!-- PROJECTS:END -->\nFooter"
        self.assertEqual(u.replace(text,"PROJECTS","new"),
                         text.replace("old","new"))
    def test_activity_no_private_events(self):
        now = datetime(2026,12,16,tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as temp, patch.object(u,"ROOT",Path(temp)):
            result = u.activity([repo("METEO")], [
                {"public":True,"created_at":"2026-12-16T00:00:00Z"},
                {"public":False,"created_at":"2026-12-16T00:00:00Z"},
            ],now)
            self.assertIn("**1** primary languages", result)
            self.assertIn("2026-12-16: 1 public events", (Path(temp)/"assets/activity-dark.svg").read_text())
            self.assertTrue((Path(temp)/"assets/activity-light.svg").exists())
    def test_markdown_escape(self):
        self.assertNotIn("<script>",u.md("<script>"))
        self.assertIn(r"\|",u.md("a|b"))

if __name__ == "__main__":
    unittest.main()
