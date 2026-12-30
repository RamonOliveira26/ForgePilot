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

    def test_isolation(self):
        from forgepilot.workspace import prepare,export
        with tempfile.TemporaryDirectory() as d:
            src=seed(Path(d)/'src')
            base=inspect(src)['head']
            dst=prepare(src,Path(d)/'copy',base)
            self.assertEqual(git(dst,'remote'),'')
            export(dst,Path(d)/'run.bundle')
            (dst/'pyproject.toml').write_text('# changed')
            self.assertFalse(inspect(src)['dirty'])
            self.assertRaises(ValueError,prepare,src,dst,base)
