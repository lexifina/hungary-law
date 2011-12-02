"""Write the last text of Act XX of 1949 (A Magyar Köztársaság Alkotmánya) to torvenyek/1949/1949-evi-xx-torveny/.

    python -X utf8 tools/constitution/alkotmany1949.py <download dir> <out dir> [--check]

The Act is the former Constitution, named by the Fundamental Law's Closing provisions and repealed by the Transitional
Provisions with effect from 1 January 2012. Downloads the Nemzeti Jogszabálytár page of the act (SOURCE; its last
time state, in force until 31 December 2011), and writes, in this repository's layout for Nemzeti Jogszabálytár
acts, preambulum.md and one file per section (1-paragrafus.md, 2-a-paragrafus.md ...), a chapter heading at the top
of the section it opens, and labjegyzetek.md with the page's footnotes word for word (amending acts per provision).
Footnote markers are left out of the text. --check compares each paragraph, ignoring whitespace, with the page's
plain text and prints "N/N match". Stdlib only.
"""
import hashlib, html, os, re, sys, urllib.request

SOURCE = 'https://njt.jog.gov.hu/jogszabaly/1949-20-00-00'


def text(x):
    x = re.sub(r'<sup class="fnSup"[^>]*>.*?</sup>', '', x, flags=re.S)
    x = re.sub(r'<br\s*/?>', ' ', x)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip()


def build(s):
    files, name, cur, heads = {}, 'preambulum.md', ['# Preambulum'], []
    for m in re.finditer(r'<(div|h1|h2) id="sc1949-20-00-00-\d+" class="([^"]*)"[^>]*>(.*?)</\1>(?=\s*(?:<!--|<span|<div|$))',
                         s, flags=re.S):
        cls, t = m.group(2), text(m.group(3))
        if not t or 'pslice' in cls:
            continue
        if cls in ('fejezet', 'fejezetCim'):
            heads.append(t)
            continue
        sec = re.match(r'^(\d+)(?:/([A-Z]))?\. §\s*(.*)$', t)
        if sec:
            files[name] = '\n\n'.join(cur) + '\n'
            name = '%s%s-paragrafus.md' % (sec.group(1), '-' + sec.group(2).lower() if sec.group(2) else '')
            cur = heads + [t]
            heads = []
            continue
        cur.append(t)
    files[name] = '\n\n'.join(cur) + '\n'
    notes = [text(x) for x in re.findall(r'<div class="footnote" id="fnr_\d+">(.*?)</div>', s, flags=re.S)]
    files['labjegyzetek.md'] = '# Lábjegyzetek\n\n' + '\n\n'.join(notes) + '\n'
    return files


def main():
    d, out = sys.argv[1], sys.argv[2]
    f = os.path.join(d, 'njt-1949-20-00-00.html')
    if not os.path.exists(f):
        req = urllib.request.Request(SOURCE, headers={'User-Agent': 'Mozilla/5.0'})
        open(f, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
    raw = open(f, 'rb').read()
    print('sha256', hashlib.sha256(raw).hexdigest())
    s = raw.decode('utf-8')
    files = build(s)
    os.makedirs(out, exist_ok=True)
    for n, t in files.items():
        open(os.path.join(out, n), 'w', encoding='utf-8', newline='\n').write(t)
    print(len(files), 'files')
    if '--check' in sys.argv:
        plain = re.sub(r'\s+', '', text(re.sub(r'<sup class="fnSup"[^>]*>.*?</sup>', '', s, flags=re.S)))
        ok = n = 0
        for fn, t in files.items():
            for p in t.strip().split('\n\n'):
                if p.startswith('# '):
                    continue
                n += 1
                if re.sub(r'\s+', '', p) in plain:
                    ok += 1
                else:
                    print('MISMATCH', fn, p[:80])
        print('%d/%d match' % (ok, n))


if __name__ == '__main__':
    main()
