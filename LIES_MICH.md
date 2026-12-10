# ReelMaschine

Aus einem Ordner mit Bildern wird ein Instagram-Reel (1080 x 1920, 30 Bilder pro Sekunde, MP4) mit weichen Kamerafahrten, Übergängen im Takt der Musik, Intro und Abspann mit deinem Logo.

## Mit Fenster (empfohlen)

`Fenster starten.bat` doppelklicken. Im Fenster:

1. „Neues Reel …“: Name eingeben. Der Ordner entsteht in `eingang`.
2. „Bilder hinzufügen …“ oder „Ordner hinzufügen …“: Die Bilder werden als Kopie in den Reel-Ordner gelegt, die Originale bleiben unberührt.
3. Reihenfolge mit „nach oben“ und „nach unten“ ändern. „Aus dem Reel nehmen“ löscht nichts, die Datei bleibt im Ordner liegen. Zu jedem Bild kann ein Bildtext stehen (✎ in der Liste).
4. Rechts in fünf Reitern einstellen: „Stil & Effekte“ (Stil wählen, darunter eigener Stil per Haken, Pumpen im Takt), „Audio“ (Audio-Effekte), „Musik“ (Auswahl, Wellenform, Abschnitt, Anhören, Zuschneiden sowie unten Takt, Tempo, erster Schlag und der Knopf „Tempo vorab erkennen“), „Texte & Logo“ (Titel, Untertitel, Abspann-Zeilen, Logo, Intro und Abspann an oder aus) und „Format & Länge“ (Bildformat, Länge, Variante).

### Reiter „Stil & Effekte“ (eigener Stil)

Beim Wählen eines Stils sind die Haken so gesetzt, wie der Stil ist. Haken weg schaltet aus, Haken dazu schaltet ein:
- **Übergänge:** Überblenden, Schieben (vier Richtungen), Wischer (links, rechts), Zoom-Durchstoß, Blitz, Glitch, Burn.
- **Kamerafahrten:** Zoom hinein und heraus, Schwenk in beide Richtungen, Neigung hoch und runter, Diagonale.
- **Bildeffekte:** Handkamera-Wackeln, Bewegungsunschärfe, Glühen, Lichtlecks, Vignette, Filmkorn, Farbgebung des Stils.

Ein dazugeschalteter Effekt, den der Stil nicht hat, kommt mit einer mittleren Stärke. Ein Stilwechsel setzt die Haken zurück. „Zurück auf Vorgabe“ auch. Mit „Als eigenen Stil speichern …“ wird die Auswahl unter einem Namen gespeichert (Datei `eigene_stile.json`) und erscheint im Stil-Menü mit „(eigen)“. „Eigenen Stil löschen“ entfernt ihn wieder. Der Stil „Leer (alles aus)“ ist eine neutrale Vorlage ohne Effekte: wählen, Haken setzen, speichern. Die Farbgebung ist bei „Leer“ neutral, ein Haken bei „Farbe“ ändert dort nichts. Mindestens ein Übergang und eine Fahrt müssen angehakt bleiben. In `reel.txt` stehen nur Abweichungen vom Stil: `uebergaenge: zoom, blitz`, `bewegungen: zoom_in, tilt_up`, `effekte: glueh, vignette` (Liste der eingeschalteten Effekte, leer = alle aus).

### Reiter „Audio“ (Audio-Effekte)

Eingebaute FFmpeg-Filter, nichts Eigenes: Tiefpass, Hochpass, Bass anheben, Höhen anheben, Phaser, Flanger, Chorus, Tremolo, Echo, Hall (einfach, aus mehreren Echos gebaut, kein echter Hallraum) und Lautstärke angleichen. „Abschnitt mit Effekten anhören“ spielt den Abschnitt aus dem Reiter „Musik“. Beim Bauen liegen die Effekte auf der ganzen Musik (`audio: hall, tiefpass` in `reel.txt`). Beim Zuschneiden werden sie fest in die neue Datei eingerechnet und danach ausgeschaltet.

