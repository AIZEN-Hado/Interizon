import subprocess,tempfile,unittest
from pathlib import Path

from find import tokens
from project_memory import ProjectMemory

def git(d,*a): subprocess.run(['git','-C',str(d),'-c','user.name=t','-c','user.email=t@t',*a],check=True,capture_output=True)

class Together(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.d=Path(t.name)/'p';self.d.mkdir();git(self.d,'init','-q')
        (self.d/'net.py').write_text('def retry_delay(n):\n    return 2**n\n\ndef open_socket(host):\n    return host\n')
        (self.d/'text.py').write_text('def wrap(line):\n    return line\n');git(self.d,'add','.');git(self.d,'commit','-qm','Start the project')
        (self.d/'net.py').write_text('def retry_delay(n):\n    return 3**n\n\ndef open_socket(host):\n    return host\n');git(self.d,'commit','-qam','Slow down after a refused connection')
        self.m=ProjectMemory(self.d);self.addCleanup(self.m.close)
    def test_wake_gives_rules_and_the_right_code(self):
        self.m.journal.record('goal','Make refused connections back off longer',source='user')
        self.m.journal.record('constraint','Never sleep in the main thread',source='user')
        out=self.m.wake('carry on',2000)
        self.assertIn('Never sleep in the main thread',out);self.assertIn('def retry_delay',out)
        self.assertLess(out.index('def retry_delay'),out.index('def wrap') if 'def wrap' in out else len(out))
    def test_budget_is_never_exceeded(self):
        self.m.journal.record('goal','Make refused connections back off longer',source='user')
        for b in (200,260,320,500,1000): self.assertLessEqual(tokens(self.m.wake('retry delay',b)),b)
    def test_unfinished_work_on_disk_is_seen(self):
        (self.d/'net.py').write_text('def retry_delay(n):\n    return 99\n');m=ProjectMemory(self.d);self.addCleanup(m.close)
        out=m.wake('retry delay',2000);self.assertIn('return 99',out);self.assertNotIn('3**n',out)
    def test_worth_puts_the_edited_function_first(self):
        self.assertEqual(self.m.worth(1)[0],'net.py::retry_delay')
    def test_works_without_git(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t)/'a.py').write_text('def total(x):\n    return sum(x)\n');m=ProjectMemory(t);self.assertIn('def total',m.wake('fix the total',1000));m.close()

if __name__=='__main__': unittest.main()
