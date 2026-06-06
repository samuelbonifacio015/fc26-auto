import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "open_silver_packs.py"


def load_script():
    spec = importlib.util.spec_from_file_location("open_silver_packs", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OpenSilverPacksTests(unittest.TestCase):
    def test_identifies_pack_titles_containing_silver(self):
        script = load_script()

        self.assertTrue(script.is_silver_pack_title("Silver Pack"))
        self.assertTrue(script.is_silver_pack_title("SILVER PLAYERS PREMIUM"))
        self.assertFalse(script.is_silver_pack_title("Bronze Players Premium"))

    def test_parses_remaining_pack_count_from_tile_text(self):
        script = load_script()

        count = script.parse_pack_count("Silver Pack\n14\nMixed\n12\nItems\n1\nRare\nOpen")

        self.assertEqual(count, 14)

    def test_returns_none_when_pack_count_is_missing(self):
        script = load_script()

        self.assertIsNone(script.parse_pack_count("Silver Pack\nMixed\n12\nItems\n1\nRare\nOpen"))


if __name__ == "__main__":
    unittest.main()
