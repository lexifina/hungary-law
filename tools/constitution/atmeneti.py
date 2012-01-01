"""Write Magyarország Alaptörvényének Átmeneti Rendelkezései (31 December 2011) from the Magyar Közlöny.

    python -X utf8 tools/constitution/atmeneti.py <download dir> <out dir> [--check]

Downloads the authentic PDF of Magyar Közlöny 2011. évi 166. szám (SOURCE), checks its sha256, extracts pages 1-12
with `pdftotext -enc UTF-8` and keeps the Transitional Provisions (from their title to the signatures). Page headers,
page numbers and the footnote are dropped; the issue's text layer prints ő and ű as õ and û (a font substitution of
the 2011 issues), which are written as ő/ű/Ő/Ű. Writes nyilatkozat.md (the declaration, points 1-7, before the
articles), cikk-01.md ... cikk-32.md, szerkezet.md (the part headings and the articles they open) and alairasok.md.
--check compares every paragraph, ignoring whitespace and after the same ő/ű mapping, with the extracted text and
prints "N/N match".
"""
import hashlib, os, re, subprocess, sys, urllib.request

SOURCE = ('https://magyarkozlony.hu/hivatalos-lapok/e5e4c551063f2679db3409e0e9bed5d14c96945e/dokumentumok/'
          '0735f767501fbe8e77e7cb65a13ddc7cc92a869e/letoltes')
SHA = '14b58b47bace1419'
FIX = str.maketrans({'õ': 'ő', 'û': 'ű', 'Õ': 'Ő', 'Û': 'Ű'})
HEADER = re.compile(r'^M A G Y A R K Ö Z L Ö N Y • 2011\. évi 166\. szám\s*')


def extract(pdf):
    t = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-f', '1', '-l', '12', pdf, '-'], capture_output=True,
                       check=True).stdout.decode('utf-8').translate(FIX)
    i = t.index('MAGYARORSZÁG ALAPTÖRVÉNYÉNEK ÁTMENETI RENDELKEZÉSEI*')
    j = t.index('az Országgyűlés elnöke', i) + len('az Országgyűlés elnöke')
    return t[i:j]


def build(text):
    lines = []
    for l in text.replace('\f', '\n').split('\n'):
        l = HEADER.sub('', l.strip())
        if not l or re.fullmatch(r'\d{5}', l) or l.startswith('* Magyarország Alaptörvényének Átmeneti'):
            continue
        lines.append(l)
    title = lines[0]
    files, struct, name, cur = {}, [], 'nyilatkozat.md', ['# ' + title.replace('*', '')]
    pending_head = None
    for l in lines[1:]:
        m = re.match(r'^(\d+)\. cikk\s*(.*)$', l)
        if m:
            files[name] = '\n\n'.join(cur) + '\n'
            name = 'cikk-%02d.md' % int(m.group(1))
            cur = ['# %s. cikk' % m.group(1)] + ([m.group(2)] if m.group(2) else [])
            if pending_head:
                struct.append('%s (%s. cikktől)' % (pending_head, m.group(1)))
                pending_head = None
            continue
        if re.fullmatch(r'[A-ZÁÉÍÓÖŐÚÜŰ ,–-]{12,}', l):
            pending_head = l
            continue
        if l.startswith('Dr. Schmitt Pál'):
            files[name] = '\n\n'.join(cur) + '\n'
            name, cur = 'alairasok.md', ['# Aláírások']
        cur.append(l)
    files[name] = '\n\n'.join(cur) + '\n'
    files['szerkezet.md'] = '# Szerkezet\n\n' + '\n'.join(struct) + '\n'
    return files


def main():
    d, out = sys.argv[1], sys.argv[2]
    pdf = os.path.join(d, 'mk-2011-166.pdf')
    if not os.path.exists(pdf):
        urllib.request.urlretrieve(SOURCE, pdf)
    sha = hashlib.sha256(open(pdf, 'rb').read()).hexdigest()
    print('sha256', sha)
    if not sha.startswith(SHA):
        sys.exit('sha256 differs')
    text = extract(pdf)
    files = build(text)
    os.makedirs(out, exist_ok=True)
    for n, t in files.items():
        open(os.path.join(out, n), 'w', encoding='utf-8', newline='\n').write(t)
    print(len(files), 'files')
    if '--check' in sys.argv:
        src = re.sub(r'\s+', '', text)
        ok = n = 0
        for f, t in files.items():
            for p in t.strip().split('\n\n'):
                p = re.sub(r'^# ', '', p)
                if f == 'szerkezet.md':
                    parts = [re.sub(r' \(\d+\. cikktől\)$', '', x) for x in p.split('\n') if x != 'Szerkezet']
                elif p in ('Aláírások',) or (f == 'nyilatkozat.md' and p.startswith('MAGYARORSZÁG')):
                    continue
                else:
                    parts = [p]
                for x in parts:
                    n += 1
                    ok += re.sub(r'\s+', '', x) in src
                    if re.sub(r'\s+', '', x) not in src:
                        print('MISMATCH', f, x[:80])
        print('%d/%d match' % (ok, n))


if __name__ == '__main__':
    main()
