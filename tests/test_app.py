import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def click(app, label):
    return next(button for button in app.button if button.label == label).click().run()


class ScreeningAppTest(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
        self.assertFalse(self.app.exception)

    def test_requires_all_inputs(self):
        click(self.app, "Hitung risiko")
        self.assertIn("Lengkapi", self.app.error[0].value)
        self.assertFalse(self.app.metric)

    def test_presets_produce_scores_and_reset_clears_result(self):
        click(self.app, "Contoh A")
        click(self.app, "Hitung risiko")
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)
        lower_score = float(self.app.metric[0].value.rstrip("%"))

        click(self.app, "Contoh B")
        self.assertFalse(self.app.metric)
        click(self.app, "Hitung risiko")
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)
        higher_score = float(self.app.metric[0].value.rstrip("%"))
        self.assertLess(lower_score, higher_score)
        self.assertLessEqual(higher_score, 100)
        self.assertGreaterEqual(lower_score, 0)

        click(self.app, "Kosongkan")
        self.assertFalse(self.app.metric)
        self.assertIsNone(self.app.number_input(key="enrolled").value)

    def test_rejects_more_approved_than_enrolled(self):
        click(self.app, "Contoh A")
        self.app.number_input(key="approved").set_value(7)
        click(self.app, "Hitung risiko")
        self.assertIn("mata kuliah", self.app.error[0].value)
        self.assertFalse(self.app.metric)


if __name__ == "__main__":
    unittest.main()
