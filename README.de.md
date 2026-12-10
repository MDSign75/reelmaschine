# ReelMaschine

Windows-Programm, das aus einem Ordner mit Fotos ein Hochkant-Video für Instagram-Reels baut (1080 × 1920, 30 Bilder pro Sekunde, MP4).
Jedes Foto bekommt eine eigene Kamerafahrt, die Schnitte liegen im Takt der Musik, Intro und Abspann zeigen dein Logo und deinen Text.

[English description](README.md) · Ausführliche Anleitung: [LIES_MICH.md](LIES_MICH.md)

## Was es kann

- Weiche Kamerafahrten auf Standbildern: Zoom hinein und heraus, Schwenk, Neigung, Diagonale. Der Ausschnitt folgt dem auffälligsten Teil des Fotos, gerechnet wird in Bruchteilen von Pixeln, damit nichts ruckelt.
- Bewegungsunschärfe aus mehreren Teilbildern, bei schnellen Wischern stärker.
- Übergänge: Überblenden, Schieben in vier Richtungen, Wischer, Zoom-Durchstoß, Blitz, Glitch, Burn mit Lichtleck. Glühen, Lichtlecks, Filmkorn und Vignette rechnet das Programm selbst, fremde Overlay-Videos braucht es nicht.
- Schnitte im Takt: Das Programm erkennt das Tempo der Musik, oder du gibst es von Hand vor. Ein kurzer Zoom-Schlag auf jedem Beat ist wählbar.
- Sieben Stile (Motorsport, Action, Messe, Produkte, Werkstatt, Brakeporn, Show & Shine) und eine leere Vorlage. Jeder Effekt lässt sich je Reel an- und abschalten und als eigener Stil speichern. Alle Werte stehen in `stile.json`.
- Reiter Musik mit Wellenform: Abschnitt wählen, anhören, als neue Datei zuschneiden, Tempo in diesem Abschnitt messen.
- Audio-Effekte aus FFmpeg-Filtern: Tiefpass, Hochpass, Bass, Höhen, Phaser, Flanger, Chorus, Tremolo, Echo, einfacher Hall, Lautstärke angleichen.
- Intro und Abspann mit Logo, Titel, Untertitel und Abspann-Zeilen, in der Bildmitte, wo Instagram keine Bedienelemente einblendet. Auf Wunsch ein kurzer Text je Foto.
- Fenster mit Reitern oder ein einfaches Nummernmenü in der Konsole.

## Voraussetzungen

- Windows 10 oder 11
- Python 3.12 (getestet mit 3.12.10)
- Die Pakete aus `requirements.txt`. FFmpeg kommt mit `imageio-ffmpeg` mit.

## Einrichten und starten

1. Das Projekt als Zip laden (grüner Knopf „Code“, „Download ZIP“) und entpacken.
2. In diesem Ordner `pip install -r requirements.txt` ausführen.
3. `Fenster starten.bat` doppelklicken, oder `start.bat` für das Nummernmenü.
4. Im Fenster ein neues Reel anlegen, Fotos hinzufügen, Stil und Musik wählen, erst eine Vorschau bauen, dann das fertige Reel. Das Video liegt im Ordner `ausgabe`.

`python make_testmusik.py` legt im Ordner `musik` einen künstlichen Takt zum Ausprobieren an. Er ist keine Musik zum Veröffentlichen.

## Eigenes Logo

Das Logo als PNG mit transparentem Hintergrund in den Ordner `marke` legen und in `marke.json` unter `logos` eintragen. Jeder Eintrag erscheint im Fenster als Auswahl. „Kein Logo“ zeigt nur die Texte. Die Akzentfarbe für Untertitel, Abspann-Zeilen und Lichtschein steht in `marke.json` unter `orange` (Rot, Grün, Blau). Das mitgelieferte `logo-beispiel.png` ist nur ein Platzhalter.

## Musik und Lizenzen

Das Programm enthält keine Musik. Nimm nur Musik, an der du die Rechte hast. Für ein Firmenkonto braucht es eine Lizenz mit gewerblicher Nutzung, und auch dann kann Instagram ein Stück über den eigenen Abgleich markieren.

## Tempo

Ein fertiges Reel von etwa 20 Sekunden braucht auf einem Laptop mit Intel Core i5-5300U etwa 3 Minuten. Die Vorschau in halber Größe dauert unter einer Minute.

## Lizenz

Der Code steht unter der MIT-Lizenz, siehe `LICENSE`. Die Python-Pakete und FFmpeg werden getrennt installiert und behalten ihre eigenen Lizenzen.
