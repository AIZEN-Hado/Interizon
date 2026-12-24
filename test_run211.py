import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import run211

class Runs(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.mkdtemp();self.addCleanup(shutil.rmtree,self.dir,True)

    def test_prepare_finish_score(self):
        run,text=run211.prepare('brasstack','c',self.dir)
        self.assertIn(run,text)
        self.assertEqual(run211.score(run)['passed'],0)
        shutil.copytree(os.path.join(run211.BENCH,'hidden','brasstack','reference'),os.path.join(run,'project'),dirs_exist_ok=True)
        got=run211.score(run);self.assertTrue(got['complete']);self.assertEqual((got['task'],got['condition']),('brasstack','c'))
        json.dumps(got)

    def test_the_lookup_command_in_the_prompt_works(self):
        run,text=run211.prepare('palimpsest','c',self.dir)
        command=text.strip().splitlines()[-1].replace('WORDS','autojunk')
        r=subprocess.run(command,shell=True,capture_output=True,text=True,cwd='/');self.assertIn('SequenceMatcher',r.stdout,r.stderr)

    def test_no_folder_inside_the_repository(self):
        with self.assertRaises(SystemExit): run211.prepare('tidegate','a',os.path.join(run211.HERE,'x'))

    def test_a_crash_is_a_failed_run_not_an_error(self):
        run,_=run211.prepare('tidegate','a',self.dir)
        with open(os.path.join(run,'project','tidegate','queue.py'),'a') as f: f.write('\nimport os\nos._exit(3)\n')
        got=run211.score(run);self.assertEqual((got['passed'],got['own_tests_pass']),(0,False))

    def test_live_first_stage_and_after(self):
        run,text=run211.stage1('tidegate',self.dir);self.assertNotIn('RESUME ',text)
        tool=[sys.executable,os.path.join(run,'notes','resume.py'),'--db',os.path.join(run,'notes','journal.sqlite')]
        subprocess.run([*tool,'rule','never print payloads'],check=True,capture_output=True,cwd=self.dir)
        subprocess.run([*tool,'done','x','--run','python3 -c 1','--files','tidegate/queue.py'],check=True,capture_output=True,cwd=self.dir)
        second,_=run211.after(run,self.dir);text=run211.read(second,'notes','handover.md')
        self.assertIn('never print payloads',text);self.assertIn('DONE (proof',text)

if __name__=='__main__': unittest.main()
