import unittest
from src import cli


class TestCli(unittest.TestCase):
    def test_every_command_target_exists(self):
        from pathlib import Path
        for name, cmd in cli.COMMANDS.items():
            target = cmd[-1]
            if '-m' in cmd:
                self.assertTrue(Path(target.replace('.', '/') + '.py').exists(), name)
            else:
                public_withheld = target in ('tools/render_docs.py', 'tools/cross_check.py') and not Path('docs/PAPER.tpl.md').exists()
                self.assertTrue(Path(target).exists() or name == 'crosscheck' or public_withheld, name)

    def test_unknown_command_returns_usage_code(self):
        self.assertEqual(cli.main(['nope']), 2)


if __name__ == '__main__':
    unittest.main()
