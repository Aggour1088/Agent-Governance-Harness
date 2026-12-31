"""Subscription CLI adapters. Providers propose text, only the host applies edits."""
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

API_KEY_VARS = ('OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'GEMINI_API_KEY', 'GOOGLE_API_KEY')
AUTH = {'claude': ['claude', 'auth', 'status', '--json'],
        'codex': ['codex', 'login', 'status'],
        'antigravity': ['agy', 'login', '--status']}

# Providers receive context as data. No worker needs shell, connectors or plugins.
CODEX_OFF = ('apps', 'plugins', 'remote_plugin', 'hooks', 'shell_tool', 'unified_exec',
             'code_mode_host', 'browser_use', 'computer_use', 'image_generation',
             'multi_agent', 'goals', 'memories', 'view_image', 'sleep_tool',
             'tool_suggest', 'skill_search', 'skill_mcp_dependency_install')
CODEX_TOOLS = {'functions', 'request_user_input'}  # a prompt nobody can answer, no effects
AGY_TOOLS = {'finish', 'update_steps', 'search_web'}  # no local or remote writes
AGY_SETTINGS = dict(useG1Credits=False, modelProvider='', toolPermission='strict',
                    statusLine=dict(enabled=False), title=dict(enabled=False),
                    permissions=dict(deny=[a+'(*)' for a in
                        ('command','read_file','write_file','read_url','execute_url','mcp')]))


def executable(agent, workspace):
    """Use installed official binaries. Never send arguments through cmd.exe."""
    value = shutil.which(AUTH[agent][0], path=os.environ.get('PATH', ''))
    if not value and agent == 'antigravity':
        p = Path.home()/'.gemini/bin'/('agy.exe' if os.name == 'nt' else 'agy')
        value = str(p) if p.is_file() else None
    if not value:
        return None
    p = Path(value).resolve()
    if os.name == 'nt' and p.suffix.lower() in ('.cmd', '.bat', '.ps1'):
        # The npm distribution includes the same official native CLI. Refuse
        # unknown wrappers instead of interpreting shell syntax or quoted TOML.
        matches = list((p.parent/'node_modules/@openai/codex').glob(
            'node_modules/@openai/codex-win32-*/vendor/*/bin/codex.exe')) if agent == 'codex' else []
        if len(matches) != 1:
            return None
        p = matches[0].resolve()
    return str(p) if p.is_absolute() and not p.is_relative_to(workspace.resolve()) else None


def codex_options(exe, scratch, timeout):
    """Supported per-invocation overrides. User config is ignored by the caller.

    The model catalog selects code execution and sub-agents regardless of feature
    flags, so a restricted copy of the installed CLI's own catalog is supplied.
    """
    code, out, _ = run([exe, 'debug', 'models'], scratch, '', min(timeout, 30))
    catalog = json.loads(out) if code == 0 else None
    if not isinstance(catalog, dict) or not catalog.get('models'):
        raise ValueError('Cannot read the Codex model catalog')
    for model in catalog['models']:
        model.update(tool_mode='direct', multi_agent_version=None, apply_patch_tool_type=None,
                     shell_type='disabled', experimental_supported_tools=[],
                     supports_search_tool=False, input_modalities=['text'])
    path = scratch/'catalog.json'
    path.write_text(json.dumps(catalog), encoding='utf8')
    args = ['-c', 'forced_login_method="chatgpt"', '-c', 'model_provider="openai"',
            '-c', 'approval_policy="never"', '-c', 'sandbox_mode="read-only"',
            '-c', 'web_search="disabled"', '-c', 'notify=[]',
            '-c', 'skills.include_instructions=false',
            '-c', 'model_catalog_json='+json.dumps(str(path))]
    for feature in CODEX_OFF:
        args += ['-c', 'features.'+feature+'=false']
    return args


def codex_exec(options, last):
    return [*options, 'exec', '--sandbox', 'read-only', '--ephemeral', '--ignore-user-config',
            '--ignore-rules', '--skip-git-repo-check', '--json', '-o', str(last), '-']


def offered_tools(body):
    """Every tool name anywhere in a model request."""
    names = set()
    def walk(node):
        if isinstance(node, dict):
            for tool in node.get('tools') or []:
                names.add(str(tool.get('name') or tool.get('type')))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(body)
    return names


def codex_surface(exe, options, scratch, timeout):
    """Observe the effective tools with a loopback stand-in for the model.

    No inference, credential or quota is used. Runs before every real request.
    """
    seen = []

    class Capture(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers['content-length']))))
            self.send_response(200)
            self.send_header('content-type', 'text/event-stream')
            self.end_headers()
            done = dict(type='response.completed', response=dict(id='probe', usage=dict(
                input_tokens=0, output_tokens=0, total_tokens=0)))
            self.wfile.write(('event: response.completed\ndata: '+json.dumps(done)+'\n\n').encode())

        def do_GET(self):
            self.send_error(404)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(('127.0.0.1', 0), Capture) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            stand_in = ['-c', 'model_provider="probe"', '-c',
                        'model_providers.probe={name="probe",wire_api="responses",'
                        'base_url="http://127.0.0.1:%d/v1"}' % server.server_port]
            run([exe, *codex_exec([*options, *stand_in], scratch/'probe')], scratch,
                'probe', min(timeout, 60))
        finally:
            server.shutdown()
    names = set().union(*map(offered_tools, seen))
    if not names:  # an unrecognised request format must not read as confinement
        raise ValueError('Codex tool surface was not observed')
    return names


def events(text):
    return [x for x in (json.loads(line) for line in text.splitlines()
                        if line.lstrip().startswith('{')) if isinstance(x, dict)]


