# -*- coding: utf-8 -*-
"""Fenster für die ReelMaschine: Bilder, Reihenfolge, Bildtexte, Stil, Musik, Texte, Reel bauen."""
import os, sys, re, json, shutil, subprocess, threading, queue, time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import reel

EINGANG = os.path.join(BASE, 'eingang')
MUSIKORDNER = os.path.join(BASE, 'musik')
AUSGABE = os.path.join(BASE, 'ausgabe')
MUSIK_ENDUNGEN = ('.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac')
BILDER = reel.BILD_ENDUNGEN
KEINE_MUSIK = 'ohne Musik (fester Takt, zum Ausprobieren)'
def _logos_lesen():
    # Logo-Auswahl aus marke.json: jeder Eintrag unter "logos" wird ein Menuepunkt, dazu "Kein Logo"
    try:
        with open(os.path.join(BASE, 'marke.json'), encoding='utf-8') as f:
            namen = list(json.load(f).get('logos', {}).keys())
    except (OSError, ValueError):
        namen = []
    return [(n.capitalize(), n) for n in namen] + [('Kein Logo', 'kein')]


LOGOS = _logos_lesen()
FORMATE = [('Automatisch (Bild füllt den Schirm)', ''), ('Ganzes Bild zeigen, unscharfer Hintergrund', 'ganz')]
TAKTE = [('Aus der Musik erkennen', ''), ('Fest nach Tempo (keine Erkennung)', 'fest')]
UEBERGANG_NAMEN = [('ueberblenden', 'Überblenden'), ('schieben_l', 'Schieben nach links'), ('schieben_r', 'Schieben nach rechts'),
                   ('schieben_o', 'Schieben nach oben'), ('schieben_u', 'Schieben nach unten'), ('wisch_l', 'Wischer nach links'),
                   ('wisch_r', 'Wischer nach rechts'), ('zoom', 'Zoom-Durchstoß'), ('blitz', 'Blitz'), ('glitch', 'Glitch'),
                   ('burn', 'Burn (Überbelichtung)')]
BEWEGUNG_NAMEN = [('zoom_in', 'Zoom hinein'), ('zoom_out', 'Zoom heraus'), ('pan_lr', 'Schwenk von links nach rechts'),
                  ('pan_rl', 'Schwenk von rechts nach links'), ('tilt_up', 'Neigung nach oben'), ('tilt_down', 'Neigung nach unten'),
                  ('diag', 'Diagonale')]
EFFEKT_NAMEN = [('wackeln', 'Handkamera-Wackeln'), ('unschaerfe', 'Bewegungsunschärfe'), ('glueh', 'Glühen heller Stellen'),
                ('leck', 'Lichtlecks (Streulicht)'), ('vignette', 'Vignette (dunkle Ränder)'), ('korn', 'Filmkorn'),
                ('farbe', 'Farbgebung des Stils')]
AUDIO_NAMEN = [('tiefpass', 'Tiefpass (dumpf, wie hinter einer Wand)'), ('hochpass', 'Hochpass (dünn, wie Telefon)'),
               ('bass', 'Bass anheben'), ('hoehen', 'Höhen anheben'), ('phaser', 'Phaser'), ('flanger', 'Flanger'),
               ('chorus', 'Chorus (breiterer Klang)'), ('tremolo', 'Tremolo (Lautstärke zittert)'), ('echo', 'Echo'),
               ('hall', 'Hall (einfach, aus Echos gebaut)'), ('laut', 'Lautstärke angleichen')]
PULSE = [('Wie im Stil', ''), ('Aus', 'aus'), ('Schwach', 'schwach'), ('Mittel', 'mittel'), ('Stark', 'stark')]
BEKANNT = {'uebergaenge', 'bewegungen', 'effekte', 'audio', 'puls', 'messung','takt','taktstart','stil', 'titel', 'untertitel', 'abspann', 'intro', 'abspann_an', 'logo', 'dauer', 'bpm', 'bildformat', 'musik', 'bildtexte'}


BG = '#16181d'       # Hintergrund
FELD = '#252932'     # Eingabefelder
RAND = '#343944'     # Linien
TEXT = '#e9ebef'
MUTED = '#9aa1ad'    # Nebentext
AKZENT = '#f39326'   # Akzentfarbe des Fensters
AKZENT_DUNKEL = '#d27a14'
WARN = '#ff7b7b'
PANEL = '#101216'
SR = 44100           # Abtastrate der Wellenform und des Zuschnitts
SCHRIFT = 'Segoe UI'


def stil_anwenden(root):
    root.configure(background=BG)
    root.option_add('*Font', (SCHRIFT, 10))
    root.option_add('*TCombobox*Listbox.background', FELD)
    root.option_add('*TCombobox*Listbox.foreground', TEXT)
    root.option_add('*TCombobox*Listbox.selectBackground', AKZENT)
    root.option_add('*TCombobox*Listbox.selectForeground', '#111111')
    root.option_add('*TCombobox*Listbox.font', (SCHRIFT, 10))
    st = ttk.Style()
    st.theme_use('clam')
    st.configure('.', background=BG, foreground=TEXT, fieldbackground=FELD, bordercolor=RAND,
                 lightcolor=BG, darkcolor=BG, troughcolor=FELD, focuscolor=BG, font=(SCHRIFT, 10))
    st.configure('TFrame', background=BG)
    st.configure('TLabel', background=BG, foreground=TEXT)
    st.configure('Nebentext.TLabel', foreground=MUTED, font=(SCHRIFT, 9))
    st.configure('Titel.TLabel', font=(SCHRIFT, 20, 'bold'), foreground=TEXT)
    st.configure('TitelAkzent.TLabel', font=(SCHRIFT, 20, 'bold'), foreground=AKZENT)
    st.configure('Info.TLabel', foreground=MUTED)
    st.configure('TLabelframe', background=BG, bordercolor=RAND, relief='solid', borderwidth=1, lightcolor=RAND, darkcolor=RAND)
    st.configure('TLabelframe.Label', background=BG, foreground=AKZENT, font=(SCHRIFT, 10, 'bold'))
    st.configure('TButton', background=FELD, foreground=TEXT, bordercolor=RAND, relief='flat', padding=(12, 6),
                 lightcolor=FELD, darkcolor=FELD, focusthickness=0)
    st.map('TButton', background=[('disabled', BG), ('pressed', '#3a3f4b'), ('active', '#313641')],
           foreground=[('disabled', '#5c6370')], bordercolor=[('active', AKZENT)])
    st.configure('Akzent.TButton', background=AKZENT, foreground='#161616', bordercolor=AKZENT, font=(SCHRIFT, 10, 'bold'),
                 padding=(16, 9), lightcolor=AKZENT, darkcolor=AKZENT)
    st.map('Akzent.TButton', background=[('disabled', '#3a3f4b'), ('pressed', AKZENT_DUNKEL), ('active', '#ffa63d')],
           foreground=[('disabled', '#7b828e')], bordercolor=[('disabled', '#3a3f4b')])
    st.configure('TEntry', fieldbackground=FELD, foreground=TEXT, insertcolor=AKZENT, bordercolor=RAND, padding=5,
                 lightcolor=FELD, darkcolor=FELD)
    st.map('TEntry', bordercolor=[('focus', AKZENT)], lightcolor=[('focus', AKZENT)], darkcolor=[('focus', AKZENT)])
    st.configure('TSpinbox', fieldbackground=FELD, foreground=TEXT, insertcolor=AKZENT, bordercolor=RAND, padding=5,
                 arrowcolor=TEXT, background=FELD)
    st.map('TSpinbox', bordercolor=[('focus', AKZENT)])
    st.configure('TCombobox', fieldbackground=FELD, background=FELD, foreground=TEXT, arrowcolor=AKZENT, bordercolor=RAND,
                 padding=5, selectbackground=FELD, selectforeground=TEXT, lightcolor=FELD, darkcolor=FELD)
    st.map('TCombobox', fieldbackground=[('readonly', FELD)], foreground=[('readonly', TEXT)],
           bordercolor=[('focus', AKZENT)], background=[('active', '#313641')])
    st.configure('TCheckbutton', background=BG, foreground=TEXT)
    st.map('TCheckbutton', background=[('active', BG)], indicatorcolor=[('selected', AKZENT), ('!selected', FELD)],
           foreground=[('active', AKZENT)])
    st.configure('TSeparator', background=RAND)
    st.configure('TNotebook', background=BG, bordercolor=RAND, tabmargins=(0, 0, 0, 0), borderwidth=1)
    st.configure('TNotebook.Tab', background=FELD, foreground=MUTED, padding=(10, 7), bordercolor=RAND,
                 lightcolor=FELD, darkcolor=FELD, font=(SCHRIFT, 10))
    st.map('TNotebook.Tab', background=[('selected', AKZENT), ('active', '#313641')],
           foreground=[('selected', '#161616'), ('active', TEXT)], lightcolor=[('selected', AKZENT)],
           darkcolor=[('selected', AKZENT)], bordercolor=[('selected', AKZENT)])
    st.configure('Horizontal.TProgressbar', troughcolor=FELD, background=AKZENT, bordercolor=FELD,
                 lightcolor=AKZENT, darkcolor=AKZENT, thickness=10)
    st.configure('Vertical.TScrollbar', background='#3a3f4b', troughcolor=BG, bordercolor=BG, arrowcolor=MUTED,
                 lightcolor='#3a3f4b', darkcolor='#3a3f4b', gripcount=0)
    st.map('Vertical.TScrollbar', background=[('active', AKZENT)])


def zeit_text(t):
    return f'{int(t // 60)}:{t % 60:04.1f}'


def parse_zeit(s):
    """'34,5', '34.5' oder '0:34.5' in Sekunden."""
    s = s.strip().replace(',', '.')
    if not s:
        raise ValueError('leer')
    if ':' in s:
        m, r = s.split(':', 1)
        return int(m) * 60 + float(r)
    return float(s)


