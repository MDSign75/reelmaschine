# -*- coding: utf-8 -*-
"""ReelMaschine: aus einem Ordner mit Bildern ein Instagram-Reel (1080x1920, 30 fps) bauen.

Aufruf:  python reel.py --ordner eingang\\MeinReel --stil motorsport [--musik datei.mp3] [--vorschau]
Alles Weitere steht in LIES_MICH.md.
"""
import os, sys, json, math, random, subprocess, time, argparse, bisect, datetime
import numpy as np
import cv2
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter

Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
KEIN_FENSTER = 0x08000000 if os.name == 'nt' else 0   # FFmpeg ohne eigenes Konsolenfenster starten
FPS = 30
BEAT_LATENZ = 0.027
W, H, S = 1080, 1920, 1.0          # Leinwand (wird bei der Vorschau halbiert)
BILD_ENDUNGEN = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff')


def set_canvas(scale):
    global W, H, S
    S = scale
    W, H = int(round(1080 * scale)), int(round(1920 * scale))


# ---------------------------------------------------------------- Hilfen
def clamp(x, a, b):
    return a if x < a else b if x > b else x


def smooth(p):
    p = clamp(p, 0.0, 1.0)
    return p * p * (3 - 2 * p)


def ease_cam(p):
    """Kamerafahrt: weich, aber ohne Stillstand (endet nie bei Tempo 0)."""
    p = clamp(p, 0.0, 1.0)
    return 0.6 * p + 0.4 * smooth(p)


def ease_cubic(p):
    p = clamp(p, 0.0, 1.0)
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def ease_out(p):
    p = clamp(p, 0.0, 1.0)
    return 1 - (1 - p) ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def read_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def lade_stile():
    """Eingebaute Stile (stile.json) plus eigene Stile (eigene_stile.json, Schlüssel beginnen mit 'eigen_')."""
    s = read_json(os.path.join(BASE, 'stile.json'))
    p = os.path.join(BASE, 'eigene_stile.json')
    if os.path.exists(p):
        try:
            e = read_json(p)
        except (ValueError, OSError):
            e = {}
        for k, v in e.items():
            if not k.startswith('_') and isinstance(v, dict) and k not in s:
                v = dict(v)
                v['eigen'] = True
                s[k] = v
    return s


def get_font(size, marke, weight='Bold'):
    size = max(8, int(round(size)))
    for key in ('schrift', 'schrift_reserve'):
        p = marke.get(key)
        if p and os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size)
                try:
                    names = f.get_variation_names()
                    want = weight.encode()
                    if want in names:
                        f.set_variation_by_name(want)
                except Exception:
                    pass
                return f
            except Exception:
                continue
    return ImageFont.load_default()


