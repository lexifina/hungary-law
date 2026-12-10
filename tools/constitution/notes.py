"""Write alaptorveny/notes.json: the footnotes of the Nemzeti Jogszabálytár consolidation of the Fundamental Law.

    python -X utf8 tools/constitution/notes.py <download dir> <out notes.json>

Downloads the current consolidated text from the Nemzeti Jogszabálytár (SOURCE) and keeps every footnote it prints
(amending act and date per provision, adoption notes), word for word, in page order. "provision" is the opening of
the footnote that names the provision ("Az E) cikk (2) bekezdése"), or "lábjegyzet N" when the footnote names none.
A first note quotes Closing provision 5 as worded by the Fourth Amendment; the status list points to the
Transitional Provisions folder (repealed 2013-04-01). This file was written from this script's output, with the
Closing provision 5 entry moved from status to notes. Stdlib only.
"""
import html, json, os, re, sys, urllib.request

SOURCE = 'https://njt.jog.gov.hu/jogszabaly/2011-4301-02-00'
TRANSITIONAL = 'alaptorveny-atmeneti-rendelkezesei/notes.json'


def main():
    d, out = sys.argv[1], sys.argv[2]
    f = os.path.join(d, 'njt-2011-4301-02-00.html')
    if not os.path.exists(f):
        req = urllib.request.Request(SOURCE, headers={'User-Agent': 'Mozilla/5.0'})
        open(f, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
    s = open(f, encoding='utf-8').read()
    notes = []
    for m in re.finditer(r'<div class="footnote" id="fnr_\d+"><sup>(\d+)</sup>(.*?)</div>', s, flags=re.S):
        n, body = m.group(1), m.group(2)
        t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', body))).strip()
        p = re.match(r'^(Az? .+?(?:cikk|pont|rész|része|preambulum|bekezdése|pontja|alcím)[^ ]*(?: \(\d+\) bekezdés[^ ]*)?'
                     r'(?: [a-z]\) pont[^ ]*)?)\s', t)
        notes.append({'provision': p.group(1) if p else 'lábjegyzet %s' % n, 'note': t, 'source': SOURCE})
    status = [{'provision': 'Záró rendelkezések 5. pont', 'state': 'spent',
               'by': 'Magyarország Alaptörvényének negyedik módosítása (2013. március 25.) 19. cikk (2)',
               'date': '2013-04-01', 'source': SOURCE,
               'text': 'Az Alaptörvény hatálybalépése előtt meghozott alkotmánybírósági határozatok hatályukat '
                       'vesztik. E rendelkezés nem érinti az ezen határozatok által kifejtett joghatásokat.'},
              {'provision': 'Magyarország Alaptörvényének Átmeneti Rendelkezései (2011. december 31.)',
               'state': 'repealed', 'by': 'Magyarország Alaptörvényének negyedik módosítása (2013. március 25.) '
               '21. cikk (2); parts annulled earlier by 45/2012. (XII. 29.) AB határozat', 'date': '2013-04-01',
               'source': SOURCE, 'text': 'see ' + TRANSITIONAL}]
    json.dump({'status': status, 'notes': notes}, open(out, 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=2)
    print(len(notes), 'notes')


if __name__ == '__main__':
    main()
