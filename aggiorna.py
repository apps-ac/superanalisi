#!/usr/bin/env python3
"""Aggiorna dati.csv di Superanalisi. Lo avvia GitHub Actions, usa solo la libreria standard.

Fonte 1: superenalottooggi.com (CC BY 4.0), storico, SuperStar e premi.
Fonte 2: superenalotto.it, conferma dei concorsi nuovi.
I numeri gia' salvati non vengono mai cambiati: le differenze finiscono in stato.json.
"""
import csv, datetime, html, io, json, os, re, urllib.request

FONTE = os.environ.get('FONTE', 'https://superenalottooggi.com/dati/superenalotto.csv')
UFFICIALE = os.environ.get('UFFICIALE', 'https://www.superenalotto.it/archivio-estrazioni')
COLONNE = 'data,concorso,n1,n2,n3,n4,n5,n6,jolly,superstar,q6,q51,q5,q4,q3,q2,stato'.split(',')
PREMI = {'q6': '6', 'q51': '5_1', 'q5': '5', 'q4': '4', 'q3': '3', 'q2': '2'}
MESI = 'gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()


def scarica(url):
    r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Superanalisi, uso personale)'})
    with urllib.request.urlopen(r, timeout=60) as f:
        return f.read().decode('utf-8', 'replace').lstrip('\ufeff')


def numeri(r):
    return sorted(int(r['n%d' % i]) for i in range(1, 7))


def valida(r):
    n, j = numeri(r), int(r['jolly'])
    datetime.date.fromisoformat(r['data'])
    if len(set(n)) != 6 or n[0] < 1 or n[5] > 90 or not 1 <= j <= 90 or j in n:
        raise ValueError('numeri non validi')
    if r['superstar'] and not 1 <= int(r['superstar']) <= 90:
        raise ValueError('SuperStar non valido')
    return r


def premio(x):
    try:
        return '%.2f' % float(x) if x and float(x) > 0 else ''
    except ValueError:
        return ''


def leggi_fonte(testo):
    out = {}
    for x in csv.DictReader(io.StringIO(testo)):
        r = {k: '' for k in COLONNE}
        for k in ('data', 'concorso', 'jolly'):
            r[k] = x[k].strip()
        r['superstar'] = (x.get('superstar') or '').strip()
        for i, n in enumerate(sorted(int(x['n%d' % i]) for i in range(1, 7)), 1):
            r['n%d' % i] = str(n)
        for k, c in PREMI.items():
            r[k] = premio(x.get('quota_' + c))
        out[r['data']] = valida(r)
    return out


def leggi_ufficiale(pagina, anno=None):
    """Estrazioni in una pagina ufficiale: {data: riga}. Cerca data, 6 numeri, Jolly, SuperStar."""
    t = re.sub(r'(?is)<(script|style).*?</\1>', ' ', pagina)
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
    out = {}
    num = r'((?:\b\d{1,2}\b[ ,;·-]*){6})(?:Numero )?Jolly\D{0,30}(\d{1,2})\b(?:\D{0,40}SuperStar\D{0,30}(\d{1,2})\b)?'
    for m in re.finditer(num, t, re.I):
        prima = t[max(0, m.start() - 200):m.start()]
        d = re.findall(r'(\d{1,2}) (%s) (\d{4})' % '|'.join(MESI), prima, re.I)
        c = re.findall(r'(?:N[º°.] ?|Concorso (?:N[º°.]? ?)?)(\d{1,3})\b', prima, re.I)
        if not d or not c:
            continue
        g, mese, a = d[-1]
        r = {k: '' for k in COLONNE}
        r['data'] = '%s-%02d-%02d' % (a, MESI.index(mese.lower()) + 1, int(g))
        r['concorso'] = c[-1]
        for i, n in enumerate(sorted(map(int, re.findall(r'\d+', m[1]))), 1):
            r['n%d' % i] = str(n)
        r['jolly'], r['superstar'] = m[2], m[3] or ''
        try:
            out.setdefault(r['data'], valida(r))
        except ValueError:
            pass
    return out


def ufficiale(r):
    """Riga ufficiale di quel concorso, o None se non si riesce a leggere."""
    a, m, g = r['data'].split('-')
    mese = MESI[int(m) - 1]
    for u in ('%s/concorso-%s/%s-%s-%s' % (UFFICIALE, r['concorso'], g, mese, a), '%s/%s/%s' % (UFFICIALE, a, mese)):
        try:
            x = leggi_ufficiale(scarica(u)).get(r['data'])
            if x:
                return x
        except Exception as e:
            print('Ufficiale non letto:', u, e)
    return None