class WellenRegler(tk.Canvas):
    """Wellenform des Stücks mit zwei Griffen (von, bis) in Sekunden, dazu ein Abspielstrich."""
    RX = 14
    ACHSE = 22
    MIN_ABSTAND = 2.0
    SPITZE_AUS, KERN_AUS = (74, 80, 92), (123, 131, 146)
    SPITZE_IN, KERN_IN = (150, 86, 14), (243, 147, 38)

    def __init__(self, master, befehl=None, hoehe=150):
        super().__init__(master, height=hoehe, background=PANEL, highlightthickness=1,
                         highlightbackground=RAND, cursor='hand2')
        self.maximum = 0.0
        self.von, self.bis = 0.0, 0.0
        self.befehl = befehl
        self.griff = None
        self.wellen = None   # (max, min, rms, amp)
        self.bild = None
        self.kopf = None
        self.bind('<Configure>', lambda e: self.zeichnen())
        self.bind('<ButtonPress-1>', self.druck)
        self.bind('<B1-Motion>', self.zug)

    # ---- Daten
    def set_wellen(self, mx, mn, rms):
        amp = float(max(np_abs_max(mx), np_abs_max(mn), 1e-6))
        self.wellen = (mx, mn, rms, amp)
        self.zeichnen()

    def loesche_wellen(self):
        self.wellen = None
        self.zeichnen()

    def setze(self, maximum, von=None, bis=None):
        self.maximum = max(0.0, maximum)
        self.von = 0.0 if von is None else min(max(0.0, von), self.maximum)
        self.bis = self.maximum if bis is None else min(max(0.0, bis), self.maximum)
        if self.bis - self.von < min(self.MIN_ABSTAND, self.maximum):
            self.von, self.bis = 0.0, self.maximum
        self.zeichnen()
        self.melden()

    def setze_bereich(self, von, bis):
        """Von den Eingabefeldern: Werte begrenzen und übernehmen."""
        if self.maximum <= 0:
            return
        ab = min(self.MIN_ABSTAND, self.maximum / 2)
        von = min(max(0.0, von), self.maximum - ab)
        bis = min(max(bis, von + ab), self.maximum)
        self.von, self.bis = von, bis
        self.zeichnen()
        self.melden()

    def ganz(self):
        return self.maximum <= 0 or (self.von <= 0.05 and self.bis >= self.maximum - 0.05)

    def set_kopf(self, t):
        self.kopf = t
        self.delete('kopf')
        if t is not None and self.maximum > 0:
            x = self._x(t)
            self.create_line(x, 0, x, self._hw(), fill='#ffffff', width=2, tags='kopf')

    # ---- Geometrie
    def _breite(self):
        return max(120, self.winfo_width())

    def _hw(self):
        return max(40, self.winfo_height() - self.ACHSE)

    def _x(self, t):
        return self.RX + (self._breite() - 2 * self.RX) * (t / self.maximum if self.maximum else 0)

    def _t(self, x):
        return min(max(0.0, (x - self.RX) / (self._breite() - 2 * self.RX) * self.maximum), self.maximum)

    # ---- Zeichnen
    def _render(self, pw, hw):
        import numpy as np
        from PIL import Image, ImageTk
        mx, mn, rms, amp = self.wellen
        n = len(mx)
        starts = (np.arange(pw) * n // pw).astype(int)
        mxc = np.maximum.reduceat(mx, starts)
        mnc = np.minimum.reduceat(mn, starts)
        rmc = np.maximum.reduceat(rms, starts)
        rows = np.arange(hw)[:, None]
        mid = (hw - 1) / 2.0
        half = mid - 3
        top = (mid - mxc / amp * half)[None, :] - 0.5
        bot = (mid - mnc / amp * half)[None, :] + 0.5
        peak = (rows >= top) & (rows <= bot)
        kern = (rows >= (mid - rmc / amp * half)[None, :]) & (rows <= (mid + rmc / amp * half)[None, :])
        sel = np.zeros(pw, dtype=bool)
        if self.maximum > 0:
            a = int((self.von / self.maximum) * pw)
            b = int((self.bis / self.maximum) * pw)
            sel[a:b + 1] = True
        img = np.empty((hw, pw, 3), dtype=np.uint8)
        img[:] = (16, 18, 22)
        img[int(mid), :, :] = (42, 46, 55)
        s2 = sel[None, :]
        img[peak & ~s2] = self.SPITZE_AUS
        img[peak & s2] = self.SPITZE_IN
        img[kern & ~s2] = self.KERN_AUS
        img[kern & s2] = self.KERN_IN
        return ImageTk.PhotoImage(Image.fromarray(img))

    def zeichnen(self):
        self.delete('all')
        w, hw = self._breite(), self._hw()
        pw = w - 2 * self.RX
        if self.maximum <= 0:
            self.create_text(w / 2, hw / 2, text='Musik wählen, dann erscheint hier die Wellenform', fill=MUTED, font=(SCHRIFT, 10))
            return
        if self.wellen is None:
            self.create_text(w / 2, hw / 2, text='Wellenform wird berechnet …', fill=MUTED, font=(SCHRIFT, 10))
        else:
            self.bild = self._render(pw, hw)
            self.create_image(self.RX, 0, image=self.bild, anchor='nw')
        # Zeitachse
        pro_s = pw / self.maximum
        schritt = next((s for s in (1, 2, 5, 10, 15, 30, 60, 120, 300, 600) if s * pro_s >= 70), 600)
        t = 0.0
        while t <= self.maximum + 1e-6:
            x = self._x(t)
            self.create_line(x, hw, x, hw + 4, fill=MUTED)
            self.create_text(x, hw + 5, text=f'{int(t // 60)}:{int(t % 60):02d}', fill=MUTED, font=(SCHRIFT, 8), anchor='n')
            t += schritt
        # Griffe
        for t in (self.von, self.bis):
            x = self._x(t)
            self.create_line(x, 0, x, hw, fill='#ffd08a', width=2)
            self.create_rectangle(x - 5, 0, x + 5, 16, fill=AKZENT, outline=PANEL)
        if self.kopf is not None:
            self.set_kopf(self.kopf)

    def melden(self):
        if self.befehl:
            self.befehl()

    def druck(self, e):
        if self.maximum <= 0:
            return
        self.griff = 'von' if abs(e.x - self._x(self.von)) <= abs(e.x - self._x(self.bis)) else 'bis'
        self.zug(e)

    def zug(self, e):
        if self.maximum <= 0 or not self.griff:
            return
        t = self._t(e.x)
        ab = min(self.MIN_ABSTAND, self.maximum / 2)
        if self.griff == 'von':
            self.von = min(t, self.bis - ab)
        else:
            self.bis = max(t, self.von + ab)
        self.zeichnen()
        self.melden()


def np_abs_max(a):
    import numpy as np
    return float(np.max(np.abs(a))) if len(a) else 0.0


def sauberer_name(s):
    s = re.sub(r'[\\/:*?"<>|]', '_', s.strip())
    return s.strip('. ')


class App:
    def __init__(self, root):
        self.root = root
        root.title('ReelMaschine')
        root.geometry('1280x820')
        root.minsize(1100, 800)
        self.stile_laden()
        self.projekt = None
        self.bilder = []          # Dateinamen in der Reihenfolge des Reels
        self.texte = {}           # kleingeschriebener Dateiname -> Bildtext
        self.extra = {}           # unbekannte Zeilen aus reel.txt bleiben erhalten
        self.proc = None
        self.q = queue.Queue()
        self.letzte_datei = None
        self.thumb = None
        self.auswahl = None
        self.lade_text = False
        self.musik_geladen = None
        self.messung_vorgabe = None
        self.pcm = None
        self.spielt = False
        self._bauen()
        self.stil_liste()
        self.projekte_laden()
        self.root.after(150, self.poll)
        root.protocol('WM_DELETE_WINDOW', self.schliessen)

    # ------------------------------------------------------------ Aufbau
    def _bauen(self):
        r = self.root
        r.columnconfigure(0, weight=1)
        r.rowconfigure(1, weight=1)

        kopf = ttk.Frame(r, padding=(16, 14, 16, 10))
        kopf.grid(row=0, column=0, sticky='ew')
        tf = ttk.Frame(kopf)
        tf.pack(side='left', padx=(0, 26))
        ttk.Label(tf, text='Reel', style='TitelAkzent.TLabel').pack(side='left')
        ttk.Label(tf, text='Maschine', style='Titel.TLabel').pack(side='left')
        ttk.Label(kopf, text='Reel-Ordner').pack(side='left')
        self.cb_projekt = ttk.Combobox(kopf, state='readonly', width=30)
        self.cb_projekt.pack(side='left', padx=8)
        self.cb_projekt.bind('<<ComboboxSelected>>', lambda e: self.projekt_wechseln())
        ttk.Button(kopf, text='Neues Reel …', command=self.neues_reel).pack(side='left', padx=4)
        ttk.Button(kopf, text='Speichern', command=self.speichern).pack(side='left', padx=4)
        self.lbl_info = ttk.Label(kopf, text='', style='Info.TLabel')
        self.lbl_info.pack(side='right')

        mitte = ttk.Frame(r, padding=(10, 0))
        mitte.grid(row=1, column=0, sticky='nsew')
        mitte.columnconfigure(0, weight=5)
        mitte.columnconfigure(1, weight=6)
        mitte.rowconfigure(0, weight=1)

        # links: Bilder
        lk = ttk.LabelFrame(mitte, text=' Bilder und Reihenfolge ', padding=12)
        lk.grid(row=0, column=0, sticky='nsew', padx=(0, 6))
        lk.columnconfigure(0, weight=1)
        lk.rowconfigure(1, weight=1)
        tb = ttk.Frame(lk)
        tb.grid(row=0, column=0, columnspan=2, sticky='ew', pady=(0, 6))
        ttk.Button(tb, text='Bilder hinzufügen …', command=self.bilder_hinzu).pack(side='left')
        ttk.Button(tb, text='Ordner hinzufügen …', command=self.ordner_hinzu).pack(side='left', padx=4)
        ttk.Button(tb, text='Nach Namen sortieren', command=self.sortieren).pack(side='left')
        self.lb = tk.Listbox(lk, exportselection=False, activestyle='none', font=(SCHRIFT, 10), background=FELD,
                             foreground=TEXT, selectbackground=AKZENT, selectforeground='#111111', borderwidth=0,
                             highlightthickness=1, highlightbackground=RAND, highlightcolor=AKZENT)
        self.lb.grid(row=1, column=0, sticky='nsew')
        sb = ttk.Scrollbar(lk, command=self.lb.yview)
        sb.grid(row=1, column=1, sticky='ns')
        self.lb.configure(yscrollcommand=sb.set)
        self.lb.bind('<<ListboxSelect>>', lambda e: self.bild_gewaehlt())
        ak = ttk.Frame(lk)
        ak.grid(row=2, column=0, columnspan=2, sticky='ew', pady=6)
        ttk.Button(ak, text='▲ nach oben', command=lambda: self.verschiebe(-1)).pack(side='left')
        ttk.Button(ak, text='▼ nach unten', command=lambda: self.verschiebe(1)).pack(side='left', padx=4)
        ttk.Button(ak, text='Aus dem Reel nehmen', command=self.entfernen).pack(side='left')
        vor = ttk.Frame(lk)
        vor.grid(row=3, column=0, columnspan=2, sticky='ew')
        vor.columnconfigure(1, weight=1)
        self.lbl_thumb = ttk.Label(vor, text='(kein Bild gewählt)', anchor='center', width=26)
        self.lbl_thumb.grid(row=0, column=0, rowspan=3, padx=(0, 10))
        ttk.Label(vor, text='Bildtext (kleine Einblendung, leer = keiner):').grid(row=0, column=1, sticky='w')
        self.var_bildtext = tk.StringVar()
        self.var_bildtext.trace_add('write', lambda *a: self.bildtext_geaendert())
        self.en_bildtext = ttk.Entry(vor, textvariable=self.var_bildtext)
        self.en_bildtext.grid(row=1, column=1, sticky='ew')
        ttk.Label(vor, text='Braucht etwa 1,5 s Bildzeit.', style='Nebentext.TLabel').grid(row=2, column=1, sticky='nw')

        # rechts: Einstellungen in Reitern (damit nichts abgeschnitten wird)
        rt0 = ttk.LabelFrame(mitte, text=' Einstellungen ', padding=8)
        rt0.grid(row=0, column=1, sticky='nsew', padx=(6, 0))
        rt0.columnconfigure(0, weight=1)
        rt0.rowconfigure(0, weight=1)
        nb = ttk.Notebook(rt0)
        nb.grid(row=0, column=0, sticky='nsew')
        self.nb = nb

        def reiter(titel):
            f = ttk.Frame(nb, padding=(14, 12))
            f.columnconfigure(1, weight=1)
            nb.add(f, text=f'  {titel}  ')
            return f

        # --- Reiter 1: Stil und Effekte (oben Stil wählen, unten sehen und ändern, was enthalten ist)
        rt = reiter('Stil & Effekte')
        self.var_ue = {k: tk.BooleanVar() for k, n in UEBERGANG_NAMEN}
        self.var_be = {k: tk.BooleanVar() for k, n in BEWEGUNG_NAMEN}
        self.var_ef = {k: tk.BooleanVar() for k, n in EFFEKT_NAMEN}
        ttk.Label(rt, text='Stil').grid(row=0, column=0, sticky='w', pady=3)
        self.cb_stil = ttk.Combobox(rt, state='readonly')
        self.cb_stil.grid(row=0, column=1, columnspan=2, sticky='ew')
        self.cb_stil.bind('<<ComboboxSelected>>', lambda e: self.stil_gewaehlt())
        self.lbl_stil = ttk.Label(rt, text='', wraplength=620, foreground=MUTED, justify='left')
        self.lbl_stil.grid(row=1, column=0, columnspan=3, sticky='w', pady=(0, 6))
        fr = ttk.Frame(rt)
        fr.grid(row=2, column=0, columnspan=3, sticky='ew', pady=(0, 8))
        ttk.Label(fr, text='Pumpen im Takt').pack(side='left')
        self.cb_puls = ttk.Combobox(fr, state='readonly', values=[a for a, b in PULSE], width=12)
        self.cb_puls.pack(side='left', padx=(6, 18))
        self.cb_puls.bind('<<ComboboxSelected>>', lambda e: self.stil_info())
        ttk.Button(fr, text='Als eigenen Stil speichern …', style='Akzent.TButton', command=self.stil_speichern).pack(side='left')
        ttk.Button(fr, text='Zurück auf Vorgabe', command=self.effekte_zuruecksetzen).pack(side='left', padx=6)
        self.btn_stil_weg = ttk.Button(fr, text='Eigenen Stil löschen', command=self.stil_loeschen)
        self.btn_stil_weg.pack(side='left')
        for sp, (titel, vs, namen) in enumerate([('Übergänge', self.var_ue, UEBERGANG_NAMEN),
                                                 ('Kamerafahrten', self.var_be, BEWEGUNG_NAMEN),
                                                 ('Bildeffekte', self.var_ef, EFFEKT_NAMEN)]):
            rt.columnconfigure(sp, weight=1, uniform='eff')
            gf = ttk.LabelFrame(rt, text=f' {titel} ', padding=(10, 4))
            gf.grid(row=3, column=sp, sticky='nsew', padx=(0 if sp == 0 else 6, 0))
            for k, n in namen:
                ttk.Checkbutton(gf, text=n, variable=vs[k]).pack(anchor='w', pady=0)
        self.lbl_basis = ttk.Label(rt, text='', style='Nebentext.TLabel', wraplength=620, justify='left')
        self.lbl_basis.grid(row=4, column=0, columnspan=3, sticky='w', pady=(6, 0))

        # --- Reiter 2: Musik (Wellenform, Abschnitt, Abspielen, Zuschneiden)
        rt = reiter('Musik')
        z = 0
        ttk.Label(rt, text='Musik').grid(row=z, column=0, sticky='w', pady=3)
        self.cb_musik = ttk.Combobox(rt, state='readonly')
        self.cb_musik.grid(row=z, column=1, sticky='ew')
        self.cb_musik.bind('<<ComboboxSelected>>', lambda e: self.musik_info())
        ttk.Button(rt, text='Andere Datei …', command=self.musik_datei).grid(row=z, column=2, padx=(6, 0))
        z += 1
        self.lbl_musik = ttk.Label(rt, text='', wraplength=560, foreground=WARN, justify='left')
        self.lbl_musik.grid(row=z, column=0, columnspan=3, sticky='w', pady=(0, 6))
        z += 1
        self.regler = WellenRegler(rt, befehl=self.messung_info, hoehe=120)
        self.regler.grid(row=z, column=0, columnspan=3, sticky='nsew')
        rt.rowconfigure(z, weight=1)   # Wellenform nimmt überschüssige Höhe
        z += 1
        fr = ttk.Frame(rt)
        fr.grid(row=z, column=0, columnspan=3, sticky='ew', pady=(8, 0))
        ttk.Label(fr, text='Von').pack(side='left')
        self.var_von = tk.StringVar()
        self.var_bis = tk.StringVar()
        en1 = ttk.Entry(fr, textvariable=self.var_von, width=8)
        en1.pack(side='left', padx=(6, 12))
        ttk.Label(fr, text='Bis').pack(side='left')
        en2 = ttk.Entry(fr, textvariable=self.var_bis, width=8)
        en2.pack(side='left', padx=(6, 12))
        for en in (en1, en2):
            en.bind('<Return>', lambda e: self.felder_uebernehmen())
            en.bind('<FocusOut>', lambda e: self.felder_uebernehmen())
        self.lbl_laenge = ttk.Label(fr, text='', style='Info.TLabel')
        self.lbl_laenge.pack(side='left')
        ttk.Button(fr, text='Ganzes Stück', command=lambda: self.regler.setze(self.regler.maximum)).pack(side='right')
        z += 1
        fr = ttk.Frame(rt)
        fr.grid(row=z, column=0, columnspan=3, sticky='ew', pady=(8, 0))
        self.btn_hoeren = ttk.Button(fr, text='▶ Abschnitt anhören', command=self.abschnitt_abspielen)
        self.btn_hoeren.pack(side='left')
        ttk.Button(fr, text='■ Stopp', command=self.stoppen).pack(side='left', padx=6)
        ttk.Button(fr, text='Länge kopieren', command=self.laenge_kopieren).pack(side='left', padx=(18, 6))
        ttk.Button(fr, text='Als Reel-Länge übernehmen', command=self.laenge_uebernehmen).pack(side='left')
        z += 1
        ttk.Separator(rt).grid(row=z, column=0, columnspan=3, sticky='ew', pady=10)
        z += 1
        fr = ttk.Frame(rt)
        fr.grid(row=z, column=0, columnspan=3, sticky='ew')
        ttk.Label(fr, text='Einblenden').pack(side='left')
        self.var_ein = tk.StringVar(value='1')
        ttk.Entry(fr, textvariable=self.var_ein, width=5).pack(side='left', padx=(6, 2))
        ttk.Label(fr, text='s').pack(side='left', padx=(0, 14))
        ttk.Label(fr, text='Ausblenden').pack(side='left')
        self.var_aus = tk.StringVar(value='2')
        ttk.Entry(fr, textvariable=self.var_aus, width=5).pack(side='left', padx=(6, 2))
        ttk.Label(fr, text='s').pack(side='left', padx=(0, 16))
        ttk.Button(fr, text='Abschnitt zuschneiden und speichern', style='Akzent.TButton', command=self.zuschneiden).pack(side='left')
        z += 1
        ttk.Separator(rt).grid(row=z, column=0, columnspan=3, sticky='ew', pady=8)
        z += 1
        fr = ttk.Frame(rt)
        fr.grid(row=z, column=0, columnspan=3, sticky='ew')
        ttk.Label(fr, text='Takt der Schnitte').pack(side='left')
        self.cb_takt = ttk.Combobox(fr, state='readonly', values=[a for a, b in TAKTE], width=34)
        self.cb_takt.pack(side='left', padx=(6, 14))
        self.cb_takt.bind('<<ComboboxSelected>>', lambda e: self.takt_info())
        ttk.Label(fr, text='Tempo').pack(side='left')
        self.var_bpm = tk.StringVar()
        ttk.Entry(fr, textvariable=self.var_bpm, width=7).pack(side='left', padx=(6, 14))
        ttk.Label(fr, text='Erster Schlag (s)').pack(side='left')
        self.var_taktstart = tk.StringVar()
        self.en_taktstart = ttk.Entry(fr, textvariable=self.var_taktstart, width=7)
        self.en_taktstart.pack(side='left', padx=(6, 0))
        z += 1
        fr = ttk.Frame(rt)
        fr.grid(row=z, column=0, columnspan=3, sticky='ew', pady=(8, 0))
        self.btn_tempo = ttk.Button(fr, text='Tempo vorab erkennen', style='Akzent.TButton', command=self.tempo_erkennen)
        self.btn_tempo.pack(side='left')
        ttk.Button(fr, text='½', width=3, command=lambda: self.tempo_faktor(0.5)).pack(side='left', padx=(10, 2))
        ttk.Button(fr, text='×2', width=3, command=lambda: self.tempo_faktor(2)).pack(side='left', padx=2)
        self.lbl_bpm = ttk.Label(fr, text='', style='Nebentext.TLabel')
        self.lbl_bpm.pack(side='left', padx=12)
        z += 1
        # Eine gemeinsame Meldezeile für Anhören, Zuschneiden, Länge und Tempo-Erkennung
        self.lbl_aktion = ttk.Label(rt, text='', style='Nebentext.TLabel', wraplength=600, justify='left')
        self.lbl_aktion.grid(row=z, column=0, columnspan=3, sticky='w', pady=(6, 0))
        self.lbl_tempo = self.lbl_aktion
        self.lbl_messung = ttk.Label(rt)   # wird nicht angezeigt, nur von messung_info beschrieben

        # --- Reiter: Audio-Effekte (eingebaute FFmpeg-Filter)
        rt = reiter('Audio')
        self.var_au = {k: tk.BooleanVar() for k, n in AUDIO_NAMEN}
        ttk.Label(rt, text='Die Effekte liegen beim Bauen auf der ganzen Musik. Beim Zuschneiden im Reiter „Musik“ werden sie fest in die neue Datei '
                           'eingerechnet und danach wieder ausgeschaltet.', style='Nebentext.TLabel', wraplength=620, justify='left'
                  ).grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 8))
        gf = ttk.LabelFrame(rt, text=' Effekte ', padding=(10, 6))
        gf.grid(row=1, column=0, columnspan=2, sticky='ew')
        for i, (k, n) in enumerate(AUDIO_NAMEN):
            ttk.Checkbutton(gf, text=n, variable=self.var_au[k]).grid(row=i % 6, column=i // 6, sticky='w', padx=(0, 24), pady=1)
        fr = ttk.Frame(rt)
        fr.grid(row=2, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        ttk.Button(fr, text='▶ Abschnitt mit Effekten anhören', style='Akzent.TButton', command=self.abschnitt_abspielen).pack(side='left')
        ttk.Button(fr, text='■ Stopp', command=self.stoppen).pack(side='left', padx=6)
        ttk.Button(fr, text='Alle Effekte aus', command=self.audio_aus).pack(side='left', padx=12)
        ttk.Label(rt, text='Den Abschnitt legst du im Reiter „Musik“ fest.', style='Nebentext.TLabel').grid(row=3, column=0, columnspan=2, sticky='w', pady=(8, 0))
        self.lbl_audio = ttk.Label(rt, text='', style='Nebentext.TLabel', wraplength=620, justify='left')
        self.lbl_audio.grid(row=4, column=0, columnspan=2, sticky='w', pady=(4, 0))

        # --- Reiter 3: Texte und Logo
        rt = reiter('Texte & Logo')
        z = 0
        ttk.Label(rt, text='Titel im Intro').grid(row=z, column=0, sticky='w', pady=3)
        self.var_titel = tk.StringVar()
        ttk.Entry(rt, textvariable=self.var_titel).grid(row=z, column=1, columnspan=2, sticky='ew')
        z += 1
        ttk.Label(rt, text='Untertitel (orange)').grid(row=z, column=0, sticky='w', pady=3)
        self.var_untertitel = tk.StringVar()
        ttk.Entry(rt, textvariable=self.var_untertitel).grid(row=z, column=1, columnspan=2, sticky='ew')
        z += 1
        ttk.Label(rt, text='Abspann-Zeilen').grid(row=z, column=0, sticky='nw', pady=3)
        self.tx_abspann = tk.Text(rt, height=5, wrap='word', font=(SCHRIFT, 10), background=FELD, foreground=TEXT,
                                  insertbackground=AKZENT, borderwidth=0, highlightthickness=1, highlightbackground=RAND,
                                  highlightcolor=AKZENT, padx=6, pady=5, selectbackground=AKZENT, selectforeground='#111111')
        self.tx_abspann.grid(row=z, column=1, columnspan=2, sticky='ew')
        z += 1
        ttk.Label(rt, text='Eine Zeile je Textzeile. Die erste ist groß, die weiteren orange.', style='Nebentext.TLabel').grid(row=z, column=1, columnspan=2, sticky='w')
        z += 1
        ttk.Label(rt, text='Logo').grid(row=z, column=0, sticky='w', pady=(12, 3))
        self.cb_logo = ttk.Combobox(rt, state='readonly', values=[a for a, b in LOGOS], width=18)
        self.cb_logo.grid(row=z, column=1, sticky='w', pady=(12, 3))
        z += 1
        self.var_intro = tk.BooleanVar(value=True)
        self.var_abspann = tk.BooleanVar(value=True)
        ck = ttk.Frame(rt)
        ck.grid(row=z, column=0, columnspan=3, sticky='w', pady=3)
        ttk.Checkbutton(ck, text='Intro mit Logo', variable=self.var_intro).pack(side='left')
        ttk.Checkbutton(ck, text='Abspann mit Logo', variable=self.var_abspann).pack(side='left', padx=14)

        # --- Reiter 4: Format und Länge
        rt = reiter('Format & Länge')
        z = 0
        ttk.Label(rt, text='Bildformat').grid(row=z, column=0, sticky='w', pady=3)
        self.cb_format = ttk.Combobox(rt, state='readonly', values=[a for a, b in FORMATE])
        self.cb_format.grid(row=z, column=1, columnspan=2, sticky='ew')
        z += 1
        ttk.Label(rt, text='Länge (Sekunden)').grid(row=z, column=0, sticky='w', pady=3)
        fr = ttk.Frame(rt)
        fr.grid(row=z, column=1, columnspan=2, sticky='w')
        self.var_dauer = tk.StringVar()
        ttk.Entry(fr, textvariable=self.var_dauer, width=8).pack(side='left')
        ttk.Label(fr, text='leer = ergibt sich aus Bilderzahl', style='Nebentext.TLabel').pack(side='left', padx=8)
        z += 1
        ttk.Label(rt, text='Variante').grid(row=z, column=0, sticky='w', pady=3)
        fr = ttk.Frame(rt)
        fr.grid(row=z, column=1, columnspan=2, sticky='w')
        self.var_zufall = tk.IntVar(value=1)
        ttk.Spinbox(fr, from_=1, to=99, textvariable=self.var_zufall, width=6).pack(side='left')
        ttk.Label(fr, text='andere Zahl = andere Abfolge', style='Nebentext.TLabel').pack(side='left', padx=8)

        # unten: Bauen
        un = ttk.Frame(r, padding=(10, 8))
        un.grid(row=2, column=0, sticky='ew')
        un.columnconfigure(5, weight=1)
        self.btn_vor = ttk.Button(un, text='Vorschau bauen (klein, schnell)', command=lambda: self.bauen(True))
        self.btn_vor.configure(style='Akzent.TButton')
        self.btn_vor.grid(row=0, column=0, padx=(0, 6))
        self.btn_fertig = ttk.Button(un, text='Fertiges Reel bauen (1080 x 1920)', command=lambda: self.bauen(False))
        self.btn_fertig.grid(row=0, column=1, padx=(0, 6))
        self.btn_stop = ttk.Button(un, text='Abbrechen', command=self.abbrechen, state='disabled')
        self.btn_stop.grid(row=0, column=2, padx=(0, 6))
        self.btn_play = ttk.Button(un, text='Video abspielen', command=self.abspielen, state='disabled')
        self.btn_play.grid(row=0, column=3, padx=(12, 6))
        ttk.Button(un, text='Ordner „ausgabe“ öffnen', command=self.ausgabe_oeffnen).grid(row=0, column=4)
        self.pb = ttk.Progressbar(un, mode='determinate', maximum=100)
        self.pb.grid(row=1, column=0, columnspan=6, sticky='ew', pady=(8, 2))
        self.lbl_status = ttk.Label(un, text='Bereit.')
        self.lbl_status.grid(row=2, column=0, columnspan=6, sticky='w')
        lf = ttk.Frame(r, padding=(10, 0, 10, 10))
        lf.grid(row=3, column=0, sticky='ew')
        lf.columnconfigure(0, weight=1)
        self.log = tk.Text(lf, height=4, state='disabled', font=('Consolas', 9), background='#101216', foreground='#b7bcc6',
                        borderwidth=0, highlightthickness=1, highlightbackground=RAND, padx=8, pady=6)
        self.log.grid(row=0, column=0, sticky='ew')
        s2 = ttk.Scrollbar(lf, command=self.log.yview)
        s2.grid(row=0, column=1, sticky='ns')
        self.log.configure(yscrollcommand=s2.set)

    # ------------------------------------------------------------ Projekte
    def projekte_laden(self, auswahl=None):
        os.makedirs(EINGANG, exist_ok=True)
        namen = sorted(d for d in os.listdir(EINGANG) if os.path.isdir(os.path.join(EINGANG, d)))
        self.cb_projekt['values'] = namen
        self.musik_liste()
        if auswahl and auswahl in namen:
            self.cb_projekt.set(auswahl)
        elif namen and not self.cb_projekt.get():
            self.cb_projekt.set(namen[0])
        if self.cb_projekt.get():
            self.projekt_wechseln(speichern=False)
        else:
            self.lbl_info.config(text='Lege mit „Neues Reel …“ ein erstes Reel an.')

    def pfad(self):
        return os.path.join(EINGANG, self.projekt) if self.projekt else None

    def neues_reel(self):
        n = simpledialog.askstring('Neues Reel', 'Name des Reels (zum Beispiel Messe_Essen):', parent=self.root)
        if not n:
            return
        n = sauberer_name(n)
        if not n:
            return
        p = os.path.join(EINGANG, n)
        if os.path.exists(p):
            messagebox.showinfo('Gibt es schon', 'Ein Reel mit diesem Namen gibt es schon. Es wird geöffnet.', parent=self.root)
        else:
            os.makedirs(p)
        if self.projekt:
            self.speichern(still=True)
        self.projekt = None
        self.projekte_laden(auswahl=n)

    def projekt_wechseln(self, speichern=True):
        neu = self.cb_projekt.get()
        if speichern and self.projekt and neu != self.projekt:
            self.speichern(still=True)
        self.projekt = neu
        self.lade_projekt()

    def lade_projekt(self):
        p = self.pfad()
        cfg = reel.lese_reel_txt(p)
        self.texte = dict(cfg.get('bildtexte', {}))
        self.extra = {k: v for k, v in cfg.items() if k not in BEKANNT}
        self.bilder = [os.path.basename(f) for f in reel.sammle_fotos(p)]
        stil = reel.finde_stil(cfg.get('stil', ''), self.stile) if cfg.get('stil') else None
        self.cb_stil.set(self.stil_anzeige[stil or self.stil_keys[0]])
        self.effekte_zuruecksetzen()
        if cfg.get('uebergaenge'):
            l = reel._liste(cfg['uebergaenge'])
            for k, v in self.var_ue.items():
                v.set(k in l)
        if cfg.get('bewegungen'):
            l = reel._liste(cfg['bewegungen'])
            for k, v in self.var_be.items():
                v.set(k in l)
        if 'effekte' in cfg:
            l = reel._liste(cfg['effekte'])
            for k, v in self.var_ef.items():
                v.set(k in l)
        la = reel._liste(cfg.get('audio', ''))
        for k, v in self.var_au.items():
            v.set(k in la)
        self.musik_liste()
        m = cfg.get('musik')
        self.musik_geladen = None   # Regler neu auf das Stück einstellen
        self.messung_vorgabe = reel.lese_abschnitt(cfg.get('messung', ''))
        if m:
            vollpfad = m if os.path.isabs(m) else os.path.join(BASE, m)
            self.musik_setzen(vollpfad)
        else:
            self.cb_musik.set(KEINE_MUSIK)
        self.musik_info()
        pz = cfg.get('puls', '').lower()
        self.cb_puls.set(next((a for a, b in PULSE if b == pz), PULSE[0][0]))
        self.stil_info()
        self.var_titel.set(cfg.get('titel', ''))
        self.var_untertitel.set(cfg.get('untertitel', ''))
        self.tx_abspann.delete('1.0', 'end')
        self.tx_abspann.insert('1.0', '\n'.join(cfg.get('abspann', [])))
        logo = cfg.get('logo', 'standard').lower()
        self.cb_logo.set(next((a for a, b in LOGOS if b == logo), LOGOS[0][0]))
        self.var_intro.set(cfg.get('intro', 'an').lower() != 'aus')
        self.var_abspann.set(cfg.get('abspann_an', 'an').lower() != 'aus')
        fm = cfg.get('bildformat', '').lower()
        self.cb_format.set(next((a for a, b in FORMATE if b == fm), FORMATE[0][0]))
        self.var_dauer.set(cfg.get('dauer', ''))
        self.var_bpm.set(cfg.get('bpm', ''))
        self.var_taktstart.set(cfg.get('taktstart', ''))
        tk_ = cfg.get('takt', '').lower()
        self.cb_takt.set(next((a for a, b in TAKTE if b == ('fest' if tk_ in ('fest', 'aus', 'nein') else '')), TAKTE[0][0]))
        self.takt_info()
        self.listbox_fuellen()
        self.auswahl = None
        self.lbl_thumb.config(image='', text='(kein Bild gewählt)')
        self.thumb = None
        self.var_bildtext.set('')
        self.info_update()

    # ------------------------------------------------------------ Bilderliste
    def listbox_fuellen(self, wahl=None):
        self.lb.delete(0, 'end')
        for i, n in enumerate(self.bilder, 1):
            mark = '  ✎' if self.texte.get(n.lower()) else ''
            self.lb.insert('end', f'{i:2d}   {n}{mark}')
        if wahl is not None and 0 <= wahl < len(self.bilder):
            self.lb.selection_set(wahl)
            self.lb.see(wahl)
        self.info_update()

    def info_update(self):
        n = len(self.bilder)
        if not self.projekt:
            return
        grob = n * 2.2 + 7
        self.lbl_info.config(text=f'{n} Bilder, Länge ungefähr {grob:.0f} s (ohne Vorgabe)')

    def bild_gewaehlt(self):
        s = self.lb.curselection()
        if not s:
            return
        i = s[0]
        self.auswahl = i
        n = self.bilder[i]
        self.lade_text = True
        self.var_bildtext.set(self.texte.get(n.lower(), ''))
        self.lade_text = False
        try:
            from PIL import Image, ImageOps, ImageTk
            im = Image.open(os.path.join(self.pfad(), n))
            im.draft('RGB', (600, 800))
            im = ImageOps.exif_transpose(im).convert('RGB')
            im.thumbnail((190, 250))
            self.thumb = ImageTk.PhotoImage(im)
            self.lbl_thumb.config(image=self.thumb, text='')
        except Exception as e:
            self.thumb = None
            self.lbl_thumb.config(image='', text='(Vorschau nicht möglich)')

    def bildtext_geaendert(self):
        if self.lade_text or self.auswahl is None or self.auswahl >= len(self.bilder):
            return
        n = self.bilder[self.auswahl].lower()
        t = self.var_bildtext.get().strip()
        if t:
            self.texte[n] = t
        else:
            self.texte.pop(n, None)
        mark = '  ✎' if t else ''
        self.lb.delete(self.auswahl)
        self.lb.insert(self.auswahl, f'{self.auswahl + 1:2d}   {self.bilder[self.auswahl]}{mark}')
        self.lb.selection_set(self.auswahl)

    def datei_ins_projekt(self, quelle):
        """Kopie in den Reel-Ordner (Originale bleiben unberührt). Gibt den Dateinamen im Ordner zurück."""
        ziel_ordner = self.pfad()
        name = os.path.basename(quelle)
        ziel = os.path.join(ziel_ordner, name)
        if os.path.abspath(quelle) == os.path.abspath(ziel):
            return name
        if os.path.exists(ziel):
            if os.path.getsize(ziel) == os.path.getsize(quelle):
                return name
            stamm, ext = os.path.splitext(name)
            k = 2
            while os.path.exists(os.path.join(ziel_ordner, f'{stamm}_{k}{ext}')):
                k += 1
            name = f'{stamm}_{k}{ext}'
            ziel = os.path.join(ziel_ordner, name)
        shutil.copy2(quelle, ziel)
        return name

    def bilder_hinzu(self):
        if not self.projekt:
            messagebox.showinfo('Erst ein Reel', 'Bitte zuerst „Neues Reel …“ wählen.', parent=self.root)
            return
        fs = filedialog.askopenfilenames(parent=self.root, title='Bilder wählen',
                                         filetypes=[('Bilder', ' '.join('*' + e for e in BILDER)), ('Alle Dateien', '*.*')])
        self.dateien_aufnehmen(fs)

    def ordner_hinzu(self):
        if not self.projekt:
            messagebox.showinfo('Erst ein Reel', 'Bitte zuerst „Neues Reel …“ wählen.', parent=self.root)
            return
        d = filedialog.askdirectory(parent=self.root, title='Ordner mit Bildern wählen')
        if d:
            fs = [os.path.join(d, f) for f in sorted(os.listdir(d), key=str.lower) if f.lower().endswith(BILDER)]
            self.dateien_aufnehmen(fs)

    def dateien_aufnehmen(self, fs):
        neu = 0
        for f in fs:
            if not f.lower().endswith(BILDER):
                continue
            try:
                n = self.datei_ins_projekt(f)
            except Exception as e:
                self.logzeile(f'Konnte {os.path.basename(f)} nicht kopieren: {e}')
                continue
            if n not in self.bilder:
                self.bilder.append(n)
                neu += 1
        self.listbox_fuellen(len(self.bilder) - 1 if neu else None)
        if neu:
            self.speichern(still=True)
        self.lbl_status.config(text=f'{neu} Bilder hinzugefügt (als Kopie im Reel-Ordner, Originale unberührt).')

    def verschiebe(self, d):
        s = self.lb.curselection()
        if not s:
            return
        i = s[0]
        j = i + d
        if not 0 <= j < len(self.bilder):
            return
        self.bilder[i], self.bilder[j] = self.bilder[j], self.bilder[i]
        self.auswahl = j
        self.listbox_fuellen(j)

    def entfernen(self):
        s = self.lb.curselection()
        if not s:
            return
        i = s[0]
        n = self.bilder.pop(i)
        self.auswahl = None
        self.lbl_thumb.config(image='', text='(kein Bild gewählt)')
        self.thumb = None
        self.lade_text = True
        self.var_bildtext.set('')
        self.lade_text = False
        self.listbox_fuellen(min(i, len(self.bilder) - 1) if self.bilder else None)
        self.lbl_status.config(text=f'{n} ist nicht mehr im Reel. Die Datei bleibt im Ordner liegen.')

    def sortieren(self):
        self.bilder.sort(key=str.lower)
        self.listbox_fuellen()

    # ------------------------------------------------------------ Stil, Musik
    def stile_laden(self):
        self.stile = reel.lade_stile()
        self.stil_keys = [k for k in self.stile if not k.startswith('_')]
        self.stil_anzeige = {k: (self.stile[k]['name'] + ' (eigen)' if self.stile[k].get('eigen') else self.stile[k]['name'])
                             for k in self.stil_keys}

    def stil_liste(self):
        self.cb_stil['values'] = [self.stil_anzeige[k] for k in self.stil_keys]

    def stil_key(self):
        n = self.cb_stil.get()
        for k, d in self.stil_anzeige.items():
            if d == n:
                return k
        return self.stil_keys[0]

    def stil_gewaehlt(self):
        self.stil_info()
        self.effekte_zuruecksetzen()

    def stil_info(self):
        s = self.stile[self.stil_key()]
        pz = next((b for a, b in PULSE if a == self.cb_puls.get()), '')
        if pz:
            stufe = {'aus': 'kein Pumpen', 'schwach': 'schwaches Pumpen', 'mittel': 'mittleres Pumpen', 'stark': 'starkes Pumpen'}[pz] + ' (hier gewählt)'
        else:
            p = s.get('puls', 0)
            stufe = 'kein Pumpen' if not p else ('schwaches Pumpen' if p < 0.02 else ('mittleres Pumpen' if p < 0.035 else 'starkes Pumpen'))
        self.lbl_stil.config(text=s.get('beschreibung', '') + f'  Pumpen im Takt: {stufe}.')
        self.btn_stil_weg.state(['!disabled'] if s.get('eigen') else ['disabled'])

    def eigene_stile_lesen(self):
        p = os.path.join(BASE, 'eigene_stile.json')
        if os.path.exists(p):
            try:
                return reel.read_json(p)
            except (ValueError, OSError):
                return {}
        return {}

    def eigene_stile_schreiben(self, d):
        with open(os.path.join(BASE, 'eigene_stile.json'), 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)

    def stil_speichern(self):
        import copy
        sue = [k for k, n in UEBERGANG_NAMEN if self.var_ue[k].get()]
        sbe = [k for k, n in BEWEGUNG_NAMEN if self.var_be[k].get()]
        sef = [k for k, n in EFFEKT_NAMEN if self.var_ef[k].get()]
        if not sue or not sbe:
            messagebox.showwarning('Eingabe prüfen', 'Es muss mindestens ein Übergang und eine Kamerafahrt angehakt sein.', parent=self.root)
            return
        basis = self.stil_key()
        vorschlag = self.stile[basis]['name'] if self.stile[basis].get('eigen') else self.stile[basis]['name'] + ' angepasst'
        name = simpledialog.askstring('Eigenen Stil speichern', 'Name des neuen Stils:', initialvalue=vorschlag, parent=self.root)
        if not name or not name.strip():
            return
        name = name.strip()
        norm = reel.norm_name(name)
        if not norm:
            messagebox.showwarning('Name', 'Der Name braucht mindestens einen Buchstaben oder eine Ziffer.', parent=self.root)
            return
        for k, v in self.stile.items():
            if not k.startswith('_') and not v.get('eigen') and reel.norm_name(v['name']) == norm:
                messagebox.showinfo('Name vergeben', 'So heißt schon ein mitgelieferter Stil. Bitte einen anderen Namen wählen.', parent=self.root)
                return
        key = 'eigen_' + norm
        eigene = self.eigene_stile_lesen()
        if key in eigene and not messagebox.askyesno('Stil ersetzen', f'Es gibt schon einen eigenen Stil „{eigene[key].get("name", name)}“. Ersetzen?', parent=self.root):
            return
        s = copy.deepcopy(self.stile[basis])
        s.pop('eigen', None)
        s, _ = reel.passe_stil_an(s, {'uebergaenge': ', '.join(sue), 'bewegungen': ', '.join(sbe), 'effekte': ', '.join(sef)})
        pz = next((b for a, b in PULSE if a == self.cb_puls.get()), '')
        if pz:
            s['puls'] = {'aus': 0.0, 'schwach': 0.012, 'mittel': 0.025, 'stark': 0.045}[pz]
        s['name'] = name
        s['beschreibung'] = f'Eigener Stil, ausgehend von „{self.stile[basis]["name"]}“.'
        eigene[key] = s
        self.eigene_stile_schreiben(eigene)
        self.stile_laden()
        self.stil_liste()
        self.cb_stil.set(self.stil_anzeige[key])
        self.cb_puls.set(PULSE[0][0])
        self.stil_gewaehlt()
        self.lbl_status.config(text=f'Eigener Stil „{name}“ gespeichert. Du findest ihn im Stil-Menü.')

    def stil_loeschen(self):
        key = self.stil_key()
        if not self.stile[key].get('eigen'):
            return
        name = self.stile[key]['name']
        if not messagebox.askyesno('Eigenen Stil löschen', f'Den eigenen Stil „{name}“ wirklich löschen?\nReels, die ihn benutzen, fallen dann auf den ersten Stil zurück.', parent=self.root):
            return
        eigene = self.eigene_stile_lesen()
        eigene.pop(key, None)
        self.eigene_stile_schreiben(eigene)
        self.stile_laden()
        self.stil_liste()
        self.cb_stil.set(self.stil_anzeige[self.stil_keys[0]])
        self.stil_gewaehlt()
        self.lbl_status.config(text=f'Eigener Stil „{name}“ gelöscht.')

    def musik_liste(self):
        os.makedirs(MUSIKORDNER, exist_ok=True)
        self.musik_dateien = {}
        for f in sorted(os.listdir(MUSIKORDNER), key=str.lower):
            if f.lower().endswith(MUSIK_ENDUNGEN):
                self.musik_dateien[f] = os.path.join(MUSIKORDNER, f)
        akt = self.cb_musik.get()
        self.cb_musik['values'] = list(self.musik_dateien) + [KEINE_MUSIK]
        if akt and akt in self.cb_musik['values']:
            self.cb_musik.set(akt)

    def musik_setzen(self, vollpfad):
        if not os.path.exists(vollpfad):
            self.cb_musik.set(KEINE_MUSIK)
            self.lbl_musik.config(text='Die gespeicherte Musikdatei gibt es nicht mehr: ' + vollpfad)
            return
        n = os.path.basename(vollpfad)
        if n not in self.musik_dateien or os.path.abspath(self.musik_dateien[n]) != os.path.abspath(vollpfad):
            n = vollpfad
            self.musik_dateien[n] = vollpfad
            self.cb_musik['values'] = list(self.musik_dateien) + [KEINE_MUSIK]
        self.cb_musik.set(n)

    def musik_datei(self):
        f = filedialog.askopenfilename(parent=self.root, title='Musikdatei wählen',
                                       filetypes=[('Musik', ' '.join('*' + e for e in MUSIK_ENDUNGEN)), ('Alle Dateien', '*.*')])
        if f:
            self.musik_setzen(f)
            self.musik_info()

    def musik_info(self):
        if self.musik_pfad() != self.musik_geladen:
            self.dauer_laden()
        m = self.cb_musik.get()
        if m == KEINE_MUSIK or not m:
            self.lbl_musik.config(text='Ohne Musik gibt es keine Tonspur. Der Takt ist fest (120 Schläge pro Minute).', foreground=MUTED)
        elif 'TESTTON' in m.upper():
            self.lbl_musik.config(text='Das ist nur ein Prüfton für den Takt, kein Musikstück. Nicht veröffentlichen.', foreground=WARN)
        else:
            self.lbl_musik.config(text='Vor dem Veröffentlichen prüfen: Lizenz für gewerbliche Nutzung, Quelle notieren.', foreground=MUTED)

    def takt_fest(self):
        return next((b for a, b in TAKTE if a == self.cb_takt.get()), '') == 'fest'

    def takt_info(self):
        if self.takt_fest():
            self.lbl_bpm.config(text='Schnitte im festen Raster, leer = 120')
            self.en_taktstart.state(['!disabled'])
        else:
            self.lbl_bpm.config(text='leer = automatisch erkennen')
            self.en_taktstart.state(['disabled'])

    def messung_info(self):
        """Regler hat sich geändert: Felder, Länge und Hinweise nachführen."""
        r = self.regler
        if r.maximum <= 0:
            self.var_von.set('')
            self.var_bis.set('')
            self.lbl_laenge.config(text='')
            t = 'Musik wählen, dann den Abschnitt festlegen, in dem das Tempo gleich bleibt.'
            self.lbl_messung.config(text=t)
            return
        self.var_von.set(zeit_text(r.von))
        self.var_bis.set(zeit_text(r.bis))
        self.lbl_laenge.config(text=f'Länge {r.bis - r.von:.1f} s'.replace('.', ',') + f' von {zeit_text(r.maximum)}')
        if r.ganz():
            self.lbl_messung.config(text=f'Das Tempo wird im ganzen Stück gemessen (0:00 bis {zeit_text(r.maximum)}). Den Abschnitt legst du im Reiter „Musik“ fest.')
        else:
            self.lbl_messung.config(text=f'Das Tempo wird nur von {zeit_text(r.von)} bis {zeit_text(r.bis)} gemessen. Den Abschnitt änderst du im Reiter „Musik“.')

    def felder_uebernehmen(self):
        r = self.regler
        if r.maximum <= 0:
            return
        try:
            r.setze_bereich(parse_zeit(self.var_von.get()), parse_zeit(self.var_bis.get()))
        except ValueError:
            self.messung_info()

    def stoppen(self):
        self.spielt = False
        try:
            import winsound
            winsound.PlaySound(None, 0)
        except Exception:
            pass
        self.regler.set_kopf(None)

    def fades(self):
        try:
            fi = float(self.var_ein.get().replace(',', '.') or 0)
            fo = float(self.var_aus.get().replace(',', '.') or 0)
            if fi < 0 or fo < 0:
                raise ValueError
        except ValueError:
            raise ValueError('Einblenden und Ausblenden müssen Zahlen ab 0 sein (Sekunden).')
        return fi, fo

    # ---- Eigener Stil (Haken) und Audio-Effekte
    def stil_vorgabe(self, key):
        """Welche Übergänge, Fahrten und Effekte der Stil von sich aus hat."""
        s = self.stile[key]
        ue = set(s.get('uebergaenge', []))
        be = set(s.get('bewegungen', []))
        ef = {k for k, (sk, std) in reel.EFFEKTE_ALLE.items()
              if (s.get('farbe', reel.FARBE_NEUTRAL) != reel.FARBE_NEUTRAL if sk is None else (s.get(sk) or 0) > 0)}
        return ue, be, ef

    def effekte_zuruecksetzen(self):
        key = self.stil_key()
        ue, be, ef = self.stil_vorgabe(key)
        for k, v in self.var_ue.items():
            v.set(k in ue)
        for k, v in self.var_be.items():
            v.set(k in be)
        for k, v in self.var_ef.items():
            v.set(k in ef)
        self.lbl_basis.config(text=f'Die Haken zeigen, was „{self.stil_anzeige[key]}“ enthält. Haken weg = aus, Haken dazu = ein. '
                                   'Ein Stilwechsel setzt die Haken zurück.')

    def audio_gewaehlt(self):
        return [k for k, n in AUDIO_NAMEN if self.var_au[k].get()]

    def audio_aus(self):
        for v in self.var_au.values():
            v.set(False)

    def wende_audio_an(self, arr):
        """Gewählte Audio-Effekte per FFmpeg auf ein Stück (int16, stereo) anwenden. Länge bleibt gleich."""
        import numpy as np
        kette = reel.audio_filter(self.audio_gewaehlt())
        if not kette:
            return arr
        r = subprocess.run([reel.finde_ffmpeg(), '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-',
                            '-af', kette, '-f', 's16le', '-ar', str(SR), '-ac', '2', '-'],
                           input=arr.tobytes(), capture_output=True, creationflags=reel.KEIN_FENSTER)
        out = np.frombuffer(r.stdout, dtype=np.int16)
        out = out[:len(out) // 2 * 2].reshape(-1, 2)
        if len(out) == 0:
            raise RuntimeError('Audio-Effekt fehlgeschlagen: ' + r.stderr.decode('utf-8', 'replace')[-200:])
        if len(out) < len(arr):
            out = np.vstack([out, np.zeros((len(arr) - len(out), 2), dtype=np.int16)])
        return out[:len(arr)]

    def schnitt_pcm(self, von, bis, fi, fo):
        import numpy as np
        a, b = int(round(von * SR)), int(round(bis * SR))
        seg = self.wende_audio_an(self.pcm[a:b]).astype(np.float32)
        n = len(seg)
        nfi, nfo = min(n, int(fi * SR)), min(n, int(fo * SR))
        if nfi > 0:
            seg[:nfi] *= np.linspace(0.0, 1.0, nfi, dtype=np.float32)[:, None]
        if nfo > 0:
            seg[n - nfo:] *= np.linspace(1.0, 0.0, nfo, dtype=np.float32)[:, None]
        return np.clip(np.rint(seg), -32768, 32767).astype(np.int16)

    def abschnitt_abspielen(self):
        self._abspielen_intern()
        # Meldung auch im Reiter „Audio“ zeigen (der Knopf steht dort und im Reiter „Musik“)
        self.lbl_audio.config(text=self.lbl_aktion.cget('text'), foreground=str(self.lbl_aktion.cget('foreground')))

    def _abspielen_intern(self):
        if self.pcm is None:
            self.lbl_aktion.config(text='Die Wellenform ist noch nicht fertig berechnet.', foreground=WARN)
            return
        try:
            fi, fo = self.fades()
        except ValueError as e:
            self.lbl_aktion.config(text=str(e), foreground=WARN)
            return
        import wave, winsound, tempfile
        von, bis = self.regler.von, self.regler.bis
        self.stoppen()
        try:
            arr = self.schnitt_pcm(von, bis, fi, fo)
        except RuntimeError as e:
            self.lbl_aktion.config(text=str(e), foreground=WARN)
            return
        pfad = os.path.join(tempfile.gettempdir(), 'reelmaschine_vorhoeren.wav')
        with wave.open(pfad, 'wb') as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(arr.tobytes())
        winsound.PlaySound(pfad, winsound.SND_FILENAME | winsound.SND_ASYNC)
        self.spielt = True
        self.spiel_start = time.monotonic()
        self.spiel_von, self.spiel_bis = von, bis
        self.lbl_aktion.config(text=f'Spielt {zeit_text(von)} bis {zeit_text(bis)} mit den eingestellten Ein- und Ausblendungen.', foreground=MUTED)
        self.kopf_takt()

    def kopf_takt(self):
        if not self.spielt:
            return
        t = self.spiel_von + (time.monotonic() - self.spiel_start)
        if t >= self.spiel_bis:
            self.stoppen()
            return
        self.regler.set_kopf(t)
        self.root.after(40, self.kopf_takt)

    def laenge_text(self):
        return f'{self.regler.bis - self.regler.von:.1f}'.replace('.', ',')

    def laenge_kopieren(self):
        if self.regler.maximum <= 0:
            return
        t = self.laenge_text()
        self.root.clipboard_clear()
        self.root.clipboard_append(t)
        self.root.update()
        self.lbl_aktion.config(text=f'Länge {t} s ist in der Zwischenablage.', foreground=MUTED)

    def laenge_uebernehmen(self):
        if self.regler.maximum <= 0:
            return
        L = self.regler.bis - self.regler.von
        self.var_dauer.set(str(int(round(L))))
        self.lbl_aktion.config(text=f'Reel-Länge auf {int(round(L))} s gesetzt (Reiter „Format & Länge“). Das ist die ungefähre Gesamtlänge '
                                    'mit Intro und Abspann. Das Programm trifft sie nur grob, indem es Bilder kürzer oder länger zeigt.', foreground=MUTED)

    def zuschneiden(self):
        if self.pcm is None or self.regler.maximum <= 0:
            self.lbl_aktion.config(text='Erst Musik wählen und die Wellenform abwarten.', foreground=WARN)
            return
        try:
            fi, fo = self.fades()
        except ValueError as e:
            self.lbl_aktion.config(text=str(e), foreground=WARN)
            return
        von, bis = round(self.regler.von, 2), round(self.regler.bis, 2)
        if fi + fo > (bis - von):
            self.lbl_aktion.config(text='Ein- und Ausblenden zusammen sind länger als der Abschnitt.', foreground=WARN)
            return
        quelle = self.musik_pfad()
        stamm = os.path.splitext(os.path.basename(quelle))[0]
        basis = f'{stamm}_ausschnitt_{int(von)}-{int(bis)}s'
        ziel = os.path.join(MUSIKORDNER, basis + '.flac')
        k = 2
        while os.path.exists(ziel):
            ziel = os.path.join(MUSIKORDNER, f'{basis}_{k}.flac')
            k += 1
        import soundfile as sf
        try:
            sf.write(ziel, self.schnitt_pcm(von, bis, fi, fo), SR, format='FLAC', subtype='PCM_16')
        except Exception as e:
            self.lbl_aktion.config(text='Speichern nicht möglich: ' + str(e)[:200], foreground=WARN)
            return
        # Erster Schlag liegt jetzt um "von" früher
        hinweis = ''
        alt = self.var_taktstart.get().strip().replace(',', '.')
        if alt:
            try:
                iv = 60.0 / float(self.var_bpm.get().replace(',', '.'))
                neu = (float(alt) - von) % iv
                self.var_taktstart.set(f'{neu:.2f}'.rstrip('0').rstrip('.'))
                hinweis = f' Erster Schlag auf {self.var_taktstart.get()} s umgerechnet.'
            except ValueError:
                self.var_taktstart.set('')
                hinweis = ' Der alte erste Schlag wurde gelöscht, bitte neu messen.'
        L = bis - von
        schaetzung = None
        try:
            schaetzung = float(self.var_dauer.get().replace(',', '.')) if self.var_dauer.get().strip() else len(self.bilder) * 2.2 + 7
        except ValueError:
            pass
        warn = ''
        if schaetzung and L < schaetzung * 0.85:
            warn = f' Achtung: Das Reel dauert voraussichtlich etwa {schaetzung:.0f} s, der Ausschnitt nur {L:.0f} s. Die Musik würde wiederholt.'
        if self.audio_gewaehlt():
            self.audio_aus()
            hinweis += ' Die Audio-Effekte sind in die Datei eingerechnet und im Reiter „Audio“ ausgeschaltet.'
        self.stoppen()
        self.musik_liste()
        name = os.path.basename(ziel)
        self.messung_vorgabe = None
        self.cb_musik.set(name)
        self.musik_info()
        self.lbl_aktion.config(text=f'Gespeichert als {name} im Ordner „musik“ (Länge {L:.1f} s) und als Musik gewählt. '
                                    f'Das Original ist unverändert.{hinweis}{warn}', foreground=WARN if warn else MUTED)

    def dauer_laden(self):
        """Stück mit FFmpeg dekodieren (ohne Fenster), Wellenform berechnen und den Regler einstellen."""
        p = self.musik_pfad()
        self.musik_geladen = p
        self.stoppen()
        self.pcm = None
        self.regler.loesche_wellen()
        if not p:
            self.regler.setze(0)
            return

        def arbeit():
            try:
                import numpy as np
                r = subprocess.run([reel.finde_ffmpeg(), '-v', 'error', '-i', p, '-vn', '-ac', '2', '-ar', str(SR), '-f', 's16le', '-'],
                                   capture_output=True, creationflags=reel.KEIN_FENSTER)
                pcm = np.frombuffer(r.stdout, dtype=np.int16)
                pcm = pcm[:len(pcm) // 2 * 2].reshape(-1, 2)
                if len(pcm) < SR:
                    raise RuntimeError('zu kurz oder nicht lesbar')
                x = pcm.astype(np.float32).mean(axis=1) / 32768.0
                n = int(min(2400, max(50, len(x) // 200)))
                edges = (np.arange(n) * len(x) // n).astype(int)
                mx = np.maximum.reduceat(x, edges)
                mn = np.minimum.reduceat(x, edges)
                cnt = np.diff(np.append(edges, len(x)))
                rms = np.sqrt(np.add.reduceat(x * x, edges) / cnt)
                self.q.put(('wellen', p, len(x) / SR, mx, mn, rms, pcm))
            except Exception:
                self.q.put(('dauer', p, 0.0))
        threading.Thread(target=arbeit, daemon=True).start()

    def abschnitt(self):
        """(von, bis) oder None, wenn das ganze Stück gemessen wird."""
        return None if self.regler.ganz() else (round(self.regler.von, 1), round(self.regler.bis, 1))

    def tempo_erkennen(self):
        p = self.musik_pfad()
        if not p:
            messagebox.showinfo('Keine Musik', 'Bitte zuerst eine Musikdatei wählen.', parent=self.root)
            return
        self.btn_tempo.config(state='disabled')
        self.lbl_tempo.config(text='Musik wird analysiert, das dauert einen Moment …', foreground=MUTED)
        absch = self.abschnitt()

        def arbeit():
            try:
                import numpy as np
                b = reel.analyse_musik(p, None, absch)
                t = np.asarray(b['times'], dtype=float)
                if absch:   # nur die Schläge im Messabschnitt zählen
                    m = (t >= absch[0]) & (t <= absch[1])
                    if m.sum() >= 4:
                        t = t[m]
                # Gerade durch die Schläge: genauer als ein einzelner Abstand
                iv, t0 = np.polyfit(np.arange(len(t)), t, 1)
                iv = float(iv)
                erster = float(t0) % iv   # frühester Schlag im Stück, passend zum gemessenen Raster
                self.q.put(('tempo', 60.0 / iv, erster, float(b['dauer']), absch))
            except Exception as e:
                self.q.put(('tempofehler', str(e)))
        threading.Thread(target=arbeit, daemon=True).start()

    def tempo_faktor(self, f):
        try:
            v = float(self.var_bpm.get().replace(',', '.')) * f
        except ValueError:
            self.lbl_tempo.config(text='Im Feld „Tempo“ steht noch keine Zahl. Erst erkennen lassen.', foreground=WARN)
            return
        self.var_bpm.set(f'{v:.1f}'.rstrip('0').rstrip('.'))
        self.lbl_tempo.config(text=f'Tempo auf {self.var_bpm.get()} gesetzt.', foreground=MUTED)

    def musik_pfad(self):
        m = self.cb_musik.get()
        if not m or m == KEINE_MUSIK:
            return None
        return self.musik_dateien.get(m)

    # ------------------------------------------------------------ Speichern
    def zahl_oder_leer(self, s, name):
        s = s.strip().replace(',', '.')
        if not s:
            return ''
        try:
            v = float(s)
            if v <= 0:
                raise ValueError
        except ValueError:
            raise ValueError(f'„{name}“ muss eine Zahl größer als 0 sein (oder leer).')
        return str(int(v)) if v == int(v) else str(v)

    def speichern(self, still=False):
        if not self.projekt:
            return False
        try:
            dauer = self.zahl_oder_leer(self.var_dauer.get(), 'Länge')
            bpm = self.zahl_oder_leer(self.var_bpm.get(), 'Tempo')
            ts = self.var_taktstart.get().strip().replace(',', '.')
            if ts:
                if float(ts) < 0:
                    raise ValueError
            taktstart = ts
        except ValueError as e:
            m = str(e) if str(e).startswith('„') else 'Der erste Schlag muss eine Zahl ab 0 sein (oder leer).'
            messagebox.showwarning('Eingabe prüfen', m, parent=self.root)
            return False
        p = self.pfad()
        z = ['# Von der ReelMaschine (Fenster) geschrieben. Darf auch von Hand bearbeitet werden.']
        z.append('stil: ' + self.stil_key())
        mp = self.musik_pfad()
        if mp:
            z.append('musik: ' + mp)
        if self.var_titel.get().strip():
            z.append('titel: ' + self.var_titel.get().strip())
        if self.var_untertitel.get().strip():
            z.append('untertitel: ' + self.var_untertitel.get().strip())
        for l in self.tx_abspann.get('1.0', 'end').splitlines():
            if l.strip():
                z.append('abspann: ' + l.strip())
        logo = next((b for a, b in LOGOS if a == self.cb_logo.get()), 'standard')
        if logo != 'standard':
            z.append('logo: ' + logo)
        if not self.var_intro.get():
            z.append('intro: aus')
        if not self.var_abspann.get():
            z.append('abspann_an: aus')
        fm = next((b for a, b in FORMATE if a == self.cb_format.get()), '')
        if fm:
            z.append('bildformat: ' + fm)
        if dauer:
            z.append('dauer: ' + dauer)
        pz = next((b for a, b in PULSE if a == self.cb_puls.get()), '')
        if pz:
            z.append('puls: ' + pz)
        vue, vbe, vef = self.stil_vorgabe(self.stil_key())
        sue = {k for k, v in self.var_ue.items() if v.get()}
        sbe = {k for k, v in self.var_be.items() if v.get()}
        sef = {k for k, v in self.var_ef.items() if v.get()}
        if not sue or not sbe:
            messagebox.showwarning('Eingabe prüfen', 'Im Reiter „Effekte“ muss mindestens ein Übergang und eine Kamerafahrt angehakt sein.', parent=self.root)
            return False
        if sue != vue:
            z.append('uebergaenge: ' + ', '.join(k for k, n in UEBERGANG_NAMEN if k in sue))
        if sbe != vbe:
            z.append('bewegungen: ' + ', '.join(k for k, n in BEWEGUNG_NAMEN if k in sbe))
        if sef != vef:
            z.append('effekte: ' + ', '.join(k for k, n in EFFEKT_NAMEN if k in sef))
        au = self.audio_gewaehlt()
        if au:
            z.append('audio: ' + ', '.join(au))
        ab = self.abschnitt()
        if ab:
            z.append(f'messung: {ab[0]:g}-{ab[1]:g}')
        if self.takt_fest():
            z.append('takt: fest')
            if taktstart:
                z.append('taktstart: ' + taktstart)
        if bpm:
            z.append('bpm: ' + bpm)
        for k, v in self.extra.items():
            z.append(f'{k}: {v}')
        with open(os.path.join(p, 'reel.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(z) + '\n')
        with open(os.path.join(p, 'reihenfolge.txt'), 'w', encoding='utf-8') as f:
            f.write('# Bilder des Reels in dieser Reihenfolge (vom Fenster geschrieben)\n' + '\n'.join(self.bilder) + '\n')
        bt = []
        namen = {n.lower(): n for n in self.bilder}
        for k, t in self.texte.items():
            if k in namen and t:
                bt.append(f'{namen[k]} = {t}')
        with open(os.path.join(p, 'bildtexte.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(bt) + ('\n' if bt else ''))
        if not still:
            self.lbl_status.config(text='Gespeichert.')
        return True

    # ------------------------------------------------------------ Bauen
    def logzeile(self, t):
        self.log.configure(state='normal')
        self.log.insert('end', t + '\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    def knoepfe(self, laeuft):
        self.btn_vor.config(state='disabled' if laeuft else 'normal')
        self.btn_fertig.config(state='disabled' if laeuft else 'normal')
        self.btn_stop.config(state='normal' if laeuft else 'disabled')

    def kommando(self, vorschau):
        c = [sys.executable, '-u', os.path.join(BASE, 'reel.py'), '--ordner', self.pfad(), '--zufall', str(max(1, int(self.var_zufall.get() or 1)))]
        if vorschau:
            c.append('--vorschau')
        return c

    def bauen(self, vorschau):
        if self.proc is not None:
            return
        if not self.projekt:
            messagebox.showinfo('Erst ein Reel', 'Bitte zuerst „Neues Reel …“ wählen.', parent=self.root)
            return
        if not self.bilder:
            messagebox.showinfo('Keine Bilder', 'Im Reel sind noch keine Bilder.', parent=self.root)
            return
        if not self.speichern(still=True):
            return
        if not vorschau and self.musik_pfad() and 'TESTTON' in self.musik_pfad().upper():
            if not messagebox.askyesno('Nur Prüfton', 'Als Musik ist der Prüfton gewählt, kein echtes Stück. Trotzdem das fertige Reel bauen?', parent=self.root):
                return
        self.log.configure(state='normal')
        self.log.delete('1.0', 'end')
        self.log.configure(state='disabled')
        self.pb['value'] = 0
        self.letzte_datei = None
        self.btn_play.config(state='disabled')
        self.knoepfe(True)
        self.lbl_status.config(text='Wird gestartet …')
        self.abgebrochen = False
        env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
        flags = 0x08000000 if os.name == 'nt' else 0  # kein Konsolenfenster
        try:
            self.proc = subprocess.Popen(self.kommando(vorschau), cwd=BASE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=flags)
        except Exception as e:
            self.knoepfe(False)
            self.lbl_status.config(text='Start nicht möglich: ' + str(e))
            return
        threading.Thread(target=self.lese, args=(self.proc,), daemon=True).start()

    def lese(self, proc):
        puffer = b''
        while True:
            b = proc.stdout.read(1)
            if not b:
                break
            if b in (b'\r', b'\n'):
                if puffer:
                    self.q.put(('zeile', puffer.decode('utf-8', 'replace'), b == b'\n'))
                puffer = b''
            else:
                puffer += b
        if puffer:
            self.q.put(('zeile', puffer.decode('utf-8', 'replace'), True))
        proc.wait()
        self.q.put(('ende', proc.returncode))

    def poll(self):
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == 'zeile':
                    t = m[1].strip()
                    mm = re.search(r'Bild (\d+) von (\d+)', t)
                    if mm:
                        a, b = int(mm.group(1)), int(mm.group(2))
                        self.pb['value'] = 100.0 * a / max(1, b)
                        rest = re.search(r'noch etwa (.*?)\)', t)
                        self.lbl_status.config(text=f'Bild {a} von {b}' + (f', noch etwa {rest.group(1)}' if rest else ''))
                        continue
                    if t.startswith('Datei: '):
                        self.letzte_datei = t[7:].strip()
                    if t:
                        self.logzeile(t)
                elif m[0] == 'tempo':
                    self.btn_tempo.config(state='normal')
                    self.var_bpm.set(f'{m[1]:.1f}'.rstrip('0').rstrip('.'))
                    self.var_taktstart.set(f'{m[2]:.2f}'.rstrip('0').rstrip('.'))
                    wo = f'im Abschnitt {zeit_text(m[4][0])} bis {zeit_text(m[4][1])}' if m[4] else 'im ganzen Stück'
                    self.lbl_tempo.config(foreground=MUTED, text=(
                        f'Erkannt {wo}: {m[1]:.1f} Schläge pro Minute, erster Schlag bei {m[2]:.2f} s. Beides ist eingetragen. '
                        'Wirkt es zu schnell oder zu langsam, hilft ½ oder ×2.'))
                elif m[0] == 'wellen':
                    if m[1] == self.musik_geladen:
                        self.pcm = m[6]
                        v = self.messung_vorgabe
                        self.messung_vorgabe = None
                        self.regler.set_wellen(m[3], m[4], m[5])
                        self.regler.setze(m[2], v[0] if v else None, v[1] if v else None)
                elif m[0] == 'dauer':
                    if m[1] == self.musik_geladen and m[2] > 0:
                        v = self.messung_vorgabe
                        self.messung_vorgabe = None
                        self.regler.setze(m[2], v[0] if v else None, v[1] if v else None)
                    elif m[1] == self.musik_geladen:
                        self.regler.setze(0)
                        self.lbl_messung.config(text='Die Länge des Stücks ließ sich nicht lesen. Es wird ganz gemessen.')
                elif m[0] == 'tempofehler':
                    self.btn_tempo.config(state='normal')
                    self.lbl_tempo.config(foreground=WARN, text='Das Tempo ließ sich nicht erkennen: ' + m[1][:160])
                elif m[0] == 'ende':
                    self.proc = None
                    self.knoepfe(False)
                    if self.abgebrochen:
                        self.lbl_status.config(text='Abgebrochen.')
                    elif m[1] == 0 and self.letzte_datei and os.path.exists(self.letzte_datei):
                        self.pb['value'] = 100
                        self.lbl_status.config(text='Fertig: ' + os.path.basename(self.letzte_datei))
                        self.btn_play.config(state='normal')
                    else:
                        self.lbl_status.config(text='Das hat nicht geklappt. Genaueres steht im Protokoll unten.')
        except queue.Empty:
            pass
        self.root.after(150, self.poll)

    def abbrechen(self):
        if self.proc is not None:
            self.abgebrochen = True
            try:
                subprocess.run(['taskkill', '/T', '/F', '/PID', str(self.proc.pid)], capture_output=True, creationflags=0x08000000)
            except Exception:
                self.proc.terminate()

    def abspielen(self):
        if self.letzte_datei and os.path.exists(self.letzte_datei):
            os.startfile(self.letzte_datei)

    def ausgabe_oeffnen(self):
        os.makedirs(AUSGABE, exist_ok=True)
        os.startfile(AUSGABE)

    def schliessen(self):
        if self.proc is not None:
            if not messagebox.askyesno('Reel wird gebaut', 'Es läuft gerade ein Reel. Wirklich schließen und abbrechen?', parent=self.root):
                return
            self.abbrechen()
        self.stoppen()
        self.speichern(still=True)
        self.root.destroy()


def main():
    root = tk.Tk()
    stil_anwenden(root)
    App(root)
    root.mainloop()


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        import traceback
        with open(os.path.join(BASE, 'fenster_fehler.txt'), 'w', encoding='utf-8') as f:
            f.write(traceback.format_exc())
        raise
