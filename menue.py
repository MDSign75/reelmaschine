# -*- coding: utf-8 -*-
"""Einfaches Auswahlmenü für die ReelMaschine (wird von start.bat aufgerufen)."""
import os, sys, json, glob

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import reel

MUSIK_ENDUNGEN = ('.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac')


def frage(titel, optionen, standard=1):
    print()
    print(titel)
    for i, o in enumerate(optionen, 1):
        print(f'  {i}  {o}')
    while True:
        a = input(f'Nummer eingeben (Enter = {standard}): ').strip()
        if not a:
            return standard - 1
        if a.isdigit() and 1 <= int(a) <= len(optionen):
            return int(a) - 1
        print('Bitte eine der Nummern eingeben.')


def main():
    print('=' * 60)
    print(' ReelMaschine: aus Bildern ein Instagram-Reel')
    print('=' * 60)
    eingang = os.path.join(BASE, 'eingang')
    os.makedirs(eingang, exist_ok=True)
    os.makedirs(os.path.join(BASE, 'musik'), exist_ok=True)
    ordner = sorted(d for d in os.listdir(eingang) if os.path.isdir(os.path.join(eingang, d)))
    if not ordner:
        print('Im Ordner "eingang" liegt noch kein Reel-Ordner. Lege dort einen Ordner mit Bildern an.')
        return
    info = []
    for d in ordner:
        n = len(reel.sammle_fotos(os.path.join(eingang, d)))
        info.append(f'{d}  ({n} Bilder)')
    i = frage('Welcher Ordner soll ein Reel werden?', info, 1)
    ordner_pfad = os.path.join(eingang, ordner[i])

    stile = reel.lade_stile()
    keys = [k for k in stile if not k.startswith('_')]
    cfg = reel.lese_reel_txt(ordner_pfad)
    gefunden = reel.finde_stil(cfg.get('stil', ''), stile) if cfg.get('stil') else None
    vorgabe = keys.index(gefunden) + 1 if gefunden in keys else 1
    j = frage('Welcher Stil?', [f'{stile[k]["name"]}: {stile[k]["beschreibung"]}' for k in keys], vorgabe)
    stil = keys[j]

    musiken = sorted(f for f in os.listdir(os.path.join(BASE, 'musik')) if f.lower().endswith(MUSIK_ENDUNGEN))
    opt = musiken + ['ohne Musik (fester Takt, zum Ausprobieren)']
    k = frage('Welche Musik?', opt, 1 if musiken else 1)
    musik = None if k == len(musiken) else os.path.join(BASE, 'musik', musiken[k])
    if musik and 'TESTTON' in musik.upper():
        print('  Hinweis: Das ist nur ein Prüfton für den Takt, kein Musikstück. Nicht veröffentlichen.')

    v = frage('Qualität?', ['Vorschau (klein, schnell, zum Prüfen)', 'Fertig (1080 x 1920, zum Hochladen)'], 1)
    args = ['--ordner', ordner_pfad, '--stil', stil]
    if musik:
        args += ['--musik', musik]
    if v == 0:
        args += ['--vorschau']
    print()
    out = reel.main(args)
    print()
    print('Das Reel liegt im Ordner "ausgabe". Es öffnet sich nichts von selbst.')


if __name__ == '__main__':
    try:
        main()
    except SystemExit as e:
        print(e)
    except Exception as e:
        print('Fehler:', e)
