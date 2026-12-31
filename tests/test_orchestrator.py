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
        for replies in [[('ok','REJECT')], [('unsupported','')]*2, [('ok','')]*1, [('ok','APPROVE')]]:
            r = self.dispatch(('ok','draft'), *replies)
            self.assertEqual(r['status'], 'pending_review')
            self.assertFalse(r['clearance'])

    def test_retry_review_only(self):
        first = self.dispatch(('ok','draft'), ('rate_limited',''), ('error',''))
        final = self.dispatch(('ok', PASS), resume=first['id'])
        self.assertEqual(final['status'], 'reviewed_proposal')
        self.assertEqual([a for a,_,_ in self.calls], ['claude','antigravity','codex','antigravity'])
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

    def test_reviewer_fallback(self):
        r = self.dispatch(('rate_limited',''), ('rate_limited',''), ('ok','draft'))
        self.assertEqual(r['status'], 'pending_review')
        later = self.dispatch(('ok', PASS), resume=r['id'], exclude=['claude'])
        self.assertEqual((later['primary'], later['reviewer'], later['lead']),
                         ('codex', 'antigravity', 'claude'))
        self.assertEqual(later['status'], 'reviewed_proposal')

    def test_evidence_list(self):
        for evidence, expected in ([['seen line 1'], 'approve'], [[], None], [['', 'x'], None]):
            self.assertEqual(o.verdict(json.dumps(dict(verdict='approve', findings=[],
                                                       evidence=evidence))), expected)

    def test_fenced_review(self):
        r = self.dispatch(('ok','draft'), ('ok', '```json\n'+PASS+'\n```'))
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

    def adapter(self, name, stream, tools=()):
        import agent_cli as cli
        line = {'codex':'Logged in using ChatGPT',
                'antigravity':'Signed in as fixture (Google OAuth).',
                'claude':json.dumps(dict(loggedIn=True, authMethod='claude.ai',
                                         subscriptionType='pro', apiProvider='firstParty'))}[name]
        def fake(cmd, cwd, message, timeout):
            if cmd[1:3] == ['debug','models']:
                return 0,'{"models":[{"slug":"fixture","tool_mode":"code_mode_only"}]}',''
            if not message:
                return 0,line,''
            self.assertNotIn('hello',cmd)
            self.assertNotEqual(Path(cwd).resolve(), self.root)
            if name=='codex':
                self.assertEqual(cmd[cmd.index('--sandbox')+1],'read-only')
                self.assertIn('--ignore-user-config',cmd)
                Path(cmd[cmd.index('-o')+1]).write_text('yes')
            if name=='claude':
                self.assertIn('--safe-mode',cmd)
                self.assertEqual(cmd[cmd.index('--tools')+1],'')
            if name=='antigravity':
                settings = json.loads(Path(cmd[cmd.index('--settings')+1]).read_text())
                self.assertFalse(settings['useG1Credits'])
                self.assertIn('mcp(*)', settings['permissions']['deny'])
                self.assertEqual(json.loads(message)['message']['content'],'hello')
            return 0,'\n'.join(map(json.dumps,stream)),''
        with patch.object(cli.shutil,'which',return_value=sys.executable), patch.object(cli,'run',fake), \
                patch.object(cli,'executable',return_value=sys.executable), \
                patch.object(cli,'codex_surface',return_value=set(tools)):
            return cli.invoke_cli(name,'hello',self.root,30)

    def test_auth(self):
        import agent_cli as cli
        for name in o.ORDER:
            self.assertFalse(cli.authenticated(name,'not logged in'))
        self.assertFalse(cli.authenticated('claude',json.dumps(dict(loggedIn=True,
            authMethod='api_key', subscriptionType='max', apiProvider='firstParty'))))

    def test_adapters_accept_confined_runs(self):
        streams = dict(codex=[dict(type='item.completed',item=dict(type='agent_message'))],
            claude=[dict(type='system',subtype='init',tools=[],mcp_servers=[],apiKeySource='none'),
                    dict(type='result',subtype='success',is_error=False,result='yes')],
            antigravity=[dict(event='step_update',step_update=dict(step_type='tool',step_index=1,
                              tool_name='read_file',state='ERROR')),
                         dict(event='result',result=dict(status='SUCCESS',response='yes'))])
        for name, stream in streams.items():
            self.assertEqual(self.adapter(name,stream), ('ok','yes'), name)

    def test_adapters_refuse_unconfined_runs(self):
        result = dict(type='result',subtype='success',is_error=False,result='yes')
        for init in (dict(tools=['Bash'],mcp_servers=[],apiKeySource='none'),
                     dict(tools=[],mcp_servers=[],apiKeySource='ANTHROPIC_API_KEY')):
            self.assertEqual(self.adapter('claude',[dict(init,type='system',subtype='init'),result])[0],
                             'isolation_unavailable')
        self.assertEqual(self.adapter('codex',[],tools={'exec'})[0], 'isolation_unavailable')
        self.assertEqual(self.adapter('codex',[dict(type='item.completed',
            item=dict(type='mcp_tool_call'))])[0], 'permission_restricted')
        self.assertEqual(self.adapter('antigravity',[dict(event='step_update',step_update=dict(
            step_type='tool',step_index=1,tool_name='schedule',state='DONE')),
            dict(event='result',result=dict(status='SUCCESS',response='yes'))])[0],
            'permission_restricted')

    def test_structured_limit_despite_warnings(self):
        import agent_cli as cli
        stream = json.dumps(dict(type='turn.failed', error=dict(message="You've hit your usage limit.")))
        def fake(cmd, cwd, message, timeout):
            if cmd[1:3] == ['debug','models']:
                return 0,'{"models":[{"slug":"fixture"}]}',''
            return (0,'Logged in using ChatGPT','') if not message else (1,stream,'ERROR skill failed to load')
        with patch.object(cli,'run',fake), patch.object(cli,'executable',return_value=sys.executable), \
                patch.object(cli,'codex_surface',return_value=set()):
            self.assertEqual(cli.invoke_cli('codex','hello',self.root,30), ('rate_limited',''))

    def test_unfence(self):
        import agent_cli as cli
        for text in ('{"a":1}', '```json\n{"a":1}\n```', 'Here it is:\n```json\n{"a":1}\n```\nDone.',
                     'Result: {"a":1}'):
            self.assertEqual(json.loads(cli.unfence(text)), {'a':1}, text)
        with self.assertRaises(ValueError):
            json.loads(cli.unfence('{"a":1} or {"a":2}?'))

    def test_offered_tools(self):
        import agent_cli as cli
        body = dict(tools=[], input=[dict(tools=[dict(name='functions',tools=[dict(name='exec')])])])
        self.assertEqual(cli.offered_tools(body), {'functions','exec'})

    def automate(self, plan, *replies, status='PASS', tests=None):
        import auto
        checks = lambda *keys: dict((k, dict(status=status if k[0]!='A' else 'PASS',
                                              observation='fixture '+k)) for k in keys)
        answers = [('ok', json.dumps(dict(plan, checks=checks(*['A%d'%i for i in range(1,7)])))),
                   *replies,
                   ('ok', json.dumps(dict(checks=checks(*[p+str(i) for p in ('B','CLOSE')
                                                          for i in range(1,7)]))))]
        stream = iter(answers)
        def runner(agent, prompt, workspace, timeout, read_only):
            self.calls.append((agent, prompt, read_only))
            return next(stream)
        if tests:
            (self.root/'tests').mkdir()
            (self.root/'tests/test_it.py').write_text(tests)
        return auto.ask('Fix the heading', self.root, runner=runner)

    CHANGE = dict(intent='change', files=['heading.txt'], impact=['local-reversible'])

    def test_plain_request(self):
        (self.root/'heading.txt').write_bytes(b'old')
        r = self.automate(self.CHANGE, ('ok','{"heading.txt":"new"}'), ('ok',PASS))
        self.assertEqual(r['status'], 'pending_attestation', r.get('issues'))
        self.assertFalse(r['clearance'])
        self.assertEqual((self.root/'heading.txt').read_bytes(), b'new')
        self.assertNotEqual(r['verifier'], r['primary'])

    def test_plain_request_unverified(self):
        (self.root/'heading.txt').write_bytes(b'old')
        r = self.automate(self.CHANGE, ('ok','{"heading.txt":"new"}'), ('ok',PASS), status='UNVERIFIED')
        self.assertEqual(r['status'], 'pending_evidence')
        self.assertTrue(r['issues'])

    def test_failed_tests_restore(self):
        (self.root/'heading.txt').write_bytes(b'old')
        r = self.automate(self.CHANGE, ('ok','{"heading.txt":"new"}'), ('ok',PASS), tests=
            'import pathlib, unittest\nclass T(unittest.TestCase):\n    def test(self):\n'
            '        self.assertEqual(pathlib.Path("heading.txt").read_text(), "old")\n')
        self.assertEqual(r['status'], 'rolled_back')
        self.assertEqual((self.root/'heading.txt').read_bytes(), b'old')

    def test_instruction_files_are_context_only(self):
        (self.root/'heading.txt').write_bytes(b'old')
        (self.root/'AGENTS.md').write_text('Keep it short.')
        r = self.automate(dict(self.CHANGE, files=['heading.txt','AGENTS.md']),
                          ('ok','{"heading.txt":"new"}'), ('ok',PASS))
        self.assertEqual(r['status'], 'pending_attestation', r.get('issues'))

    def test_line_endings_preserved(self):
        (self.root/'heading.txt').write_bytes(b'old\r\nkeep\r\n')
        r = self.automate(self.CHANGE, ('ok', json.dumps({'heading.txt':'new\nkeep\n'})), ('ok',PASS))
        self.assertEqual(r['status'], 'pending_attestation', r.get('issues'))
        self.assertEqual((self.root/'heading.txt').read_bytes(), b'new\r\nkeep\r\n')

    def test_verifier_unavailable_then_continue(self):
        import auto
        (self.root/'heading.txt').write_bytes(b'old')
        ok = dict((k+str(i), dict(status='PASS', observation='fixture')) for k in ('A','B','CLOSE')
                  for i in range(1,7))
        replies = iter([('ok', json.dumps(dict(self.CHANGE, checks=ok))),
                        ('ok','{"heading.txt":"new"}'), ('ok',PASS),
                        ('rate_limited',''), ('rate_limited','')])
        first = auto.ask('Fix the heading', self.root, runner=lambda *a: next(replies))
        self.assertEqual(first['status'], 'pending_evidence')
        self.assertIn('not yet inspected', first['issues'][0])
        def later(*args):
            return 'ok', json.dumps(dict(checks=ok))
        done = auto.proceed(self.root, runner=later)
        self.assertEqual(done['status'], 'pending_attestation', done.get('issues'))
        self.assertEqual((self.root/'heading.txt').read_bytes(), b'new')

    def test_existing_failure_is_not_blamed_on_change(self):
        (self.root/'heading.txt').write_bytes(b'old')
        r = self.automate(self.CHANGE, ('ok','{"heading.txt":"new"}'), ('ok',PASS), tests=
            'import unittest\nclass T(unittest.TestCase):\n    def test(self): self.fail()\n')
        self.assertNotEqual(r['status'], 'rolled_back')
        self.assertEqual((self.root/'heading.txt').read_bytes(), b'new')

    def test_secrets_are_not_offered(self):
        import auto
        for name in ('.env', '.env.local', 'key.pem', 'config/credentials.json', 'app.py'):
            (self.root/name).parent.mkdir(exist_ok=True)
            (self.root/name).write_text('x')
        self.assertEqual(auto.inventory(self.root, 'fix'), ['app.py'])

    def test_read_only_never_writes(self):
        import auto
        (self.root/'heading.txt').write_bytes(b'old')
        replies = iter([('ok','{"heading.txt":"new"}'), ('ok',PASS)])
        r = auto.ask('Check the heading', self.root, runner=lambda *a: next(replies), read_only=True)
        self.assertEqual(r['status'], 'reviewed_proposal')
        self.assertEqual((self.root/'heading.txt').read_bytes(), b'old')

    def test_high_impact_stays_proposal(self):
        (self.root/'heading.txt').write_bytes(b'old')
        r = self.automate(dict(self.CHANGE, impact=['money']), ('ok','draft'), ('ok',PASS))
        self.assertEqual(r['status'], 'reviewed_proposal')
        self.assertIn('governance', r['withheld'])
        self.assertEqual((self.root/'heading.txt').read_bytes(), b'old')

    def test_continue_after_interruption(self):
        import auto
        prior = self.dispatch(('ok','draft'), ('timeout',''))
        self.assertEqual(prior['status'], 'reconcile')
        def runner(*args):
            return 'ok', PASS
        self.assertEqual(auto.proceed(self.root, runner=runner)['status'], 'reviewed_proposal')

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
        r = self.dispatch(('ok','{"heading.txt":"new"}'),('error',''),package=pkg)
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
