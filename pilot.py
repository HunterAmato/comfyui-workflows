#!/usr/bin/env python3
"""pilot.py: run one of these workflows on a ComfyUI server from a script or an agent. Standard library only.

  python pilot.py list  "02 Ad Resizer/Ad Resizer - image lane (API).json"
  python pilot.py run   "02 Ad Resizer/Ad Resizer - image lane (API).json" \\
         -s "Source image=ads/hero.png" -s "Target ratio=9:16" -s "Scene description=A bright empty kitchen"
  python pilot.py run   <api.json> -s ... --sweep "Target ratio=9:16|1:1|4:5" --prefix client/spring --download out/
  python pilot.py chain <recipe.json> -s "source=hero.png" --prefix client/spring

Controls are named in controls.json, next to each API export. A control is addressed by its key (usually the node title).
Anything else in the graph can be set as "Node title.input=value" or "node_id.input=value".
A local path given for an image or video control is uploaded to the server's input folder first.
A control name may be shortened to any unique beginning. Names that contain "=" work in full: the longest listed name that
the argument starts with is taken as the name.
Text a graph reports (for example, a lighting brief) is printed as "report: Title = text".
--require "Title=text" turns a report into a condition and exits 5 if that condition is unmet.
--min-ram is checked immediately before every submission, in sweeps and recipes too. Nothing is queued below the limit.
Exit codes: 0 done, 2 the server refused the graph, 3 a run failed, 4 bad arguments or not enough free memory,
5 the run finished but a required report did not match.

Copyright Amato Consulting. Source-available for noncommercial use under the PolyForm Noncommercial License 1.0.0 (see LICENSE).
"""
import argparse, json, mimetypes, os, sys, time, urllib.error, urllib.parse, urllib.request, uuid


def die(msg):
    print(msg); sys.exit(4)


def http(url, data=None, headers=None, timeout=60):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def jget(server, path):
    return json.loads(http(server + path))


def load(api_path):
    api = json.load(open(api_path, encoding='utf-8'))
    man = os.path.join(os.path.dirname(os.path.abspath(api_path)), 'controls.json')
    if not os.path.exists(man):
        die('controls.json not found next to %s' % api_path)
    files = json.load(open(man, encoding='utf-8'))['files']
    name = os.path.basename(api_path)
    if name not in files:
        die('%s is not listed in controls.json (listed: %s)' % (name, ', '.join(files)))
    return api, files[name]


def find_control(m, key):
    k = key.strip().lower()
    exact = [c for c in m['controls'] if c['key'].lower() == k]
    if exact: return exact[0]
    start = [c for c in m['controls'] if c['key'].lower().startswith(k)]
    if len(start) == 1: return start[0]
    part = [c for c in m['controls'] if k in c['key'].lower()]
    if len(part) == 1: return part[0]
    if part: die('"%s" matches several controls: %s' % (key, '; '.join(c['key'] for c in part)))
    return None


def cast(text, like, key=''):
    if isinstance(like, bool):
        t = text.strip().lower()
        if t in ('1', 'true', 'yes', 'on'): return True
        if t in ('0', 'false', 'no', 'off'): return False
        die('"%s" wants true or false; got %r' % (key, text))
    if isinstance(like, (int, float)):
        try:
            return int(text) if isinstance(like, int) and float(text) == int(float(text)) and '.' not in text else float(text)
        except ValueError:
            die('"%s" wants a number; got %r' % (key, text))
    return text


def split_kv(kv, m):
    """Split one -s argument into (name, value). A listed control name may itself contain "=", so the longest listed name that
    the argument starts with wins; otherwise the first "=" is the divider and everything after it, "=" included, is the value."""
    if isinstance(kv, (tuple, list)): return kv[0], str(kv[1])
    low = kv.lower()
    for key in sorted((c['key'] for c in (m or {}).get('controls', [])), key=len, reverse=True):
        if low.startswith(key.lower() + '='): return kv[:len(key)], kv[len(key) + 1:]
    if '=' not in kv: die('use -s "Control=value"; got %r' % kv)
    k, v = kv.split('=', 1)
    return k, v


def ram_ok(a, label):
    """Checked immediately before every real submission. Returns False, and says why, when free system memory is under --min-ram."""
    if not a.min_ram or a.dry_run: return True
    free = jget(a.server, '/system_stats')['system']['ram_free'] / 1e9
    if free >= a.min_ram: return True
    print('NOT QUEUED%s: only %.0f GB of system memory free; --min-ram asks for %.0f' % ((' (' + label + ')') if label else '', free, a.min_ram))
    return False


