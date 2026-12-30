import unittest
import tempfile
from pathlib import Path
from forgepilot.projects import git, inspect, quarantine


def seed(root):
    root.mkdir(parents=True)
    git(root,'init','-b','main')
    (root/'pyproject.toml').write_text('# fixture')
    git(root,'add','pyproject.toml')
    git(root,'-c','user.name=Fixture','-c','user.email=test@example.invalid','commit','-m','seed')
    return root


class Projects(unittest.TestCase):
    def test_inspect(self):
        with tempfile.TemporaryDirectory() as d:
            p = seed(Path(d)/'rápido x')
            self.assertEqual(inspect(p)['stacks'],['Python'])
            (p/'package.json').touch()
            self.assertTrue(inspect(p)['dirty'])
            self.assertRaises(ValueError,quarantine,'https://a:b@host/repo',p/'target')
