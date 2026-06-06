import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "one_of_four_81_player_pick.py"


def load_script():
    spec = importlib.util.spec_from_file_location("one_of_four_81_player_pick", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PlayerPickScriptTests(unittest.TestCase):
    def test_rejects_smart_builder_squad_with_player_above_82(self):
        script = load_script()

        with self.assertRaisesRegex(ValueError, "above 82"):
            script.validate_squad_ratings([75, 82, 83, 76, 77])

    def test_accepts_five_gold_squad_at_or_below_82(self):
        script = load_script()

        script.validate_squad_ratings([75, 82, 81, 76, 77])

    def test_selects_highest_rated_pick_candidate(self):
        script = load_script()

        best = script.choose_best_pick(
            [
                {"name": "Watkins", "rating": 84},
                {"name": "Girelli", "rating": 85},
                {"name": "van de Donk", "rating": 83},
                {"name": "Maddison", "rating": 84},
            ]
        )

        self.assertEqual(best, {"name": "Girelli", "rating": 85})


if __name__ == "__main__":
    unittest.main()
