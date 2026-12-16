from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import tempfile
import unittest
import update_profile as u

def repo(name, **kwargs):
    return {"name": name, "private":False, "visibility":"public", "language":"Python",
            "owner":{"login":"ArtuursG"}, **kwargs}

class TestStudio(unittest.TestCase):
    def test_featured_cards_are_only_public_and_have_both_themes(self):
        repos = [repo("METEO"), {"name":"fuel-price","private":True}, repo("private-unknown", visibility="private")]
        result = u.card_catalog(repos)
        self.assertIn("meteo-light.svg",result)
        self.assertIn("meteo-dark.svg",result)
        self.assertNotIn("fuel-price",result)
        self.assertNotIn("private-unknown",result)
        self.assertNotIn("·",result)

    def test_academic_and_additional_catalog(self):
        repos = [repo("HomeWorks_Coding_C"), repo("HomeWorks_WEB"), repo("CodeAC"), repo("NewProject"),
                 {"name":"Hidden","private":True}]
        earlier = u.earlier_catalog(repos)
        additional = u.additional_catalog(repos)
        for expected in ["HomeWorks_Coding_C","HomeWorks_WEB","CodeAC"]:
            self.assertIn(expected,earlier)
        self.assertIn("NewProject",additional)
        self.assertNotIn("Hidden",additional)

    def test_marker_refresh(self):
        path = Path(__file__).resolve().parents[1] / "README.md"
        text = path.read_text()
        for marker in ["PROJECTS","EARLIER","ACTIVITY","ADDITIONAL"]:
            self.assertEqual(text.count(f"<!-- {marker}:START -->"),1)
            self.assertEqual(text.count(f"<!-- {marker}:END -->"),1)
            self.assertIn("test-value",u.replace(text,marker,"test-value"))
        self.assertNotIn("·",text)

    def test_activity_public_only(self):
        now=datetime(2026,12,16,tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as temp, patch.object(u,"ROOT",Path(temp)):
            result=u.activity([repo("METEO")],[{"public":True,"created_at":"2026-12-16T00:00:00Z"},
                 {"public":False,"created_at":"2026-12-16T00:00:00Z"}],now)
            self.assertIn("**1** public projects",result)
            self.assertIn("2026-12-16: 1 public events",(Path(temp)/"assets/activity-dark.svg").read_text())
            self.assertNotIn("·",result)

if __name__=="__main__":
    unittest.main()
