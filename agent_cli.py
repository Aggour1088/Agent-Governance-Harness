"""Subscription CLI adapters. Providers propose text, only the host applies edits."""
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

API_KEY_VARS = ('OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'GEMINI_API_KEY', 'GOOGLE_API_KEY')
AUTH = {'claude': ['claude', 'auth', 'status', '--json'],
        'codex': ['codex', 'login', 'status'],
        'antigravity': ['agy', 'login', '--status']}


def isolated_env():
    allowed = {'PATH','PATHEXT','HOME','USERPROFILE','SYSTEMROOT','WINDIR','COMSPEC',
               'APPDATA','LOCALAPPDATA','PROGRAMFILES','TEMP','TMP','TMPDIR',
               'LANG','LC_ALL','HOMEDRIVE','HOMEPATH','XDG_RUNTIME_DIR'}
    return {k:v for k,v in os.environ.items() if k.upper() in allowed}


def classify_failure(output, returncode):
    if returncode == 0:
        return 'ok' if output.strip() else 'error'
    for pattern, status in [
        (r'permission denied|not allowed|sandbox.*blocked|\b403\b','permission_restricted'),
        (r'not logged in|unauthorized|invalid_api_key|authentication failed|\b401\b','auth_failure'),
        (r'hit your.*limit|usage limit|rate[_ ]limit|quota exceeded|\b429\b','rate_limited')]:
        if re.search(pattern, output, re.I):
            return status
    return 'error'


def authenticated(agent, text):
    if agent == 'codex':
        return text.strip() == 'Logged in using ChatGPT'
    if agent == 'antigravity':
        return bool(re.search(r'(?im)^\s*(?:plan|subscription|tier)\s*:\s*Google AI Pro\s*$', text)
                    and re.search(r'(?im)^\s*(?:signed|logged) in as\s+\S+', text))
    try:
        x = json.loads(text)
        return (isinstance(x, dict) and x.get('loggedIn') is True and
                x.get('authMethod') == 'claude.ai' and x.get('apiProvider') == 'firstParty'
                and x.get('subscriptionType') == 'max')
    except ValueError:
        return False


def run(cmd, cwd, prompt, timeout):
    with subprocess.Popen(cmd, cwd=cwd, env=isolated_env(), stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          start_new_session=os.name=='posix') as proc:
        try:
            stdout, stderr = proc.communicate(prompt.encode(), timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            if os.name == 'nt':
                tool = Path(os.environ['SystemRoot']) / 'System32/taskkill.exe'
                try:
                    subprocess.run([str(tool), '/PID', str(proc.pid), '/T', '/F'],
                                   capture_output=True, timeout=10)
                finally:
                    proc.kill()
            else:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            raise
        return proc.returncode, stdout.decode('utf8','replace'), stderr.decode('utf8','replace')


def invoke_cli(agent, prompt, workspace, timeout, read_only=True):
    if not read_only or agent not in AUTH:
        return 'unsupported', ''
    auth = AUTH[agent]
    # Never interpolate a task or a file into a Windows shell command.
    exe = shutil.which(auth[0], path=os.environ.get('PATH',''))
    if not exe or not Path(exe).is_absolute() or Path(exe).resolve().is_relative_to(workspace):
        return 'unsupported', ''
    try:
        code, out, err = run([exe,*auth[1:]], workspace, '', min(timeout, 15))
        if code or not authenticated(agent, (out+err).strip()):
            return 'auth_failure', ''
        with tempfile.TemporaryDirectory() as d:
            last = Path(d)/'answer'
            if agent == 'codex':
                args = ['exec','--sandbox','read-only','--ephemeral','-c','forced_login_method="chatgpt"',
                        '-c','model_provider="openai"','-c','approval_policy="never"',
                        '-c','mcp_servers={}','-o',str(last),'-']
            elif agent == 'claude':
                args = ['-p','--tools','','--strict-mcp-config','--no-session-persistence',
                        '--permission-mode','dontAsk','--output-format','json']
            else:
                args = ['--mode','plan','--no-server','--disable-slash-commands',
                        '--input-format','stream-json','--output-format','stream-json']
                prompt = json.dumps(dict(event='user',message=dict(content=prompt))) + '\n'
            code, out, err = run([exe,*args], workspace, prompt, timeout)
            if code:
                return classify_failure(err or out, code), ''
            if agent == 'codex':
                out = last.read_text(encoding='utf8') if last.is_file() else ''
            if agent == 'antigravity':
                events = [json.loads(line) for line in out.splitlines() if line.strip()]
                if not events or events[-1].get('event') != 'result' or any(
                        e.get('event') == 'error' for e in events):
                    return 'error',''
                out = events[-1].get('result',{}).get('response')
            if agent == 'claude':
                data = json.loads(out)
                if data.get('is_error') is not False or data.get('subtype') != 'success':
                    return classify_failure(str(data.get('result','')),1), ''
                out = data.get('result')
            if not isinstance(out,str) or not out.strip() or len(out.encode()) > 512000:
                return 'error',''
            return 'ok', out.strip()
    except subprocess.TimeoutExpired:
        return 'timeout',''
    except (OSError, ValueError, AttributeError):
        return 'error',''
