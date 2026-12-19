import importlib.util, unittest
from src import rebuild_all


class TestRebuildList(unittest.TestCase):
    def test_every_step_module_exists(self):
        for label, args in rebuild_all.STEPS:
            self.assertEqual(args[0], '-m')
            self.assertIsNotNone(importlib.util.find_spec(args[1]), label)

    def test_pipeline_runs_first_and_labels_unique(self):
        self.assertEqual(rebuild_all.STEPS[0][1], ['-m', 'src.pipeline'])
        labels = [l for l, _ in rebuild_all.STEPS]
        self.assertEqual(len(labels), len(set(labels)))

    def test_new_milestone_modules_are_in_the_rebuild(self):
        mods = {a[1] for _, a in rebuild_all.STEPS}
        for m in ('src.gst_scenarios', 'src.spread_anchor', 'src.spread_sensitivity', 'src.duty_entry_lag'):
            self.assertIn(m, mods)


if __name__ == '__main__':
    unittest.main()
