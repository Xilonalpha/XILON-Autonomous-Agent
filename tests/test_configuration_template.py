import unittest
from pathlib import Path
from xilon.orchestrator import SERVICES

class ConfigurationTemplateTests(unittest.TestCase):
    def test_service_settings_and_disabled_writes(self):
        path=Path(__file__).resolve().parents[1]/"config"/"agent.env.example"
        pairs=[line.split("=",1) for line in path.read_text().splitlines() if line and not line.startswith("#")]
        settings=dict(pairs)
        self.assertEqual(len(pairs),len(settings))
        for keys in SERVICES.values():
            self.assertTrue(set(keys)<=settings.keys())
        for key in ("XILON_SOCIAL_ENABLED","XILON_SOCIAL_NO_COST_CONFIRMED","XILON_PRODUCTION_DRAFT_PACKAGES"):
            self.assertEqual(settings[key],"")
        for key in ("XILON_PLAY_MONITOR","XILON_SOCIAL_SCHEDULER","XILON_ANALYTICS_ENABLED","XILON_VISION_ENABLED"):
            self.assertEqual(settings[key],"0")