def antigravity_billing_safe():
    """A user setting must not route requests to a billed cloud project or key."""
    path = Path.home()/'.gemini/antigravity-cli/settings.json'
    if not path.exists():
        return True
    try:
        data = json.loads(path.read_text(encoding='utf8'))
        return not any(data.get(k) for k in ('gcp', 'modelProvider', 'enterprise'))
    except (OSError, ValueError, AttributeError):
        return False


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
        # Current CLI exposes authentication, not a plan label. Billing control
        # is imposed separately with supported per-session settings below.
        return bool(re.fullmatch(r'Signed in as \S+ \(Google OAuth\)\.', text.strip()) or
                    (re.search(r'(?im)^\s*(?:plan|subscription|tier)\s*:\s*Google AI Pro\s*$', text)
                     and re.search(r'(?im)^\s*(?:signed|logged) in as\s+\S+', text)))
    try:
        x = json.loads(text)
        return (isinstance(x, dict) and x.get('loggedIn') is True and
                x.get('authMethod') == 'claude.ai' and x.get('apiProvider') == 'firstParty'
                and x.get('subscriptionType') in ('max', 'pro'))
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
    exe = executable(agent, workspace)
    if not exe:
        return 'unsupported', ''
    try:
        code, out, err = run([exe,*auth[1:]], workspace, '', min(timeout, 15))
        if code or not authenticated(agent, (out+err).strip()):
            return 'auth_failure', ''
        if agent == 'antigravity' and not antigravity_billing_safe():
            return 'auth_failure', ''
        # Workers run in an empty folder: no project config, instructions or files.
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            scratch = Path(d)
            last = scratch/'answer'
            if agent == 'codex':
                try:
                    options = codex_options(exe, scratch, timeout)
                    if codex_surface(exe, options, scratch, timeout) - CODEX_TOOLS:
                        return 'isolation_unavailable', ''
                except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired):
                    return 'isolation_unavailable', ''
                args = codex_exec(options, last)
            elif agent == 'claude':
                args = ['-p','--safe-mode','--tools','','--strict-mcp-config',
                        '--disable-slash-commands','--no-session-persistence',
                        '--permission-mode','dontAsk','--output-format','stream-json','--verbose']
            else:
                settings = scratch/'settings.json'
                settings.write_text(json.dumps(AGY_SETTINGS), encoding='utf8')
                args = ['--no-server','--disable-slash-commands','--settings',str(settings),
                        '--input-format','stream-json','--output-format','stream-json']
                prompt = json.dumps(dict(event='user',message=dict(content=prompt))) + '\n'
            code, out, err = run([exe,*args], scratch, prompt, timeout)
            if agent == 'claude':
                stream = events(out)
                result = next((e for e in reversed(stream) if e.get('type') == 'result'), None)
                init = next((e for e in stream if e.get('subtype') == 'init'), None)
                if init and (init.get('tools') != [] or init.get('mcp_servers') != []
                             or init.get('apiKeySource') != 'none'):
                    return 'isolation_unavailable', ''
                if code or not result or result.get('is_error') is not False \
                        or result.get('subtype') != 'success':
                    return classify_failure(str((result or {}).get('result') or err), code or 1), ''
                if not init:
                    return 'error', ''
                out = result.get('result')
            elif code:
                # Structured errors are on stdout; stderr also carries unrelated warnings.
                said = ' '.join(str(e.get('message') or e.get('error') or
                                    (e.get('result') or {}).get('error') or '')
                                for e in events(out)
                                if e.get('type') in ('error', 'turn.failed')
                                or e.get('event') in ('error', 'result')).strip()
                return classify_failure(said or err or out, code), ''
            elif agent == 'codex':
                # Any executed item other than text means confinement did not hold.
                kinds = {e['item'].get('type') for e in events(out)
                         if isinstance(e.get('item'), dict)}
                if kinds - {'agent_message', 'reasoning', 'error'}:
                    return 'permission_restricted', ''
                out = last.read_text(encoding='utf8') if last.is_file() else ''
            else:
                stream = events(out)
                if not stream or stream[-1].get('event') != 'result' or any(
                        e.get('event') == 'error' for e in stream):
                    return 'error',''
                steps = {}
                for e in stream:
                    step = e.get('step_update') or {}
                    if step.get('step_type') == 'tool':
                        steps[step.get('step_index')] = (step.get('tool_name'), step.get('state'))
                if any(state != 'ERROR' and name not in AGY_TOOLS for name, state in steps.values()):
                    return 'permission_restricted', ''
                result = stream[-1].get('result',{})
                if result.get('status') != 'SUCCESS':
                    return classify_failure(str(result.get('error','')), 1), ''
                out = result.get('response')
            if not isinstance(out,str) or not out.strip() or len(out.encode()) > 512000:
                return 'error',''
            return 'ok', out.strip()
    except subprocess.TimeoutExpired:
        return 'timeout',''
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return 'error',''


def unfence(text):
    """Return the JSON object in an answer that may carry a fence or a short preamble."""
    text = text.strip()
    if text.startswith('{') and text.endswith('}'):
        return text
    blocks = re.findall(r'(?ms)^```(?:json)?[ \t]*\n(.*?)\n```[ \t]*$', text)
    if len(blocks) == 1:
        return blocks[0]
    start = text.find('{')
    if start >= 0:
        try:
            end = json.JSONDecoder().raw_decode(text[start:])[1]
            if '{' not in text[start+end:]:
                return text[start:start+end]
        except ValueError:
            pass
    return text
