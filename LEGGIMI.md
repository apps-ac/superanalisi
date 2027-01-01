# Superanalisi

Storico del SuperEnalotto dal 1997: ultima estrazione, statistiche. App personale, non ufficiale.

## File
- `index.html`, `fonts.css`, `sw.js`, `manifest.webmanifest`, `icon-*.png`: l'app
- `dati.csv`: estrazioni e premi. `stato.json`: esito dell'ultimo controllo
- `aggiorna.py`: scarica, controlla e salva i concorsi nuovi
- `.github/workflows/aggiorna.yml`: avvia `aggiorna.py` due volte al giorno (testo in `AUTOMATISMO.txt`)

## Regole
- A ogni versione cambiare `VER` in `index.html` e in `sw.js`
- Negli aggiornamenti dell'app NON ricaricare `dati.csv` e `stato.json`: li gestisce l'automatismo
- L'app legge i dati nuovi da raw.githubusercontent.com, perché i commit dell'automatismo non ripubblicano Pages
- I numeri già salvati non vengono mai cambiati: le differenze tra fonti finiscono in `stato.json`

## Fonti e licenze
- Estrazioni e premi: SuperEnalottoOggi.com, CC BY 4.0
- Storico iniziale: github.com/luigimassa/superenalotto-archivio, licenza MIT, Copyright (c) 2026 Luigi Massa (testo in `LICENZA-DATI.txt`)
- Conferma dei concorsi: superenalotto.it
- Caratteri Barlow: licenza SIL OFL 1.1

## Siti permessi
`index.html` ha una Content-Security-Policy: girano solo i suoi script (riconosciuti dall'impronta) e si contattano solo i siti elencati. Dopo ogni modifica agli script dentro `index.html` lanciare `python3 csp.py`, altrimenti l'app resta bianca. I siti permessi sono in `csp.py`.
