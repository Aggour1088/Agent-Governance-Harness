"""Offline dispatch cases. No provider credentials or real CLI calls."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import orchestrator as o


class Dispatch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        env = patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home))
        env.start()
        self.addCleanup(env.stop)
        self.root = home / 'project'
        self.root.mkdir()
        self.calls = []

    def dispatch(self, *answers, **kw):
        replies = iter(answers)
        def runner(agent, prompt, workspace, timeout, read_only):
            self.calls.append((agent, prompt, read_only))
            return next(replies)
        return o.run_task('Fix heading', self.root, runner=runner, **kw)

    def test_no_false_success(self):
        for reply in [('ok','REJECT'), ('unsupported',''), ('ok',''), ('ok','APPROVE')]:
            r = self.dispatch(('ok','draft'), reply)
            self.assertEqual(r['status'], 'pending_review')
            self.assertFalse(r['clearance'])

    def test_retry_review_only(self):
        first = self.dispatch(('ok','draft'), ('rate_limited',''))
        final = self.dispatch(('ok', PASS), resume=first['id'])
        self.assertEqual(final['status'], 'reviewed_proposal')
        self.assertEqual([a for a,_,_ in self.calls], ['claude','codex','codex'])
        self.assertIn('Fix heading', self.calls[-1][1])
        self.assertIn('draft', self.calls[-1][1])

    def test_failover(self):
        r = self.dispatch(('rate_limited',''), ('ok','plan'), ('ok', PASS))
        self.assertEqual([a for a,_,_ in self.calls], ['claude','antigravity','codex'])
        self.assertEqual(r['primary'], 'antigravity')
        self.assertTrue(all(read for _,_,read in self.calls))

    def test_no_self_review(self):
        r = self.dispatch(('unsupported',''), ('auth_failure',''), ('ok','draft'))
        self.assertEqual(r['status'], 'pending_review')
        self.assertEqual(r['primary'], 'codex')

    def test_repair(self):
        r = self.dispatch(('ok','bad'), ('ok', REJECT), ('ok','corrected'), ('ok', PASS))
        self.assertIn('missing heading', self.calls[2][1])
        self.assertEqual(r['primary_output'], 'corrected')
        self.assertEqual(r['status'], 'reviewed_proposal')

    def test_stop(self):
        for failure in ('timeout','permission_restricted','error'):
            r = self.dispatch((failure,''))
            self.assertEqual(r['status'], 'reconcile')
            with self.assertRaises(ValueError):
                self.dispatch()
            o.inspect_task(self.root,r['id'])
        self.assertEqual(len(self.calls), 3)

    def test_all_blocked(self):
        r = self.dispatch(*[('rate_limited','')]*3)
        self.assertEqual(r['status'], 'BLOCKED')
        self.assertEqual(len(r['reasons']), 3)

    def test_classification(self):
        for message, reason in [('usage limit','rate_limited'),('not logged in','auth_failure'),
                                ('permission denied','permission_restricted'), ('traceback','error')]:
            self.assertEqual(o.classify_failure(message, 1), reason)
        self.assertEqual(o.classify_failure('fixed 429 errors', 0), 'ok')

    def test_writer_conflict(self):
        with o.closing(o.harness.db(self.root)) as db:
            self.assertEqual(o.lease(db,'other','session','acquire'),'RESERVED')
            with self.assertRaises(RuntimeError):
                self.dispatch()
            self.assertEqual(o.lease(db,'other','session','release'),'RELEASED')
        self.assertFalse(self.calls)

    def test_project_separation(self):
        r = self.dispatch(('ok','draft'), ('timeout',''))
        self.root = self.root.parent
        with self.assertRaises(ValueError):
            self.dispatch(resume=r['id'])

    def test_auth_and_read_only_adapters(self):
        import agent_cli as cli
        auth = {'codex':'Logged in using ChatGPT',
                'antigravity':'Signed in as fixture\nPlan: Google AI Pro',
                'claude':json.dumps(dict(loggedIn=True, authMethod='claude.ai',
                                         subscriptionType='max', apiProvider='firstParty'))}
        for name, line in auth.items():
            self.assertTrue(cli.authenticated(name,line))
            self.assertFalse(cli.authenticated(name,'not logged in'))
            def fake(cmd, root, message, timeout):
                if not message:
                    return 0,line,''
                self.assertNotIn('hello',cmd)
                if name=='codex':
                    self.assertEqual(cmd[cmd.index('--sandbox')+1],'read-only')
                    self.assertNotIn('--skip-git-repo-check',cmd)
                    Path(cmd[cmd.index('-o')+1]).write_text('yes')
                    return 0,'',''
                if name=='claude':
                    self.assertEqual(cmd[cmd.index('--tools')+1],'')
                    return 0,'{"subtype":"success","is_error":false,"result":"yes"}',''
                self.assertIn('plan',cmd)
                self.assertEqual(json.loads(message)['message']['content'],'hello')
                return 0,'{"event":"result","result":{"response":"yes"}}',''
            with patch.object(cli.shutil,'which',return_value=sys.executable), patch.object(cli,'run',fake):
                self.assertEqual(cli.invoke_cli(name,'hello',self.root,30), ('ok','yes'))

    def package(self):
        (self.root/'heading.txt').write_bytes(b'old')
        contract = dict(intent='fix', authority='change', impact=['local-reversible'],
                        target=str(self.root), assignments=[dict(role='implementer',id='editor',
                                                                 writes=['heading.txt'])])
        self.pkg = dict(files=['heading.txt'],record=dict(task='heading',policy=o.PIN,
                         independent=False, checks={},contract=contract), proofs={})
        self.observe('A')
        return self.pkg

    def observe(self, phase):
        rev = o.snapshot(self.root,self.pkg['files'])
        record = self.pkg['record']
        record['revision'] = rev
        proof = self.root/(phase+'.txt')
        proof.write_bytes(('fixture observation '+rev).encode())
        checks = [phase+str(i) for i in range(1,7)]
        for check in checks:
            record['checks'][check] = dict(status='PASS', ref=phase)
        self.pkg['proofs'][phase] = dict(task='heading',stage=phase,policy=o.PIN,revision=rev,
            source=proof.name,sha256=o.harness.digest(proof.read_bytes()),observed=True,
            result='PASS',covers=checks)

    def test_stale_evidence(self):
        pkg = self.package()
        (self.root/'A.txt').write_text('altered')
        self.assertEqual(self.dispatch(package=pkg)['status'],'pending_preflight')
        self.assertFalse(self.calls)

    def test_scope_drift(self):
        pkg = self.package()
        r = self.dispatch(('ok','{"heading.txt":"new"}'),('rate_limited',''),package=pkg)
        (self.root/'heading.txt').write_text('user edit')
        with self.assertRaises(ValueError):
            self.dispatch(resume=r['id'], package=pkg)
        self.assertEqual((self.root/'heading.txt').read_text(),'user edit')

    def test_rejected_no_write(self):
        pkg = self.package()
        r = self.dispatch(*[('ok','{"heading.txt":"bad"}'),('ok',REJECT)]*2,package=pkg)
        self.assertEqual(r['status'],'rejected')
        self.assertEqual((self.root/'heading.txt').read_text(),'old')

    def test_governed_lifecycle(self):
        import base64
        import time
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        pkg = self.package()
        first = self.dispatch(('ok','{"heading.txt":"new"}'),('ok',PASS),package=pkg)
        self.assertEqual(first['status'],'pending_evidence')
        self.assertEqual((self.root/'heading.txt').read_bytes(),b'new')
        self.assertIn('old', self.calls[-1][1])
        self.observe('B')
        self.observe('CLOSE')
        again = dict(resume=first['id'], package=pkg)
        self.assertEqual(self.dispatch(**again)['status'],'pending_attestation')
        att = dict(task='heading',files=pkg['files'],claims={},
                   evidence=[v['source'] for v in pkg['proofs'].values()])
        with o.closing(o.harness.db(self.root)) as db:
            statement = o.attestation.statement(db,self.root,att)
        trust = {}
        for role in o.attestation.ROLES:
            key = Ed25519PrivateKey.generate()
            trust[role] = dict(role=role,public_key=base64.b64encode(key.public_key().public_bytes_raw()).decode())
            now = int(time.time())
            claim = dict(principal=role,issued=now-1,expires=now+120)
            msg = json.dumps(dict(claim,role=role,result='PASS',statement=statement),
                             sort_keys=True,separators=(',',':')).encode()
            att['claims'][role] = dict(claim,signature=base64.b64encode(key.sign(msg)).decode())
        roster = self.root.parent/'trust.json'
        roster.write_text(json.dumps(trust))
        os.environ['AGH_TRUST_ROSTER'] = str(roster)
        pkg['attestation'] = att
        self.assertEqual(self.dispatch(**again)['status'],'completed')
        self.assertEqual(len(self.calls),2)
        (self.root/'B.txt').write_text('stale')
        self.assertNotEqual(self.dispatch(**again)['status'],'completed')

    def test_process_crash(self):
        import subprocess
        script = """