def uguali(a, b):
    return (numeri(a) == numeri(b) and int(a['jolly']) == int(b['jolly']) and int(a['concorso']) == int(b['concorso'])
            and (not a['superstar'] or not b['superstar'] or int(a['superstar']) == int(b['superstar'])))


def testo(r):
    return ' '.join(map(str, numeri(r))) + ' Jolly ' + r['jolly']


def dit(d):
    return '/'.join(reversed(d.split('-')))


def main():
    with open('dati.csv', encoding='utf-8', newline='') as f:
        dati = {r['data']: {k: r.get(k) or '' for k in COLONNE} for r in csv.DictReader(f)}
    avvisi, diff, nuovi = [], [], []
    ultimo = dati[max(dati)]
    oggi = datetime.datetime.now(datetime.timezone.utc)

    try:
        fonte = leggi_fonte(scarica(FONTE))
        mancanti = [d for d in dati if d not in fonte]
        if len(mancanti) > 20:
            raise ValueError('storico incompleto, mancano %d concorsi' % len(mancanti))
    except Exception as e:
        print('Fonte 1 non utilizzabile:', repr(e))
        avvisi.append('SuperEnalottoOggi non leggibile: uso solo il sito ufficiale, senza premi.')
        fonte = {}

    recente = (oggi.date() - datetime.timedelta(days=14)).isoformat()
    for d, r in dati.items():
        x = fonte.get(d)
        if not x:
            continue
        if not uguali(r, x):
            diff.append('%s: salvato %s, SuperEnalottoOggi %s' % (dit(d), testo(r), testo(x)))
            continue
        for k in ['superstar', *PREMI]:
            if x[k] and (not r[k] or (k in PREMI and d >= recente)):
                r[k] = x[k]

    if fonte:
        nuovi = [fonte[d] for d in sorted(fonte) if d > ultimo['data']]
    else:
        y, m = map(int, ultimo['data'].split('-')[:2])
        trovati = {}
        while (y, m) <= (oggi.year, oggi.month):
            try:
                trovati.update(leggi_ufficiale(scarica('%s/%d/%s' % (UFFICIALE, y, MESI[m - 1]))))
            except Exception as e:
                print('Mese non letto:', y, m, e)
            y, m = (y, m + 1) if m < 12 else (y + 1, 1)
        nuovi = [trovati[d] for d in sorted(trovati) if d > ultimo['data']]
        if not trovati:
            avvisi.append('Anche il sito ufficiale non e\' leggibile: nessun dato nuovo.')

    for r in nuovi:
        atteso = int(ultimo['concorso']) + 1 if r['data'][:4] == ultimo['data'][:4] else 1
        if int(r['concorso']) != atteso:
            avvisi.append('Dopo il n. %s manca il n. %d: mi fermo.' % (ultimo['concorso'], atteso))
            break
        if fonte:
            u = ufficiale(r)
            if u and not uguali(r, u):
                avvisi.append('Concorso %s del %s: numeri diversi tra le fonti. Ufficiale %s, SuperEnalottoOggi %s. Non aggiunto.'
                              % (r['concorso'], dit(r['data']), testo(u), testo(r)))
                break
            r['stato'] = '' if u else 'd'
        dati[r['data']] = ultimo = r
        print('Aggiunto', r['concorso'], r['data'], testo(r), 'da confermare' if r['stato'] else 'confermato')

    for r in dati.values():
        if r['stato'] == 'd' and r not in nuovi:
            u = ufficiale(r)
            if u and uguali(r, u):
                r['stato'] = ''
            elif u:
                avvisi.append('Concorso %s del %s: il sito ufficiale riporta %s, salvato %s.'
                              % (r['concorso'], dit(r['data']), testo(u), testo(r)))

    if diff:
        avvisi.append('%d concorsi dello storico diversi da SuperEnalottoOggi.' % len(diff))
    with open('dati.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, COLONNE, lineterminator='\n')
        w.writeheader()
        w.writerows(dati[d] for d in sorted(dati))
    with open('stato.json', 'w', encoding='utf-8') as f:
        json.dump({'controllo': oggi.strftime('%Y-%m-%dT%H:%M:%SZ'),
                   'ultimo': {'data': ultimo['data'], 'concorso': int(ultimo['concorso'])},
                   'avvisi': avvisi, 'differenze': diff[:50]}, f, ensure_ascii=False, indent=1)
    print('Concorsi:', len(dati), '| ultimo:', ultimo['data'], '| avvisi:', avvisi or 'nessuno')
    print('\n'.join(diff[:50]))


if __name__ == '__main__':
    main()
