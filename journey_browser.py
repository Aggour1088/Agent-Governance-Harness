"""Opt-in browser test for an explicitly authorized local primary target."""
from urllib.parse import urlsplit
import os
import shutil
import uuid
from engine import digest

def exercise(root,s,path,report):
    from playwright.sync_api import sync_playwright, Error
    url=urlsplit(s['entry'])
    if url.scheme!='http' or url.hostname!='127.0.0.1' or not url.port or url.username or url.password:
        raise ValueError('Use an explicitly authorized IPv4 loopback HTTP origin')
    origin='http://127.0.0.1:'+str(url.port)
    if s['entry'].split('/',3)[:3]!=origin.split('/'):raise ValueError('Invalid entry')
    out=root/'.agh-private'
    if out.is_symlink() or out.resolve().parent!=root:raise ValueError('Invalid local capture directory')
    out.mkdir(mode=0o700,exist_ok=True)
    folder=out/uuid.uuid4().hex
    folder.mkdir(mode=0o700)
    blocked=[]
    seen={}
    with sync_playwright() as pw:
        exe=shutil.which('google-chrome') or shutil.which('chromium')
        browser=pw.chromium.launch(executable_path=exe,headless=True)
        try:
            ctx=browser.new_context(service_workers='block',accept_downloads=False,
                 viewport={'width':s.get('width',1280),'height':800})
            def intercept(route):
                req=route.request
                if req.method!='GET' or not req.url.startswith(origin+'/'):
                    blocked.append(True)
                    return route.abort()
                return route.continue_()
            ctx.route('**/*',intercept)
            ctx.route_web_socket('**/*',lambda ws:ws.close())
            page=ctx.new_page()
            page.set_default_timeout(2500)
            def capture(n):
                blob=page.screenshot(full_page=True,animations='disabled',timeout=5000)
                shot=folder/(str(n)+'.png')
                shot.write_bytes(blob)
                report['proof'][shot.relative_to(root).as_posix()]=digest(blob)
            def visible(selector):
                loc=page.locator(selector)
                loc.wait_for(state='visible')
                return loc
            def require(condition,message):
                if not condition:raise ValueError(message)
            def role():
                require(visible(s['role_selector']).inner_text().strip()==s['role'],'role mismatch')
                require(page.url.startswith(origin+'/'),'unexpected origin')
                require(len(ctx.pages)==1 and not blocked,'unsupported request or popup')
            n=0
            try:
                response=page.goto(s['entry'],wait_until='domcontentloaded',timeout=8000)
                require(response and response.ok and page.url==s['entry'],'entry mismatch')
                role()
                capture(0)
                for n,step in enumerate(s['steps'],1):
                    role()
                    if 'click' in step:
                        button=visible(step['click'])
                        require(button.is_enabled(),'blocked action')
                        button.click()
                    loc=visible(step['selector'])
                    if step.get('same_as'):
                        require(loc.inner_text().strip()==seen[step['same_as']],'cross-screen mismatch')
                    require(loc.inner_text().strip()==step['equals'],'unexpected visible result')
                    if 'remember' in step:seen[step['remember']]=loc.inner_text().strip()
                    if 'path' in step:require(urlsplit(page.url).path==step['path'],'wrong destination')
                    require(page.locator('html').evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),'horizontal overflow')
                    role()
                    capture(n)
                role()
            except (Error,ValueError,KeyError) as exc:
                reason=str(exc) if isinstance(exc,ValueError) else 'unavailable control, navigation or capture'
                report['findings'].append(dict(path=path,step=n,reason=reason,classification='observed',
                    code='consistency' if reason=='cross-screen mismatch' else 'journey'))
                try:role();capture('failed')
                except (Error,ValueError):pass
        finally:browser.close()