### Reiter „Musik“ (Wellenform)

- Nach dem Wählen der Musik wird die Wellenform berechnet (bei langen Stücken ein paar Sekunden). Laute, prägnante Stellen sind hell sichtbar, der gewählte Abschnitt ist orange.
- Abschnitt festlegen: die zwei Griffe ziehen (der nähere Griff folgt der Maus) oder Von und Bis eintippen (zum Beispiel 0:12,5 oder 12,5, mit Enter bestätigen). „Ganzes Stück“ setzt zurück.
- „Abschnitt anhören“ spielt den Abschnitt mit den eingestellten Ein- und Ausblendungen, ein weißer Strich läuft mit. „Stopp“ beendet.
- „Abschnitt zuschneiden und speichern“ legt den Ausschnitt als neue Datei im Ordner `musik` ab (Name: Original, `_ausschnitt_`, Sekunden von-bis; FLAC ohne Qualitätsverlust). Das Original bleibt unverändert, eine vorhandene Datei wird nie überschrieben. Der Ausschnitt wird gleich als Musik gewählt, der Messabschnitt zurückgesetzt. Steht beim festen Takt ein Tempo und ein erster Schlag, wird der erste Schlag auf den Ausschnitt umgerechnet.
- „Länge kopieren“ legt die Länge des Abschnitts in die Zwischenablage (zum Beispiel `20,0`). „Als Reel-Länge übernehmen“ trägt sie im Reiter „Format & Länge“ ein. Das Programm trifft die Länge nur grob, weil es dafür Bilder kürzer oder länger zeigt. Intro und Abspann zählen mit.
- Ist der Ausschnitt deutlich kürzer als das Reel, wird die Musik wiederholt. Das Fenster warnt dann.
- Der Messabschnitt für das Tempo ist derselbe Abschnitt wie im Regler.
5. „Vorschau bauen“ zum Prüfen, danach „Fertiges Reel bauen“. Ein Balken zeigt den Fortschritt. Danach „Video abspielen“.

Alle Einstellungen werden beim Bauen und beim Schließen automatisch gespeichert (in `reel.txt`, `bildtexte.txt` und `reihenfolge.txt` im Reel-Ordner).

## Ohne Fenster (Nummernmenü)

1. Im Ordner `eingang` einen Unterordner anlegen (zum Beispiel `Messe_Essen`) und die Bilder hineinlegen. Die Reihenfolge ist die Reihenfolge der Dateinamen.
2. Eine Musikdatei in den Ordner `musik` legen (mp3, wav, m4a).
3. `start.bat` doppelklicken, Ordner, Stil, Musik und Qualität per Nummer wählen.
4. Das fertige Reel liegt im Ordner `ausgabe`. Es öffnet sich nichts von selbst.

Zum Prüfen zuerst "Vorschau" wählen (klein, schnell), danach "Fertig".

## Texte für Intro, Abspann und Bilder (optional)

Im Bilderordner eine Datei `reel.txt` anlegen:

```
stil: brakeporn
titel: Brakeporn
untertitel: Details, die bremsen
abspann: Mehr auf unserer Seite
abspann: www.beispiel.de
```