import orchestrator as o, os
def crash(*args):
    os._exit(12)
o.run_task('Fix heading', o.Path(os.environ['HOME'])/'project', runner=crash)
"""
        proc = subprocess.run([sys.executable,'-B','-c',script],cwd=o.BASE,timeout=10)
        self.assertEqual(proc.returncode,12)
        prior = o.inspect_task(self.root,None)
        self.assertEqual(prior['status'],'executing')
        with self.assertRaises(ValueError):
            self.dispatch()
        o.inspect_task(self.root,prior['id'])
        r = self.dispatch(('ok','draft'),('ok',PASS),resume=prior['id'])
        self.assertEqual(r['id'],prior['id'])
        self.assertEqual(r['status'],'reviewed_proposal')

    def test_review_timeout_recovery(self):
        prior = self.dispatch(('ok','draft'), ('timeout',''))
        self.assertEqual(prior['status'],'reconcile')
        o.inspect_task(self.root,prior['id'])
        result = self.dispatch(('ok',PASS),resume=prior['id'])
        self.assertEqual(result['primary_output'],'draft')
        self.assertEqual(len(self.calls),3)

    def test_cli_blocked(self):
        import subprocess
        cmd = [sys.executable,'-I','-B',str(o.BASE/'orchestrator.py'),'--task','Fix heading']
        for provider in o.ORDER:
            cmd.extend(['--exclude',provider])
        result = subprocess.run(cmd,cwd=self.root,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'],'BLOCKED')

    def test_outside_scope(self):
        pkg = self.package()
        r = self.dispatch(('ok','{"../wrong":"text"}'),('ok',PASS),package=pkg)
        self.assertEqual(r['status'],'rejected')
        self.assertFalse((self.root.parent/'wrong').exists())
        self.assertEqual((self.root/'heading.txt').read_bytes(),b'old')

    def test_quota_recovery(self):
        r = self.dispatch(*[('rate_limited','')]*3)
        done = self.dispatch(('ok','draft'),('ok',PASS),resume=r['id'])
        self.assertEqual(done['primary'],'claude')
        self.assertEqual(r['id'],done['id'])

    def test_no_governance_bypass(self):
        pkg = self.package()
        pkg['record']['contract']['impact'] = ['production']
        with self.assertRaises(ValueError):
            self.dispatch(package=pkg)
        self.assertFalse(self.calls)

    def test_environment(self):
        with patch.dict(os.environ, OPENAI_API_KEY='fixture', ANTHROPIC_API_KEY='x', GEMINI_API_KEY='x'):
            self.assertFalse(set(o.API_KEY_VARS).intersection(o.isolated_env()))
            self.assertEqual(os.getenv('OPENAI_API_KEY'), 'fixture')


PASS = json.dumps(dict(verdict='approve', findings=[], evidence='checked requested heading'))
REJECT = json.dumps(dict(verdict='reject', findings=['missing heading'], evidence='line 1'))

if __name__ == '__main__':
    unittest.main()
