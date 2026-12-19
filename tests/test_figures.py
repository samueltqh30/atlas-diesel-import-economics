import unittest, tempfile, os
from pathlib import Path
from src import figures

NEEDED = ['observed_vs_required_spread.json', 'required_spread_tornado.json', 'named_scenarios.json', 'gst_scenarios.json', 'duty_indexation_exposure.json']


@unittest.skipUnless(all((figures.P / n).exists() for n in NEEDED), 'validated outputs not present')
class TestFigures(unittest.TestCase):
    def test_all_figures_render_to_png_and_pdf(self):
        old = figures.OUT
        with tempfile.TemporaryDirectory() as d:
            figures.OUT = Path(d)
            try:
                figures.main()
                names = sorted(os.listdir(d))
            finally:
                figures.OUT = old
        self.assertEqual(len([n for n in names if n.endswith('.png')]), 5)
        self.assertEqual(len([n for n in names if n.endswith('.pdf')]), 5)


if __name__ == '__main__':
    unittest.main()