- `abspann:` darf mehrfach vorkommen, jede Zeile ist eine Textzeile. Die erste ist groß, die weiteren orange.
- Ohne `titel:` zeigt das Intro nur das Logo.
- Takt von Hand statt Erkennung: `takt: fest`, dazu `bpm: 100` (Schläge pro Minute, ohne Angabe 120) und optional `taktstart: 0.5` (Sekunde des ersten Schlags in der Musik). Die Musik läuft dann normal, die Schnitte liegen aber in einem festen Raster. Im Fenster: „Takt der Schnitte“. Der Knopf „Tempo vorab erkennen“ analysiert die gewählte Musik und trägt Tempo und ersten Schlag ein. Mit ½ und ×2 lässt sich ein halbes oder doppeltes Tempo korrigieren. Mit dem Regler „Messabschnitt“ (zwei Griffe, von und bis) legst du fest, in welchem Teil des Stücks das Tempo gemessen wird, zum Beispiel bei Tempowechseln. In `reel.txt` steht das als `messung: 34-58` (Sekunden). Es gilt auch für die automatische Erkennung beim Bauen.
- Pumpen im Takt (kleiner Zoom-Schlag auf jedem Beat): `puls: aus`, `schwach`, `mittel` oder `stark` (auch eine Zahl wie 0.03). Ohne Zeile gilt der Wert des Stils. Im Fenster: Reiter „Stil & Effekte“.
- Weitere Zeilen: `intro: aus`, `abspann_an: aus`, `logo: standard` (Name aus `marke.json`) oder `logo: kein`, `dauer: 30` (ungefähre Länge in Sekunden), `bpm: 120` (Tempo von Hand, falls die Takterkennung danebenliegt), `bildformat: ganz` (Bild ganz zeigen mit unscharfem Hintergrund statt das Bild zu füllen).

Beim Stil dürfen Anzeigename oder Kurzname stehen, Groß- und Kleinschreibung ist egal (zum Beispiel `stil: Show & Shine` oder `stil: showshine`).

Bildtexte (kleine Einblendung im Bild) stehen in `bildtexte.txt`, eine Zeile je Bild. Der Text braucht etwa 1,5 Sekunden Bildzeit, bei sehr kurzen Bildern ist er kaum zu sehen:

```
01_bremsscheibe.jpg = Stahlflex-Leitung für den Cup
```

## Stile

Motorsport, Action, Messe, Produkte, Werkstatt, Brakeporn, Show & Shine. Alle Einstellungen (Tempo der Schnitte, Zoom, Wackeln, Farben, Glühen, Burn, Korn) stehen in `stile.json` und lassen sich ändern.

## Musik und Lizenz

- `python make_testmusik.py` erzeugt im Ordner `musik` einen künstlichen Takt (`TESTTON_nicht_veroeffentlichen_124bpm.wav`) zum Ausprobieren. Er ist kein Musikstück und nicht zum Veröffentlichen gedacht, das Programm warnt beim fertigen Bauen damit.
- Für einen Firmenkanal braucht jedes Stück eine Lizenz, die gewerbliche Nutzung erlaubt. Die Lizenz je Stück vorher prüfen und die Quelle notieren. Content-ID-Treffer bei Instagram sind trotzdem möglich.
- Instagrams eigene Musikbibliothek ist bei Business-Konten nach bisherigem Kenntnisstand eingeschränkt und nur beim Hochladen in der App nutzbar, nicht in einer fertigen Datei. Das ist nicht belegt und muss bei Instagram selbst geprüft werden.

## Eigenes Logo

Das Logo als PNG mit transparentem Hintergrund in den Ordner `marke` legen und in `marke.json` unter `logos` eintragen, zum Beispiel `"standard": "marke/mein-logo.png"`. Mehrere Logos sind möglich, jedes erscheint im Fenster im Reiter „Texte & Logo“. Mit „Kein Logo“ zeigen Intro und Abspann nur die Texte. Unter `orange` steht die Akzentfarbe (Untertitel, Abspann, Lichtschein) als Rot, Grün, Blau.

## Sicherheitszone bei Instagram

Logo und Texte stehen im mittleren Bereich. Unten (etwa ein Viertel) und oben verdecken Bedienelemente und Beschreibung.

## Technik (nur falls nötig)

- Programm: `reel.py`, Auswahlmenü: `menue.py`, Stile: `stile.json`, Logo und Farben: `marke.json` (Logos im Ordner `marke`).
- Braucht Windows, Python 3.12 und die Pakete aus `requirements.txt` (`pip install -r requirements.txt`). FFmpeg kommt mit imageio-ffmpeg mit.
- Aufruf ohne Menü: `python reel.py --ordner eingang\MeinReel --stil motorsport --musik musik\lied.mp3 [--vorschau]`