def upload(server, path, folder='pilot'):
    """Send a local file to the server's input folder. Returns the name to put in the loader."""
    b = uuid.uuid4().hex
    name = os.path.basename(path)
    ctype = mimetypes.guess_type(name)[0] or 'application/octet-stream'
    body = b''.join([
        ('--%s\r\nContent-Disposition: form-data; name="image"; filename="%s"\r\nContent-Type: %s\r\n\r\n' % (b, name, ctype)).encode(),
        open(path, 'rb').read(),
        ('\r\n--%s\r\nContent-Disposition: form-data; name="subfolder"\r\n\r\n%s' % (b, folder)).encode(),
        ('\r\n--%s\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--%s--\r\n' % (b, b)).encode()])
    r = json.loads(http(server + '/upload/image', body, {'Content-Type': 'multipart/form-data; boundary=' + b}, 600))
    return (r['subfolder'] + '/' if r.get('subfolder') else '') + r['name']


def apply(api, m, key, value, server, dry=False):
    c = find_control(m, key)
    if c is None:                                   # raw: "Node title.input" or "node_id.input"
        if '.' not in key: die('no control "%s". Run "list" to see them, or use "Node title.input=value".' % key)
        who, inp = key.rsplit('.', 1)
        ids = [who] if who in api else [i for i, n in api.items() if n['_meta']['title'].lower() == who.strip().lower()]
        if len(ids) != 1: die('"%s" names %d nodes' % (who, len(ids)))
        if inp not in api[ids[0]]['inputs']: die('node "%s" has no input "%s" (it has: %s)' % (who, inp, ', '.join(api[ids[0]]['inputs'])))
        old = api[ids[0]]['inputs'][inp]
        if isinstance(old, list): die('"%s" is fed by another node; set that node instead' % key)
        api[ids[0]]['inputs'][inp] = cast(value, old, key)
        return
    node = api[c['node']]['inputs']
    if c['type'] == 'choice':
        opts = c.get('options') or []
        hit = [o for o in opts if o.lower() == value.strip().lower()] or [o for o in opts if o.lower().startswith(value.strip().lower())] \
            or [o for o in opts if value.strip().lower() in o.lower()]
        if len(hit) != 1: die('"%s" is not one option of %s: %s' % (value, c['key'], ' | '.join(opts)))
        node['choice'] = hit[0]; node['index'] = opts.index(hit[0])
    elif c['type'] in ('image file', 'video file', 'audio file'):
        if os.path.isfile(value) and not dry: value = upload(server, value)
        node[c['input']] = value.replace('\\', '/')
    elif c['type'] == 'box':
        try: x, y, w, h = [int(v) for v in value.replace(' ', '').split(',')]
        except ValueError: die('"%s" wants four whole numbers, x,y,width,height; got %r' % (c['key'], value))
        node.update({'x': x, 'y': y, 'width': w, 'height': h})
    else:
        node[c['input']] = cast(value, c['default'], c['key'])


def show(m):
    for c in m['controls']:
        if c.get('internal'): continue
        d = json.dumps(c['default'], ensure_ascii=False)
        print('%-11s %s = %s%s' % (c['type'], c['key'], d if len(d) < 70 else d[:67] + '..."', ('   [' + ' | '.join(c['options']) + ']') if c.get('options') else ''))
    print('seeds:   ' + ', '.join('%s (%s)' % (s['title'], s['default']) for s in m['seeds']) if m['seeds'] else 'seeds:   set through the controls above')
    print('outputs: ' + ', '.join(' or '.join('output/' + z['default'] for z in o['prefix_nodes']) + ' (named by the graph)' if o.get('prefix_nodes') else 'output/' + o['filename_prefix'] for o in m['outputs']))
    if m.get('reports'): print('reports: ' + ', '.join(r['title'] for r in m['reports']) + '   (text the graph returns; usable with --require)')


def set_prefix(api, m, prefix, tag):
    """Put a folder in front of, and a tag behind, every output name. An output whose name is chosen inside the graph
    (QC Gate names its file by the verdict) lists the nodes that hold the candidate names; all of them are changed."""
    def name(base): return ((prefix.strip('/') + '/') if prefix else '') + base + (('_' + tag) if tag else '')
    for o in m['outputs']:
        if o.get('prefix_nodes'):
            for pn in o['prefix_nodes']: api[pn['node']]['inputs'][pn['input']] = name(pn['default'])
        else:
            api[o['node']]['inputs']['filename_prefix'] = name(o['filename_prefix'])