def text_layer(text, size, color, marke, maxw, weight='Bold', shadow=True, spacing=0.0):
    """Text als RGBA-Feld (numpy). Bricht zu lange Zeilen um und verkleinert zur Not."""
    font = get_font(size, marke, weight)
    dummy = ImageDraw.Draw(Image.new('RGB', (4, 4)))

    def width(s, f):
        return dummy.textlength(s, font=f) + spacing * size * max(0, len(s) - 1)

    words = text.split()
    for _ in range(12):
        lines, cur = [], ''
        for w in words:
            t = (cur + ' ' + w).strip()
            if width(t, font) <= maxw or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        if max(width(l, font) for l in lines) <= maxw or size <= 14:
            break
        size *= 0.92
        font = get_font(size, marke, weight)
    lh = int(size * 1.18)
    pad = int(size * 0.35)
    wmax = int(max(width(l, font) for l in lines))
    img = Image.new('RGBA', (wmax + 2 * pad, lh * len(lines) + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for i, l in enumerate(lines):
            sd.text((pad + size * 0.04, pad + i * lh + size * 0.06), l, font=font, fill=(0, 0, 0, 170))
        sh = sh.filter(ImageFilter.GaussianBlur(max(1, size * 0.05)))
        img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        if spacing:
            x = pad
            for ch in l:
                d.text((x, pad + i * lh), ch, font=font, fill=tuple(color) + (255,))
                x += dummy.textlength(ch, font=font) + spacing * size
        else:
            d.text((pad, pad + i * lh), l, font=font, fill=tuple(color) + (255,))
    return np.asarray(img)


def paste_rgba(dst, src, x, y, op=1.0):
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0 or op <= 0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4].astype(np.float32) * (op / 255.0)
    d = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = np.clip(d * (1 - a) + s[..., :3].astype(np.float32) * a, 0, 255).astype(np.uint8)


def mat_translate_scale(sc, dx, dy):
    return np.array([[sc, 0, (1 - sc) * W / 2 + dx], [0, sc, (1 - sc) * H / 2 + dy], [0, 0, 1]], dtype=np.float64)


# ---------------------------------------------------------------- Musik
def lade_audio(pfad, sr=22050):
    """Lädt jedes Audioformat (mp3, m4a, aac ...): außer WAV und FLAC wird erst mit FFmpeg in eine WAV-Datei umgewandelt."""
    import librosa, tempfile
    if pfad.lower().endswith(('.wav', '.flac')):
        return librosa.load(pfad, sr=sr, mono=True)
    tmp = os.path.join(tempfile.gettempdir(), 'reelmaschine_musik.wav')
    r = subprocess.run([finde_ffmpeg(), '-y', '-hide_banner', '-loglevel', 'error', '-i', pfad, '-vn', '-ac', '1', '-ar', str(sr), tmp],
                       capture_output=True, creationflags=KEIN_FENSTER)
    if r.returncode != 0 or not os.path.exists(tmp):
        raise RuntimeError('Die Musikdatei lässt sich nicht lesen: ' + r.stderr.decode('utf-8', 'replace')[-300:])
    y, sr2 = librosa.load(tmp, sr=sr, mono=True)
    try:
        os.remove(tmp)
    except OSError:
        pass
    return y, sr2


def lese_abschnitt(s):
    """'12.5-30' (Sekunden von-bis) -> (12.5, 30.0), sonst None."""
    try:
        a, b = str(s).replace(',', '.').split('-', 1)
        a, b = float(a), float(b)
        return (a, b) if b > a >= 0 else None
    except (ValueError, AttributeError):
        return None


def analyse_musik(pfad, bpm_vorgabe=None, abschnitt=None):
    """Takt finden: Kandidaten aus der Selbstähnlichkeit, Auswahl nach Treffern auf starke Einsätze.
    abschnitt=(von, bis) in Sekunden: Das Tempo wird nur in diesem Teil gemessen, die Schläge werden danach für das ganze Stück gesucht."""
    import librosa
    y, sr = lade_audio(pfad)
    dauer = len(y) / sr
    hop = 512
    oenv = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    ofps = sr / hop
    if bpm_vorgabe:
        best_bpm = float(bpm_vorgabe)
    else:
        seg = oenv
        if abschnitt:
            a0, b0 = int(abschnitt[0] * ofps), int(abschnitt[1] * ofps)
            if b0 - a0 >= ofps * 4:
                seg = oenv[a0:b0]
        ac = librosa.autocorrelate(seg - seg.mean(), max_size=int(ofps * 60 / 55))
        cands = set()
        for lag in range(int(ofps * 60 / 185), len(ac) - 1):
            if ac[lag] > ac[lag - 1] and ac[lag] >= ac[lag + 1] and ac[lag] > 0.1 * ac.max():
                b = 60.0 * ofps / lag
                for m in (1, 2, 0.5):
                    if 70 <= b * m <= 175:
                        cands.add(round(b * m, 1))
        best_bpm, best = 120.0, -1.0
        for b in sorted(cands):
            per = ofps * 60.0 / b
            sc = 0.0
            for ph in np.arange(0, per, max(0.5, per / 24)):
                idx = (ph + np.arange(0, (len(seg) - ph) / per) * per).astype(int)
                idx = idx[idx < len(seg)]
                if len(idx):
                    sc = max(sc, float(seg[idx].mean()))
            prior = math.exp(-0.5 * (math.log2(b / 118.0) / 0.6) ** 2)
            sc *= prior
            if sc > best:
                best, best_bpm = sc, b
    tempo, bf = librosa.beat.beat_track(onset_envelope=oenv, sr=sr, hop_length=hop, bpm=best_bpm, tightness=120, units='frames')
    # Die Einsatzerkennung meldet Schläge etwa 20 bis 30 ms zu spät: pauschal ausgleichen
    times = np.maximum(0.0, librosa.frames_to_time(bf, sr=sr, hop_length=hop) - BEAT_LATENZ)
    tempo = float(np.atleast_1d(tempo)[0])
    if len(times) < 8:
        raise RuntimeError('Im Musikstück wurde kein klarer Takt gefunden.')
    st = oenv[np.clip(bf, 0, len(oenv) - 1)]
    best, phase = -1, 0
    for p in range(4):
        v = float(np.mean(st[p::4])) if len(st[p::4]) else 0
        if v > best:
            best, phase = v, p
    return dict(times=np.array(times), tempo=tempo, phase=phase, dauer=dauer)

def raster_ohne_musik(bpm=120.0, dauer=120.0, start=0.0):
    iv = 60.0 / bpm
    return dict(times=start + np.arange(0.0, dauer, iv), tempo=bpm, phase=0, dauer=dauer)


def beat_zeit(bt, i):
    """Zeit des i-ten Beats; über das Ende hinaus wird der Takt weitergeführt."""
    n = len(bt)
    if i < n:
        return float(bt[i])
    iv = float(np.median(np.diff(bt)))
    return float(bt[-1] + (i - n + 1) * iv)


# ---------------------------------------------------------------- Texte (reel.txt)
def lese_reel_txt(ordner):
    cfg = {'abspann': []}
    p = os.path.join(ordner, 'reel.txt')
    if os.path.exists(p):
        with open(p, 'r', encoding='utf-8-sig') as f:
            for z in f:
                z = z.strip()
                if not z or z.startswith('#') or ':' not in z:
                    continue
                k, v = z.split(':', 1)
                k, v = k.strip().lower(), v.strip()
                if k == 'abspann':
                    if v:
                        cfg['abspann'].append(v)
                else:
                    cfg[k] = v
    bt = {}
    p = os.path.join(ordner, 'bildtexte.txt')
    if os.path.exists(p):
        with open(p, 'r', encoding='utf-8-sig') as f:
            for z in f:
                z = z.strip()
                if not z or z.startswith('#') or '=' not in z:
                    continue
                k, v = z.split('=', 1)
                bt[k.strip().lower()] = v.strip()
    cfg['bildtexte'] = bt
    return cfg


# ---------------------------------------------------------------- Szenen (Intro/Abspann)
class SceneClip:
    kind = 'szene'

    def __init__(self, art, t0, t1, marke, texte, logo_pfad):
        self.art, self.t0, self.t1 = art, t0, t1
        self.marke = marke
        orange = tuple(marke['orange'])
        top, bot = np.array(marke['hintergrund_oben'], np.float32), np.array(marke['hintergrund_unten'], np.float32)
        g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        bg = top * (1 - g) + bot * g
        bg = np.repeat(bg, W, axis=1)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt((xx - W / 2) ** 2 + (yy - H * 0.43) ** 2) / (W * 0.75)
        glow = np.clip(1 - r, 0, 1) ** 2.2 * 0.20
        bg = bg + glow[..., None] * np.array(orange, np.float32)
        self.bg = np.clip(bg, 0, 255).astype(np.uint8)
        # Logo ist optional: ohne Datei stehen nur die Texte in der Mitte
        self.logo = None
        self.logo_cy = int(H * 0.43)
        lh = 0
        if logo_pfad and os.path.isfile(logo_pfad):
            logo = np.asarray(Image.open(logo_pfad).convert('RGBA'))
            ys, xs = np.where(logo[..., 3] > 8)
            if len(ys):
                logo = logo[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
                lw = int(W * 0.70)
                lh = int(logo.shape[0] * lw / logo.shape[1])
                self.logo = cv2.resize(logo, (lw, lh), interpolation=cv2.INTER_AREA)
        maxw = int(W * 0.78)
        self.zeilen = []
        y = self.logo_cy + lh // 2 + int(92 * S) if self.logo is not None else int(H * 0.38)
        for i, (txt, gr, farbe, gewicht, abst) in enumerate(texte):
            lay = text_layer(txt, gr * S, farbe, marke, maxw, gewicht, spacing=abst)
            self.zeilen.append([lay, y, 0.9 + 0.22 * i if art == 'intro' else 0.7 + 0.2 * i])
            y += lay.shape[0] + int(10 * S)
        self.balken = int(80 * S)

    def layer(self, t, E):
        tl = t - self.t0
        fr = self.bg.copy()
        # Logo
        if self.art == 'intro':
            a = ease_out((tl - 0.30) / 0.85)
            sc = lerp(0.93, 1.0, ease_out((tl - 0.30) / 1.1)) + 0.012 * max(0, tl - 1.4)
        else:
            a = ease_out((tl - 0.15) / 0.8)
            sc = lerp(0.95, 1.0, ease_out((tl - 0.15) / 1.0)) + 0.01 * max(0, tl - 1.2)
        lg = self.logo
        if lg is None:
            a = 0
        elif abs(sc - 1) > 1e-3:
            lg = cv2.resize(lg, (max(2, int(lg.shape[1] * sc)), max(2, int(lg.shape[0] * sc))), interpolation=cv2.INTER_AREA)
        if a > 0:
            x = (W - lg.shape[1]) // 2
            y = self.logo_cy - lg.shape[0] // 2
            lg2 = lg
            # Lichtstreifen über das Logo (nur Intro, einmalig)
            sw = (tl - 1.0) / 0.9
            if self.art == 'intro' and 0 <= sw <= 1:
                hh, ww = lg.shape[:2]
                yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
                pos = lerp(-0.2 * ww, 1.2 * ww, sw)
                band = np.clip(1 - np.abs((xx + 0.45 * yy) - pos) / (0.14 * ww), 0, 1)[..., None] ** 1.5
                lg2 = lg.copy()
                lg2[..., :3] = np.clip(lg2[..., :3].astype(np.float32) + 150 * band * (lg2[..., 3:4] / 255.0), 0, 255).astype(np.uint8)
            paste_rgba(fr, lg2, x, y, a)
        for lay, ty, delay in self.zeilen:
            q = ease_out((tl - delay) / 0.7)
            if q > 0:
                paste_rgba(fr, lay, (W - lay.shape[1]) // 2, int(ty + (1 - q) * 28 * S), q)
        if E is not None:
            fr = cv2.warpAffine(fr, E[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            rect = rect_of(E, 0, 0, W, H)
        else:
            rect = (0, 0, W, H)
        return fr, rect

    def matrix(self, t, E):
        return np.eye(3) if E is None else E

    def update(self, t):
        pass


def rect_of(M, x0, y0, x1, y1):
    """Rechteck (in Leinwandpixeln), das ein Quellrechteck nach der Abbildung M bedeckt (nur Skalierung+Verschiebung)."""
    a = M[0, 0] * x0 + M[0, 2]
    b = M[0, 0] * x1 + M[0, 2]
    c = M[1, 1] * y0 + M[1, 2]
    d = M[1, 1] * y1 + M[1, 2]
    return (int(clamp(math.ceil(min(a, b)), 0, W)), int(clamp(math.ceil(min(c, d)), 0, H)),
            int(clamp(math.floor(max(a, b)), 0, W)), int(clamp(math.floor(max(c, d)), 0, H)))


# ---------------------------------------------------------------- Bildclips
class PhotoClip:
    kind = 'foto'

    def __init__(self, pfad, t0, t1, idx, style, cfg_bildformat, beats, last_move, caption):
        self.pfad, self.t0, self.t1, self.idx = pfad, t0, t1, idx
        self.style = style
        self.bildformat = cfg_bildformat
        self.beats = beats
        self.img = None
        self.caption = caption
        self.cap_layer = None
        self.move = None
        self.prev = last_move          # vorheriger Bildclip (für Bewegungswechsel)
        self.rng = random.Random(1000 + idx * 7919)
        self.ph = [self.rng.uniform(0, 6.28) for _ in range(6)]

    # -- laden und planen
    def load(self):
        if self.img is not None:
            return
        im = Image.open(self.pfad)
        if im.width * im.height > 40e6:
            try:
                im.draft('RGB', (im.width // 2, im.height // 2))
            except Exception:
                pass
        im = ImageOps.exif_transpose(im).convert('RGB')
        iw, ih = im.size
        wide = iw / ih
        fmt = self.bildformat
        self.fit = (fmt == 'ganz') or (fmt == 'auto' and wide > 3.0)
        if self.fit:
            wh0 = iw * H / W
        else:
            wh0 = ih if wide >= W / H else iw * H / W
        f = min(1.0, 1.5 * H / wh0)
        if f < 1:
            im = im.resize((max(2, round(iw * f)), max(2, round(ih * f))), Image.LANCZOS)
        self.img = np.ascontiguousarray(np.asarray(im))
        self.ih, self.iw = self.img.shape[:2]
        if self.fit:
            self.ww0, self.wh0 = self.iw, self.iw * H / W
        elif self.iw / self.ih >= W / H:
            self.ww0, self.wh0 = self.ih * W / H, self.ih
        else:
            self.ww0, self.wh0 = self.iw, self.iw * H / W
        self.sal = self.saliency()
        if self.fit:
            # unscharfer, abgedunkelter Hintergrund aus demselben Bild
            sc = max(W / self.iw, H / self.ih)
            bw, bh = max(W, int(self.iw * sc)), max(H, int(self.ih * sc))
            small = cv2.resize(self.img, (bw // 8, bh // 8), interpolation=cv2.INTER_AREA)
            small = cv2.GaussianBlur(small, (0, 0), 6)
            big = cv2.resize(small, (bw, bh), interpolation=cv2.INTER_LINEAR)
            x0, y0 = (bw - W) // 2, (bh - H) // 2
            self.bg = np.ascontiguousarray((big[y0:y0 + H, x0:x0 + W].astype(np.float32) * 0.55).astype(np.uint8))
        self.plan()
        if self.caption and self.cap_layer is None:
            self.cap_layer = self.make_caption(self.caption)

    def free(self):
        self.img = None
        self.bg = None

    def saliency(self):
        sc = 240.0 / max(self.iw, self.ih)
        sm = cv2.resize(self.img, (max(8, int(self.iw * sc)), max(8, int(self.ih * sc))), interpolation=cv2.INTER_AREA)
        lab = cv2.cvtColor(sm, cv2.COLOR_RGB2LAB).astype(np.float32)
        lab = cv2.GaussianBlur(lab, (0, 0), 2)
        mean = lab.reshape(-1, 3).mean(axis=0)
        sal = np.sqrt(((lab - mean) ** 2).sum(axis=2))
        h, w = sal.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        prior = np.exp(-(((xx / w - 0.5) / 0.45) ** 2 + ((yy / h - 0.5) / 0.45) ** 2))
        sal = sal * prior
        sal = np.maximum(sal - np.percentile(sal, 60), 0) ** 2
        tot = sal.sum()
        if tot < 1e-6:
            return (self.iw / 2, self.ih / 2)
        cx = (sal * xx).sum() / tot / w * self.iw
        cy = (sal * yy).sum() / tot / h * self.ih
        return (cx, cy)

    @staticmethod
    def span(center, length, lo, hi):
        if hi <= lo:
            return ((lo + hi) / 2, (lo + hi) / 2)
        length = min(length, hi - lo)
        a = clamp(center - length / 2, lo, hi - length)
        return (a, a + length)

    def plan(self):
        st = self.style
        zlo, zhi = st['zoom']
        moves = list(st['bewegungen'])
        if self.fit:
            moves = [m for m in moves if m in ('zoom_in', 'zoom_out', 'pan_lr', 'pan_rl')] or ['zoom_in']
            zlo, zhi = 1.0, 1.12
        zm = (zlo + zhi) / 2
        lm = self.prev.move if self.prev is not None else None
        m = self.rng.choice([x for x in moves if x != lm] or moves)
        sx, sy = self.sal
        if self.fit:
            sy = self.ih / 2

        def slack(z):
            return (self.iw - self.ww0 / z, self.ih - self.wh0 / z)

        zp = max(zm, 1.08)
        if m in ('pan_lr', 'pan_rl', 'diag'):
            sl = slack(zp)
            if sl[0] < 0.05 * self.ww0 / zp:
                m = 'tilt_up' if (sl[1] > sl[0] and not self.fit) else 'zoom_in'
        if m in ('tilt_up', 'tilt_down'):
            sl = slack(max(zm, 1.12))
            if sl[1] < 0.05 * self.wh0:
                m = 'zoom_in'
        self.move = m
        pan = st['pan']
        if m == 'zoom_in':
            z0, z1 = zlo, zhi
            c0 = (sx, sy)
            c1 = (lerp(sx, self.iw / 2, 0.15), lerp(sy, self.ih / 2, 0.15))
        elif m == 'zoom_out':
            z0, z1 = zhi, zlo
            c1 = (sx, sy)
            c0 = (lerp(sx, self.iw / 2, 0.15), lerp(sy, self.ih / 2, 0.15))
        elif m in ('pan_lr', 'pan_rl'):
            z0, z1 = zp, zp * 1.04
            ww = self.ww0 / zp
            a, b = self.span(sx, pan * ww, ww / 2, self.iw - ww / 2)
            if m == 'pan_rl':
                a, b = b, a
            c0, c1 = (a, sy), (b, sy)
        elif m in ('tilt_up', 'tilt_down'):
            z0, z1 = max(zm, 1.12), max(zm, 1.12) * 1.03
            wh = self.wh0 / z0
            a, b = self.span(sy, pan * 0.7 * wh, wh / 2, self.ih - wh / 2)
            if m == 'tilt_down':
                a, b = b, a
            c0, c1 = (sx, a), (sx, b)
        else:  # diag
            z0, z1 = zp, zp * 1.08
            ww, wh = self.ww0 / zp, self.wh0 / zp
            xa, xb = self.span(sx, pan * ww * 0.8, ww / 2, self.iw - ww / 2)
            ya, yb = self.span(sy, pan * 0.5 * wh, wh / 2, self.ih - wh / 2)
            if self.rng.random() < 0.5:
                xa, xb = xb, xa
            c0, c1 = (xa, ya), (xb, yb)
        self.z0, self.z1, self.c0, self.c1 = z0, z1, c0, c1

    def make_caption(self, text):
        marke = self.marke
        lay = text_layer(text, 54 * S, (255, 255, 255), marke, int(W * 0.66), 'Bold', spacing=0.0)
        bar = np.zeros((lay.shape[0], max(4, int(9 * S)), 4), np.uint8)
        bar[..., :3] = np.array(marke['orange'], np.uint8)
        bar[..., 3] = 255
        return np.concatenate([bar, np.zeros((lay.shape[0], int(14 * S), 4), np.uint8), lay], axis=1)

    # -- Kamera
    def matrix(self, t, E=None):
        p = (t - self.t0) / max(1e-6, self.t1 - self.t0)
        e = ease_cam(p)
        st = self.style
        z = lerp(self.z0, self.z1, e)
        if st['puls'] > 0 and len(self.beats):
            k = bisect.bisect_right(self.beats, t) - 1
            if k >= 0:
                z *= 1 + st['puls'] * math.exp(-(t - self.beats[k]) / 0.11)
        ww, wh = self.ww0 / z, self.wh0 / z
        s = H / wh
        cx = lerp(self.c0[0], self.c1[0], e)
        cy = lerp(self.c0[1], self.c1[1], e)
        sh = st['ruetteln'] * S
        if sh:
            ph = self.ph
            cx += (math.sin(t * 7.3 + ph[0]) + 0.6 * math.sin(t * 12.1 + ph[1])) * sh * 0.6 / s
            cy += (math.sin(t * 6.1 + ph[2]) + 0.6 * math.sin(t * 10.7 + ph[3])) * sh * 0.6 / s
        if ww < self.iw:
            cx = clamp(cx, ww / 2, self.iw - ww / 2)
        else:
            cx = self.iw / 2
        if wh < self.ih:
            cy = clamp(cy, wh / 2, self.ih - wh / 2)
        else:
            cy = self.ih / 2
        M = np.array([[s, 0, W / 2 - s * cx], [0, s, H / 2 - s * cy], [0, 0, 1]], dtype=np.float64)
        return M if E is None else E @ M

    def bg_matrix(self, t, E):
        p = clamp((t - self.t0) / max(1e-6, self.t1 - self.t0), 0, 1)
        sc = 1.0 + 0.06 * ease_cam(p)
        M = mat_translate_scale(sc, 0, 0)
        return M if E is None else E @ M

    def layer(self, t, E):
        M = self.matrix(t, E)
        if not self.fit:
            out = cv2.warpAffine(self.img, M[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            return out, rect_of(M, 0, 0, self.iw, self.ih) if E is not None else (0, 0, W, H)
        Mb = self.bg_matrix(t, E)
        out = cv2.warpAffine(self.bg, Mb[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        fg = cv2.warpAffine(self.img, M[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        r = rect_of(M, 0, 0, self.iw, self.ih)
        out[r[1]:r[3], r[0]:r[2]] = fg[r[1]:r[3], r[0]:r[2]]
        return out, rect_of(Mb, 0, 0, W, H) if E is not None else (0, 0, W, H)

    def update(self, t):
        if self.img is None and self.t0 - 1.0 <= t <= self.t1:
            self.load()
        elif self.img is not None and t > self.t1 + 0.2:
            self.free()


# ---------------------------------------------------------------- Übergänge
BASISDAUER = {'ueberblenden': 0.60, 'schieben': 0.48, 'wisch': 0.30, 'zoom': 0.42, 'blitz': 0.32, 'glitch': 0.32, 'burn': 0.75}


def uebergang_dauer(typ, tempo):
    return BASISDAUER[typ.split('_')[0]] * tempo


def trans_params(typ, p):
    q = smooth(p)
    A = dict(sc=1.0, dx=0.0, dy=0.0, op=1.0)
    B = dict(sc=1.0, dx=0.0, dy=0.0, op=1.0)
    fx = {}
    base = typ.split('_')[0]
    if base == 'ueberblenden':
        B['op'] = q
    elif base in ('schieben', 'wisch'):
        e = ease_cubic(p) if base == 'schieben' else smooth(smooth(p))
        d = typ[-1]
        if d == 'l':
            A['dx'], B['dx'] = -e * W, (1 - e) * W
        elif d == 'r':
            A['dx'], B['dx'] = e * W, -(1 - e) * W
        elif d == 'o':
            A['dy'], B['dy'] = -e * H, (1 - e) * H
        else:
            A['dy'], B['dy'] = e * H, -(1 - e) * H
    elif base == 'zoom':
        A['sc'] = 1 + 1.1 * q ** 2
        B['sc'] = 1.6 - 0.6 * q
        B['op'] = min(1.0, q * 1.7)
    elif base == 'blitz':
        A['sc'] = 1 + 0.10 * q
        B['sc'] = 1.10 - 0.10 * q
        B['op'] = 1.0 if p >= 0.5 else 0.0
        fx['blitz'] = math.sin(math.pi * clamp(p, 0, 1)) ** 2
    elif base == 'glitch':
        B['op'] = 1.0 if p >= 0.5 else 0.0
        fx['glitch'] = math.sin(math.pi * clamp(p, 0, 1)) ** 0.7
    elif base == 'burn':
        B['op'] = q
        A['sc'] = 1 + 0.04 * q
        B['sc'] = 1.04 - 0.04 * q
        fx['burn'] = math.sin(math.pi * clamp(p, 0, 1)) ** 1.3
    return A, B, fx


# ---------------------------------------------------------------- Effekte
class Effekte:
    def __init__(self, style, seed):
        self.st = style
        self.rng = np.random.RandomState(seed)
        f = style['farbe']
        x = np.arange(256, dtype=np.float32) / 255.0
        y = np.power(x, f.get('gamma', 1.0))
        y = 0.5 + (y - 0.5) * f['kontrast']
        luts = []
        for c in range(3):
            lift = f['schatten'][c] / 255.0 * (1 - x) ** 2
            yc = (y + lift) * f['lichter'][c] ** (x)
            luts.append(np.clip(yc * 255.0, 0, 255).astype(np.uint8))
        self.luts = luts
        self.sat = f['sat']
        # Vignette
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 1.414
        v = 1 - style['vignette'] * np.clip(r, 0, 1) ** 2.2
        self.vig = np.repeat(np.clip(v * 255, 0, 255).astype(np.uint8)[..., None], 3, axis=2)
        # Korn: sechs Muster, werden reihum benutzt
        self.korn = []
        if style['korn'] > 0:
            for _ in range(6):
                n = self.rng.randn(H // 2, W // 2).astype(np.float32)
                n = cv2.GaussianBlur(n, (0, 0), 0.6)
                n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)
                n = np.clip(128 + n * style['korn'] * 1.4, 0, 255).astype(np.uint8)
                self.korn.append(cv2.merge([n, n, n]))
        # Lichtleck-Farbflächen
        self.leak_seed = self.rng.uniform(0, 6.28, size=(6,))
        lh, lw = max(8, H // 8), max(8, W // 8)
        self.leak_grid = np.mgrid[0:lh, 0:lw].astype(np.float32)
        self.leak_size = (lw, lh)

    def grade(self, fr):
        fr = cv2.merge([cv2.LUT(fr[..., c], self.luts[c]) for c in range(3)])
        if abs(self.sat - 1) > 0.01:
            g = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)
            g3 = cv2.merge([g, g, g])
            fr = cv2.addWeighted(fr, self.sat, g3, 1 - self.sat, 0)
        return fr

    def bloom(self, fr, k):
        if k <= 0:
            return fr
        sm = cv2.resize(fr, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(sm, cv2.COLOR_RGB2GRAY).astype(np.float32)
        m = np.clip((g - 185.0) / 70.0, 0, 1)[..., None]
        glow = cv2.GaussianBlur(sm.astype(np.float32) * m, (0, 0), 7 * S + 1)
        glow = cv2.resize(np.clip(glow, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)
        return cv2.addWeighted(fr, 1.0, glow, k * 2.2, 0)

    def leak(self, t):
        lw, lh = self.leak_size
        yy, xx = self.leak_grid
        out = np.zeros((lh, lw, 3), np.float32)
        farben = [(1.0, 0.42, 0.04), (1.0, 0.16, 0.05), (1.0, 0.72, 0.18), (0.9, 0.25, 0.30), (1.0, 0.5, 0.1), (1.0, 0.85, 0.4)]
        for i in range(6):
            ph = self.leak_seed[i]
            bx = (0.5 + 0.55 * math.sin(t * (0.55 + 0.17 * i) + ph)) * lw
            by = (0.5 + 0.55 * math.cos(t * (0.43 + 0.13 * i) + ph * 1.7)) * lh
            sg = lw * (0.28 + 0.07 * (i % 3))
            g = np.exp(-(((xx - bx) ** 2 + (yy - by) ** 2) / (2 * sg * sg)))
            out += g[..., None] * np.array(farben[i], np.float32) * (0.55 + 0.45 * math.sin(t * 3.1 + ph * 2))
        return np.clip(out, 0, 1)

    def screen(self, fr, leak_small, amount):
        lk = cv2.resize((leak_small * 255 * amount).clip(0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)
        inv = cv2.bitwise_not(fr)
        inv_l = cv2.bitwise_not(lk)
        return cv2.bitwise_not(cv2.multiply(inv, inv_l, scale=1 / 255.0))

    def glitch(self, fr, amount, n):
        rs = np.random.RandomState(n * 31 + 7)
        out = fr.copy()
        for _ in range(int(4 + 6 * amount)):
            y0 = rs.randint(0, H - 4)
            hh = rs.randint(int(12 * S), int(150 * S))
            dx = int(rs.randint(-1, 2) * rs.randint(int(30 * S), int(170 * S)) * amount)
            y1 = min(H, y0 + hh)
            out[y0:y1] = np.roll(out[y0:y1], dx, axis=1)
        d = int(14 * S * amount)
        if d:
            out[..., 0] = np.roll(out[..., 0], d, axis=1)
            out[..., 2] = np.roll(out[..., 2], -d, axis=1)
        return out


# ---------------------------------------------------------------- Zeitplan
class Plan:
    pass


def baue_plan(fotos, style, marke, cfg, beatinfo, seed, bildtexte):
    rng = random.Random(seed)
    bt = beatinfo['times']
    iv = float(np.median(np.diff(bt)))
    phase = beatinfo['phase']
    off = phase if len(bt) > phase + 40 else 0

    def T(i):
        return beat_zeit(bt, off + i)

    min_d, max_d = 0.9, 3.8
    # Segmente: Intro, Fotos, Abspann (in Beats)
    seg = []
    intro_an = cfg.get('intro', 'an').lower() != 'aus'
    outro_an = cfg.get('abspann_an', 'an').lower() != 'aus'
    pat = style['muster']
    if intro_an:
        n = 2
        while T(n) < 2.7:
            n += 2
        seg.append(('intro', n))
    for i, f in enumerate(fotos):
        n = pat[i % len(pat)]
        while n * iv < min_d:
            n *= 2
        while n * iv > max_d and n % 2 == 0:
            n //= 2
        seg.append(('foto', n, f))
    if outro_an:
        n = 2
        while n * iv < 3.6:
            n += 2
        seg.append(('abspann', n))
    # Gewünschte Gesamtlänge (grob): Mustervielfache anpassen
    ziel = cfg.get('dauer')
    if ziel:
        try:
            ziel = float(ziel)
        except ValueError:
            ziel = None
    cum, ends = 0, []
    for s in seg:
        cum += s[1]
        ends.append(cum)
    ende_zeit = T(cum)
    if ziel and ende_zeit > 0:
        # nur kürzen oder strecken, indem Foto-Beats halbiert/verdoppelt werden
        for _ in range(3):
            fotoseg = [k for k, s in enumerate(seg) if s[0] == 'foto']
            if not fotoseg:
                break
            if ende_zeit > ziel * 1.25:
                for k in fotoseg:
                    if seg[k][1] % 2 == 0 and seg[k][1] * iv / 2 >= min_d:
                        seg[k] = (seg[k][0], seg[k][1] // 2, seg[k][2])
            elif ende_zeit < ziel * 0.7:
                for k in fotoseg:
                    if seg[k][1] * 2 * iv <= max_d + 1.0:
                        seg[k] = (seg[k][0], seg[k][1] * 2, seg[k][2])
            cum, ends = 0, []
            for s in seg:
                cum += s[1]
                ends.append(cum)
            ende_zeit = T(cum)
    cuts = [T(e) for e in ends[:-1]]
    end = T(ends[-1])
    # Übergangstypen und -dauern
    typen, last = [], None
    for k in range(len(cuts)):
        a, b = seg[k][0], seg[k + 1][0]
        if a == 'intro':
            typ = style['intro_uebergang']
        elif b == 'abspann':
            typ = style['outro_uebergang']
        else:
            pool = [x for x in style['uebergaenge'] if x != last] or style['uebergaenge']
            typ = rng.choice(pool)
        last = typ
        typen.append(typ)
    durs = []
    for k, typ in enumerate(typen):
        d = uebergang_dauer(typ, style['tempo'])
        l0 = cuts[k] - (cuts[k - 1] if k > 0 else 0)
        l1 = (cuts[k + 1] if k + 1 < len(cuts) else end) - cuts[k]
        durs.append(min(d, 0.55 * min(l0, l1)))
    p = Plan()
    p.seg, p.cuts, p.end, p.typen, p.durs = seg, cuts, end, typen, durs
    p.trans = [(cuts[k], durs[k], typen[k]) for k in range(len(cuts))]
    p.bpm = 60.0 / iv
    return p


# ---------------------------------------------------------------- Renderer
class Reel:
    def __init__(self, fotos, style, marke, cfg, beatinfo, seed, vorschau):
        self.style, self.marke, self.cfg = style, marke, cfg
        self.beatinfo = beatinfo
        self.beats = list(map(float, beatinfo['times']))
        self.plan = baue_plan(fotos, style, marke, cfg, beatinfo, seed, cfg['bildtexte'])
        pl = self.plan
        self.clips = []
        prev_photo = None
        n_foto = 0
        logo_key = cfg.get('logo', 'standard').lower()
        if logo_key == 'kein':
            lp = ''
        else:
            lp = marke.get('logos', {}).get(logo_key) or marke.get('logo') or ''
        logo = os.path.join(BASE, lp) if lp else ''
        for k, s in enumerate(pl.seg):
            t0 = 0.0 if k == 0 else pl.cuts[k - 1] - pl.durs[k - 1] / 2
            t1 = pl.end if k == len(pl.seg) - 1 else pl.cuts[k] + pl.durs[k] / 2
            if s[0] == 'intro':
                tx = []
                if cfg.get('titel'):
                    tx.append((cfg['titel'], 92, (255, 255, 255), 'Bold', 0.01))
                if cfg.get('untertitel'):
                    tx.append((cfg['untertitel'], 50, tuple(marke['orange']), 'SemiBold', 0.02))
                c = SceneClip('intro', t0, t1, marke, tx, logo)
            elif s[0] == 'abspann':
                tx = []
                for i, z in enumerate(cfg['abspann']):
                    tx.append((z, 64 if i == 0 else 48, (255, 255, 255) if i == 0 else tuple(marke['orange']), 'Bold' if i == 0 else 'SemiBold', 0.01))
                c = SceneClip('abspann', t0, t1, marke, tx, logo)
            else:
                name = os.path.basename(s[2])
                cap = cfg['bildtexte'].get(name.lower())
                c = PhotoClip(s[2], t0, t1, n_foto, style, cfg.get('bildformat', 'auto').lower(), self.beats, prev_photo, cap)
                c.marke = marke
                prev_photo = c
                n_foto += 1
            self.clips.append(c)
        self.fx = Effekte(style, seed)
        self.verschluss = style['verschluss']
        self.nmax = 28
        self.korn_i = 0

    # -- Lage in der Zeit
    def locate(self, t):
        pl = self.plan
        n_done = 0
        for j, (c, d, typ) in enumerate(pl.trans):
            if c - d / 2 <= t < c + d / 2:
                return 't', j, (t - (c - d / 2)) / d
            if t >= c + d / 2:
                n_done = j + 1
        return 'c', n_done, 0.0

    def active_layers(self, t):
        """Liste (Clip, Matrix-E) der gerade sichtbaren Schichten, plus Übergangsangaben."""
        kind, i, p = self.locate(t)
        if kind == 'c':
            return kind, i, p, None, [(self.clips[i], None)]
        A, B, fx = trans_params(self.plan.typen[i], p)
        EA = None if (A['sc'] == 1 and A['dx'] == 0 and A['dy'] == 0) else mat_translate_scale(A['sc'], A['dx'], A['dy'])
        EB = None if (B['sc'] == 1 and B['dx'] == 0 and B['dy'] == 0) else mat_translate_scale(B['sc'], B['dx'], B['dy'])
        return kind, i, p, (A, B, fx), [(self.clips[i], EA), (self.clips[i + 1], EB)]

    def compose(self, t):
        for c in self.clips:
            c.update(t)
        kind, i, p, tp, layers = self.active_layers(t)
        if kind == 'c':
            fr, _ = layers[0][0].layer(t, None)
            return fr, {}
        A, B, fx = tp
        (ca, ea), (cb, eb) = layers
        fa, ra = ca.layer(t, ea)
        out = fa
        if A['op'] < 0.999:
            out = cv2.convertScaleAbs(out, alpha=A['op'])
        else:
            out = fa.copy() if B['op'] > 0 else fa
        if B['op'] > 0:
            fb, rb = cb.layer(t, eb)
            x0, y0, x1, y1 = rb
            if x1 > x0 and y1 > y0:
                if B['op'] >= 0.999:
                    out[y0:y1, x0:x1] = fb[y0:y1, x0:x1]
                else:
                    out[y0:y1, x0:x1] = cv2.addWeighted(out[y0:y1, x0:x1], 1 - B['op'], fb[y0:y1, x0:x1], B['op'], 0)
        return out, fx

    def disp(self, t, dt):
        """Größte Bildverschiebung (Pixel) zwischen t-dt und t: bestimmt, wie viele Teilbilder gemittelt werden."""
        kind, i, p, tp, layers = self.active_layers(t)
        pts = np.array([[0, 0, 1], [W, 0, 1], [0, H, 1], [W, H, 1], [W / 2, H / 2, 1]], dtype=np.float64).T
        best = 0.0
        kind2, i2, p2, tp2, layers2 = self.active_layers(max(0.0, t - dt))
        for (c, E) in layers:
            if not isinstance(c, PhotoClip):
                M1 = np.eye(3) if E is None else E
                other = [e for (cc, e) in layers2 if cc is c]
                M0 = np.eye(3) if not other or other[0] is None else other[0]
                inv = np.linalg.inv(M1)
                P = M0 @ inv @ pts
                best = max(best, float(np.abs(P[:2] - pts[:2]).max()))
                continue
            if c.img is None:
                continue
            M1 = c.matrix(t, E)
            other = [e for (cc, e) in layers2 if cc is c]
            if not other:
                continue
            M0 = c.matrix(max(0.0, t - dt), other[0])
            P = M0 @ np.linalg.inv(M1) @ pts
            best = max(best, float(np.abs(P[:2] - pts[:2]).max()))
        return best

    def caption_alpha(self, t):
        """Bildtext: einblenden nach dem Schnitt, ausblenden vor dem nächsten."""
        kind, i, p, tp, layers = self.active_layers(t)
        c = layers[0][0]
        if not isinstance(c, PhotoClip) or c.cap_layer is None:
            return None, 0
        pl = self.plan
        start = pl.cuts[i - 1] + 0.35 if i > 0 else c.t0 + 0.35
        stop = pl.cuts[i] - pl.durs[i] / 2 - 0.15 if i < len(pl.cuts) else c.t1
        a = ease_out((t - start) / 0.4) * clamp((stop - t) / 0.3, 0, 1)
        return (c.cap_layer, a) if a > 0.01 else (None, 0)

    def post(self, fr, t, n, fx, scene_only):
        st = self.style
        f = self.fx
        if not scene_only:
            fr = f.grade(fr)
            fr = f.bloom(fr, st['bloom'])
        leak_amt = st['leck'] if not scene_only else 0
        if 'burn' in fx and st['burn'] > 0:
            amt = fx['burn'] * st['burn']
            fr = f.screen(fr, f.leak(t * 1.6), amt * 1.25)
            fr = cv2.addWeighted(fr, 1.0, np.full_like(fr, 255), 0.18 * amt, 0)
        elif 'burn' in fx:
            fr = f.screen(fr, f.leak(t * 1.6), fx['burn'] * 0.8)
        elif leak_amt > 0:
            fr = f.screen(fr, f.leak(t), leak_amt)
        if 'blitz' in fx:
            fr = cv2.addWeighted(fr, 1 - 0.9 * fx['blitz'], np.full_like(fr, 255), 0.9 * fx['blitz'], 0)
        if 'glitch' in fx:
            fr = f.glitch(fr, fx['glitch'], n)
        lay, a = self.caption_alpha(t)
        if lay is not None:
            x = int(W * 0.075)
            y = int(H * 0.60) + int((1 - a) * 18 * S)
            fr = fr.copy() if not fr.flags.writeable else fr
            paste_rgba(fr, lay, x, y, a)
        fr = cv2.multiply(fr, f.vig, scale=1 / 255.0)
        if f.korn:
            fr = cv2.addWeighted(fr, 1.0, f.korn[n % len(f.korn)], 1.0, -128)
        # Ein- und Ausblenden
        end = self.plan.end
        k = 1.0
        if t < 0.18:
            k = t / 0.18
        if t > end - 0.7:
            k = min(k, clamp((end - t) / 0.7, 0, 1))
        if k < 0.999:
            fr = cv2.convertScaleAbs(fr, alpha=max(k, 0.0))
        return fr

    def render_frame(self, n):
        T = n / FPS
        dt = self.verschluss / FPS
        for c in self.clips:
            c.update(T)
        d = self.disp(T, dt)
        nsub = int(clamp(math.ceil(d / 2.0), 1, self.nmax))
        kind, i, p, tp, layers = self.active_layers(T)
        scene_only = kind == 'c' and isinstance(layers[0][0], SceneClip)
        if nsub == 1:
            fr, fx = self.compose(T)
        else:
            acc = None
            fx = {}
            for k in range(nsub):
                tk = max(0.0, T + dt * ((k + 0.5) / nsub - 0.5))
                f1, fx1 = self.compose(tk)
                if acc is None:
                    acc = np.zeros(f1.shape, np.float32)
                cv2.accumulate(f1, acc)
                if k == nsub // 2:
                    fx = fx1
            fr = cv2.convertScaleAbs(acc, alpha=1.0 / nsub)
        fr = np.ascontiguousarray(fr)
        return self.post(fr, T, n, fx, scene_only), nsub


# ---------------------------------------------------------------- Ausgabe
def finde_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return 'ffmpeg'


def rendere(reel, ausgabe, musik, vorschau, max_frames=None, still_nur=None):
    ffmpeg = finde_ffmpeg()
    total = int(math.ceil(reel.plan.end * FPS))
    if max_frames:
        total = min(total, max_frames)
    crf = '24' if vorschau else '20'
    cmd = [ffmpeg, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-']
    if musik:
        cmd += ['-stream_loop', '-1', '-i', musik]
    cmd += ['-map', '0:v']
    if musik:
        fade = 1.2
        kette = audio_filter(_liste(reel.cfg.get('audio', '')))
        vor = kette + ',' if kette else ''
        cmd += ['-map', '1:a', '-af', f'{vor}afade=t=in:st=0:d=0.4,afade=t=out:st={max(0, reel.plan.end - fade):.2f}:d={fade}',
                '-c:a', 'aac', '-b:a', '192k', '-ar', '48000']
    cmd += ['-t', f'{total / FPS:.3f}', '-c:v', 'libx264', '-preset', 'fast' if vorschau else 'medium', '-crf', crf,
            '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-maxrate', '14M', '-bufsize', '28M', '-r', str(FPS), '-movflags', '+faststart',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', ausgabe]
    os.makedirs(os.path.join(BASE, 'pruefung'), exist_ok=True)
    logp = os.path.join(BASE, 'pruefung', 'ffmpeg-log.txt')
    lf = open(logp, 'wb')
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=lf, stdout=lf, creationflags=KEIN_FENSTER)
    t0 = time.time()
    subs = 0
    try:
        for n in range(total):
            fr, ns = reel.render_frame(n)
            subs += ns
            proc.stdin.write(fr.tobytes())
            if n % 15 == 0:
                el = time.time() - t0
                rest = el / (n + 1) * (total - n - 1)
                print(f'\r  Bild {n + 1} von {total}  (noch etwa {int(rest // 60)} Min {int(rest % 60):02d} s)   ', end='', flush=True)
        proc.stdin.close()
        proc.wait()
    except BrokenPipeError:
        pass
    finally:
        lf.close()
    print(f'\r  Fertig: {total} Bilder in {time.time() - t0:.0f} s, im Mittel {subs / max(1, total):.1f} Teilbilder je Bild.        ')
    if proc.returncode != 0:
        with open(logp, 'rb') as f:
            print(f.read().decode('utf-8', 'replace')[-1500:])
        raise RuntimeError('FFmpeg meldet einen Fehler.')


def norm_name(s):
    return ''.join(ch for ch in s.lower() if ch.isalnum())


def finde_stil(name, stile):
    """Stilname aus reel.txt oder Menü: Schlüssel oder Anzeigename, Groß-/Kleinschreibung und Sonderzeichen egal."""
    n = norm_name(name)
    for k, v in stile.items():
        if k.startswith('_'):
            continue
        if n in (norm_name(k), norm_name(v.get('name', ''))):
            return k
    return None


# ---------------------------------------------------------------- Eigener Stil (Anpassungen je Reel)
UEBERGAENGE_ALLE = ['ueberblenden', 'schieben_l', 'schieben_r', 'schieben_o', 'schieben_u', 'wisch_l', 'wisch_r', 'zoom', 'blitz', 'glitch', 'burn']
BEWEGUNGEN_ALLE = ['zoom_in', 'zoom_out', 'pan_lr', 'pan_rl', 'tilt_up', 'tilt_down', 'diag']
# Effekt: (Stilwert, Stärke, wenn der Stil den Effekt nicht hat und er dazugeschaltet wird)
EFFEKTE_ALLE = {'wackeln': ('ruetteln', 4), 'unschaerfe': ('verschluss', 0.6), 'glueh': ('bloom', 0.15),
                'leck': ('leck', 0.1), 'vignette': ('vignette', 0.3), 'korn': ('korn', 4), 'farbe': (None, None)}
FARBE_NEUTRAL = {'kontrast': 1.0, 'sat': 1.0, 'gamma': 1.0, 'schatten': [0, 0, 0], 'lichter': [1.0, 1.0, 1.0]}
# Audio-Effekte: nur eingebaute FFmpeg-Filter, in dieser Reihenfolge angewendet
AUDIO_EFFEKTE = {
    'tiefpass': 'lowpass=f=1800',
    'hochpass': 'highpass=f=250',
    'bass': 'bass=g=6',
    'hoehen': 'treble=g=4',
    'phaser': 'aphaser=type=t:speed=0.5',
    'flanger': 'flanger',
    'chorus': 'chorus=0.6:0.9:50|60:0.4|0.32:0.25|0.4:2|1.3',
    'tremolo': 'tremolo=f=5:d=0.5',
    'echo': 'aecho=0.8:0.88:350:0.45',
    'hall': 'aecho=0.8:0.85:40|70|110|160:0.4|0.32|0.25|0.18',
    'laut': 'loudnorm=I=-14:TP=-1.5:LRA=11',
}


def _liste(s):
    return [x.strip().lower() for x in str(s).replace(';', ',').split(',') if x.strip()]


def audio_filter(namen):
    """Filterkette für die gewählten Audio-Effekte (Liste von Namen), leer wenn keine."""
    namen = set(namen)
    return ','.join(f for k, f in AUDIO_EFFEKTE.items() if k in namen)


def passe_stil_an(style, cfg):
    """Übernimmt die Anpassungen aus reel.txt (uebergaenge, bewegungen, effekte) in den Stil. Gibt Hinweise zurück."""
    hinweise = []
    if cfg.get('uebergaenge'):
        l = [x for x in _liste(cfg['uebergaenge']) if x in UEBERGAENGE_ALLE]
        if not l:
            raise SystemExit('uebergaenge: keiner der Namen ist bekannt. Möglich: ' + ', '.join(UEBERGAENGE_ALLE))
        style['uebergaenge'] = l
        hinweise.append('Übergänge angepasst: ' + ', '.join(l))
    if cfg.get('bewegungen'):
        l = [x for x in _liste(cfg['bewegungen']) if x in BEWEGUNGEN_ALLE]
        if not l:
            raise SystemExit('bewegungen: keiner der Namen ist bekannt. Möglich: ' + ', '.join(BEWEGUNGEN_ALLE))
        style['bewegungen'] = l
        hinweise.append('Kamerafahrten angepasst: ' + ', '.join(l))
    if 'effekte' in cfg:
        an = set(_liste(cfg['effekte']))
        unbekannt = an - set(EFFEKTE_ALLE)
        if unbekannt:
            raise SystemExit('effekte: unbekannt: ' + ', '.join(sorted(unbekannt)) + '. Möglich: ' + ', '.join(EFFEKTE_ALLE))
        for k, (key, std) in EFFEKTE_ALLE.items():
            if k == 'farbe':
                if k not in an:
                    style['farbe'] = dict(FARBE_NEUTRAL)
                continue
            if k not in an:
                style[key] = 0
            elif not style.get(key):
                style[key] = std
        hinweise.append('Effekte: ' + (', '.join(sorted(an)) if an else 'keine'))
    return style, hinweise


def sammle_fotos(ordner):
    """Bilder des Ordners. Gibt es eine reihenfolge.txt (vom Fenster geschrieben), zählen nur die dort genannten Bilder, in dieser Reihenfolge."""
    p = os.path.join(ordner, 'reihenfolge.txt')
    if os.path.exists(p):
        out = []
        with open(p, 'r', encoding='utf-8-sig') as f:
            for z in f:
                z = z.strip()
                fp = os.path.join(ordner, z)
                if z and not z.startswith('#') and z.lower().endswith(BILD_ENDUNGEN) and os.path.isfile(fp):
                    out.append(fp)
        return out
    fs =[os.path.join(ordner, f) for f in sorted(os.listdir(ordner), key=lambda s: s.lower())
          if f.lower().endswith(BILD_ENDUNGEN)]
    return fs


def main(argv=None):
    ap = argparse.ArgumentParser(description='Reel aus Bildern bauen')
    ap.add_argument('--ordner', required=True, help='Ordner mit den Bildern (und optional reel.txt)')
    ap.add_argument('--stil', help='motorsport, action, messe, produkt, werkstatt, brakeporn, showshine')
    ap.add_argument('--musik', help='Musikdatei (mp3, wav, m4a ...)')
    ap.add_argument('--ausgabe', help='Zieldatei (.mp4)')
    ap.add_argument('--vorschau', action='store_true', help='kleine, schnelle Vorschau (540x960)')
    ap.add_argument('--dauer', help='gewünschte Länge in Sekunden (ungefähr)')
    ap.add_argument('--zufall', type=int, default=1, help='Zahl für die Zufallsauswahl (anderer Wert = andere Abfolge)')
    ap.add_argument('--bpm', help='Tempo von Hand vorgeben, falls die Taktfindung danebenliegt')
    ap.add_argument('--max-bilder', type=int)
    ap.add_argument('--frames', type=int, help='nur die ersten N Bilder rendern (Test)')
    a = ap.parse_args(argv)

    ordner = os.path.abspath(a.ordner)
    cfg = lese_reel_txt(ordner)
    if a.stil:
        cfg['stil'] = a.stil
    if a.musik:
        cfg['musik'] = a.musik
    if a.dauer:
        cfg['dauer'] = a.dauer
    if a.bpm:
        cfg['bpm'] = a.bpm
    stile = lade_stile()
    marke = read_json(os.path.join(BASE, 'marke.json'))
    key = finde_stil(cfg.get('stil', 'motorsport'), stile)
    if key is None:
        raise SystemExit('Unbekannter Stil: ' + cfg.get('stil', '') + '. Möglich: ' + ', '.join(k for k in stile if not k.startswith('_')))
    style = dict(stile[key])
    pz = str(cfg.get('puls', '')).strip().lower().replace(',', '.')
    if pz:
        stufen = {'aus': 0.0, 'schwach': 0.012, 'mittel': 0.025, 'stark': 0.045}
        try:
            style['puls'] = stufen[pz] if pz in stufen else max(0.0, float(pz))
        except ValueError:
            raise SystemExit('Unbekannter Wert bei puls: ' + pz + ' (aus, schwach, mittel, stark oder eine Zahl)')
    style, hinweise = passe_stil_an(style, cfg)
    fotos = sammle_fotos(ordner)
    if a.max_bilder:
        fotos = fotos[:a.max_bilder]
    if not fotos:
        raise SystemExit('Im Ordner liegen keine Bilder.')
    set_canvas(0.5 if a.vorschau else 1.0)
    musik = cfg.get('musik')
    if musik and not os.path.isabs(musik):
        musik = os.path.join(BASE, musik) if os.path.exists(os.path.join(BASE, musik)) else os.path.join(ordner, musik)
    print(f'Stil: {style["name"]}  |  Bilder: {len(fotos)}  |  Musik: {os.path.basename(musik) if musik else "keine"}')
    for h in hinweise:
        print('  ' + h)
    if musik and cfg.get('audio'):
        print('  Audio-Effekte: ' + ', '.join(sorted(_liste(cfg['audio']))))
    fest = cfg.get('takt', 'erkennen').lower() in ('fest', 'aus', 'nein')
    try:
        fest_bpm = float(str(cfg.get('bpm', '')).replace(',', '.') or 120.0)
        fest_start = float(str(cfg.get('taktstart', '')).replace(',', '.') or 0.0)
    except ValueError:
        raise SystemExit('Tempo und Takt-Start müssen Zahlen sein.')
    if musik and not fest:
        print('  Takt wird gesucht ...')
        absch = lese_abschnitt(cfg.get('messung', ''))
        if absch and not cfg.get('bpm'):
            print(f'  Tempo wird nur zwischen {absch[0]:g} s und {absch[1]:g} s gemessen.')
        bi = analyse_musik(musik, cfg.get('bpm'), absch)
        print(f'  Tempo etwa {bi["tempo"]:.0f} Schläge pro Minute, {len(bi["times"])} Schläge gefunden.')
    else:
        bi = raster_ohne_musik(fest_bpm, 600.0, fest_start)
        print(f'  Fester Takt von {fest_bpm:g} Schlägen pro Minute' + (f', erster Schlag bei {fest_start:g} s' if fest_start else '') +
              (' (Musik läuft ohne Takterkennung).' if musik else ' (ohne Musik).'))
    reel = Reel(fotos, style, marke, cfg, bi, a.zufall, a.vorschau)
    pl = reel.plan
    print(f'  Länge: {pl.end:.1f} s, {len(pl.cuts)} Schnitte.')
    for k, (c, d, typ) in enumerate(pl.trans):
        print(f'    Schnitt {k + 1:2d} bei {c:5.2f} s: {typ} ({d:.2f} s)')
    out = a.ausgabe
    if not out:
        os.makedirs(os.path.join(BASE, 'ausgabe'), exist_ok=True)
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M')
        out = os.path.join(BASE, 'ausgabe', f'{os.path.basename(ordner)}_{key}{"_vorschau" if a.vorschau else ""}_{stamp}.mp4')
    rendere(reel, out, musik, a.vorschau, a.frames)
    print('Datei: ' + out)
    return out


if __name__ == '__main__':
    main()