def check_require(reports, require, m):
    """Each requirement is "Report title=text". Compared without case or surrounding space. Returns the list of failures."""
    bad = []
    for req in require or []:
        if isinstance(req, str):
            if '=' not in req: die('use --require "Report title=text"; got %r' % req)
            k, want = req.split('=', 1)
        else:
            k, want = req
        hit = [t for t in reports if t.lower() == k.strip().lower()] or [t for t in reports if t.lower().startswith(k.strip().lower())]
        if len(hit) != 1:
            bad.append('%s: the graph returned no single report by that name (it returned: %s)' % (k, ', '.join(reports) or 'none')); continue
        got = reports[hit[0]].strip()
        if got.lower() != str(want).strip().lower(): bad.append('%s: wanted %r, got %r' % (hit[0], str(want).strip(), got))
    return bad


def run_one(a, api, m, sets, tag, label='', require=None):
    """Returns (exit code, output files, reports)."""
    api = json.loads(json.dumps(api))
    for kv in sets:
        k, v = split_kv(kv, m); apply(api, m, k, v, a.server, a.dry_run)
    if a.seed is not None:
        base = min((s['default'] for s in m['seeds']), default=0)
        for s in m['seeds']: api[s['node']]['inputs'][s['input']] = a.seed + (s['default'] - base)
    if a.prefix or tag: set_prefix(api, m, a.prefix, tag)
    if a.dry_run:
        print(json.dumps(api, indent=1)); return 0, [], {}
    if not ram_ok(a, label or tag): return 4, [], {}
    try:
        r = json.loads(http(a.server + '/prompt', json.dumps({'prompt': api, 'client_id': 'pilot'}).encode(), {'Content-Type': 'application/json'}))
    except urllib.error.HTTPError as e:
        err = json.loads(e.read() or b'{}')
        print('REFUSED: ' + str((err.get('error') or {}).get('message', e)))
        for nid, ne in (err.get('node_errors') or {}).items():
            print('  %s: %s' % (api.get(nid, {}).get('_meta', {}).get('title', nid), '; '.join('%s (%s)' % (x.get('message'), x.get('details')) for x in ne.get('errors', []))))
        return 2, [], {}
    pid = r['prompt_id']; print('queued %s%s' % (pid, (' [' + tag + ']') if tag else ''))
    if a.no_wait: return 0, [], {}
    t0 = time.time()
    while True:
        time.sleep(a.poll)
        h = jget(a.server, '/history/' + pid).get(pid)
        if h and ((h.get('status') or {}).get('completed') is not None or h.get('outputs')):
            break
        if time.time() - t0 > a.timeout: print('TIMEOUT after %d s; the job may still be running' % a.timeout); return 3, [], {}
    st = h.get('status') or {}
    if st.get('status_str') == 'error':
        for kind, d in st.get('messages') or []:
            if kind in ('execution_error', 'execution_interrupted'):
                print('FAILED at "%s": %s' % (api.get(str(d.get('node_id')), {}).get('_meta', {}).get('title', d.get('node_id')), d.get('exception_message', kind)))
        return 3, [], {}
    print('ran in %d s' % (time.time() - t0)); files = []; reports = {}
    for nid, out in (h.get('outputs') or {}).items():
        if out.get('text') is not None:                       # text a preview node shows: a verdict, a flag, a brief
            t = out['text']; t = ' '.join(str(x) for x in t) if isinstance(t, list) else str(t)
            reports[api.get(nid, {}).get('_meta', {}).get('title', nid)] = t.strip()
        for kind in ('images', 'video', 'videos', 'gifs', 'audio'):
            for f in out.get(kind, []) or []:
                if f.get('type') != 'output': continue
                rel = (f['subfolder'] + '/' if f.get('subfolder') else '') + f['filename']
                print('  output/' + rel); files.append(rel)
                if a.download:
                    dst = os.path.join(a.download, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
                    open(dst, 'wb').write(http(a.server + '/view?' + urllib.parse.urlencode({'filename': f['filename'], 'subfolder': f.get('subfolder', ''), 'type': 'output'}), timeout=600))
    for t in sorted(reports): print('  report: %s = %s' % (t, ' / '.join(reports[t].splitlines())))
    code = 0
    bad = check_require(reports, list(a.require or []) + list(require or []), m)
    if bad:
        code = 5
        for b in bad: print('REQUIREMENT NOT MET: ' + b)
        print('The run itself finished. Its files are above; treat them as not approved.')
    if a.json: print('RESULT ' + json.dumps({'code': code, 'files': sorted(files), 'reports': reports, 'tag': tag}, ensure_ascii=False))
    return code, sorted(files), reports


def slug(v):
    return ''.join(ch if ch.isalnum() else '-' for ch in v.strip()).strip('-')[:24]


def chain(a):
    """Run a recipe: steps in order, each one free to use an earlier step's output as its input.
    {{name}} in a value is the first output file of step "name"; {{name:2}} is the second. Paths are relative to this script."""
    here = os.path.dirname(os.path.abspath(__file__))
    recipe = json.load(open(a.api, encoding='utf-8')); made = {}
    cli = dict(kv.split('=', 1) for kv in a.set if '=' in kv)          # -s "name=value" fills {{name}} from the command line
    if 'steps' not in recipe: die('%s is not a recipe (no "steps")' % a.api)
    def fill(v):
        out = str(v)
        for k, val in cli.items(): out = out.replace('{{%s}}' % k, val)
        for name, files in made.items():
            for i, f in enumerate(files): out = out.replace('{{%s:%d}}' % (name, i + 1), f + ' [output]')
            if files: out = out.replace('{{%s}}' % name, files[0] + ' [output]')
        if '{{' in out: die('recipe value %r names a step or input that is not there (steps so far: %s)' % (v, ', '.join(made) or 'none'))
        return out
    for step in recipe['steps']:
        print('== %s' % step['name'])
        api, m = load(os.path.join(here, step['api']))
        sets = [(k, fill(v)) for k, v in (step.get('set') or {}).items()]          # pairs, never re-split on "="
        runs = [(sets, '')]
        if step.get('sweep'):
            k, vals = split_kv(step['sweep'], m)
            runs = [(sets + [(k, v)], slug(v)) for v in vals.split('|')]
        made[step['name']] = []
        for s2, tag in runs:
            # "require" in a step is a condition on what the graph reports. A step that does not meet it stops the recipe,
            # so a rejected image is never handed to the next step.
            code, files, _ = run_one(a, api, m, s2, tag, label='step "%s"%s' % (step['name'], (' ' + tag) if tag else ''),
                                     require=list((step.get('require') or {}).items()))
            if code:
                print('recipe stopped at step "%s" (exit %d); later steps were not queued' % (step['name'], code)); return code
            if a.dry_run and not files:      # nothing ran, so later steps get named stand-ins and every step is still checked
                files = ['(dry run) output %d of step %s' % (i + 1, step['name']) for i in range(max(1, len(m['outputs'])))]
            made[step['name']] += files
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd', choices=['list', 'run', 'chain'])
    p.add_argument('api', help='an "(API).json" file from one of the workflow folders; for "chain", a recipe file')
    p.add_argument('-s', '--set', action='append', default=[], metavar='"Control=value"')
    p.add_argument('--sweep', metavar='"Control=a|b|c"', help='one run per value; outputs get the value as a suffix')
    p.add_argument('--seed', type=int, help='new base seed; variants keep their spacing')
    p.add_argument('--prefix', help='folder put in front of every output name, to keep runs apart')
    p.add_argument('--download', metavar='DIR', help='copy finished outputs here')
    p.add_argument('--server', default=os.environ.get('COMFYUI_SERVER', 'http://127.0.0.1:8188'))
    p.add_argument('--min-ram', type=float, default=0, metavar='GB', help='queue nothing while free system memory is under this; checked before every submission')
    p.add_argument('--require', action='append', default=[], metavar='"Report=text"', help='exit 5 unless the graph reports this, e.g. "Passed?=true"')
    p.add_argument('--json', action='store_true', help='also print one line per run: RESULT {"code", "files", "reports", "tag"}')
    p.add_argument('--timeout', type=int, default=3600); p.add_argument('--poll', type=float, default=3.0)
    p.add_argument('--no-wait', action='store_true'); p.add_argument('--dry-run', action='store_true', help='print the graph that would be sent')
    a = p.parse_args(); a.server = a.server.rstrip('/')
    if a.cmd == 'chain': return chain(a)
    api, m = load(a.api)
    if a.cmd == 'list': show(m); return 0
    if not a.sweep: return run_one(a, api, m, a.set, '')[0]
    k, vals = split_kv(a.sweep, m); worst = 0
    for v in vals.split('|'):
        code = run_one(a, api, m, list(a.set) + [(k, v)], slug(v), label='sweep value "%s"' % v.strip())[0]
        worst = max(worst, code)
        if code == 4:                                         # not enough memory, or a bad value: stop, queue nothing more
            print('sweep stopped; the remaining values were not queued'); break
    return worst


if __name__ == '__main__':
    sys.exit(main())
