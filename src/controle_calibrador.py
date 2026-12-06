# -*- coding: utf-8 -*-
"""
Calibrador de Controle (Windows) - V1.1

- Identifica os controles conectados (XInput) e voce escolhe qual corrigir
- Calibracao AUTOMATICA de gatilhos e analogicos (media robusta das medicoes)
- Envia o resultado para um controle Xbox 360 VIRTUAL (ViGEmBus)
- Esconde SOMENTE o original do controle escolhido (HidHide), so enquanto a correcao estiver ativa
- Sempre abre como Administrador
"""
import atexit
import ctypes
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import vgamepad as vg
except Exception:  # vgamepad nao instalado
    vg = None

APP_VERSION = "1.1"
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "CalibradorControle")
PROFILE_PATH = os.path.join(APP_DIR, "perfil.json")
HIDDEN_PATH = os.path.join(APP_DIR, "escondidos.json")
SECTORS = 16  # o circulo do analogico e dividido em 16 fatias
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ------------------------------------------------------------ Administrador
def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def ensure_admin():
    """Se nao estiver como administrador, reabre pedindo permissao."""
    if not hasattr(ctypes, "windll") or is_admin():
        return
    args = sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv
    params = " ".join('"%s"' % a for a in args)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
    sys.exit(0)


# ----------------------------------------------------------------- XInput
class XINPUT_GAMEPAD(ctypes.Structure):
    _fields_ = [("wButtons", ctypes.c_ushort), ("bLeftTrigger", ctypes.c_ubyte),
                ("bRightTrigger", ctypes.c_ubyte), ("sThumbLX", ctypes.c_short),
                ("sThumbLY", ctypes.c_short), ("sThumbRX", ctypes.c_short),
                ("sThumbRY", ctypes.c_short)]


class XINPUT_STATE(ctypes.Structure):
    _fields_ = [("dwPacketNumber", ctypes.c_ulong), ("Gamepad", XINPUT_GAMEPAD)]


class XINPUT_VIBRATION(ctypes.Structure):
    _fields_ = [("wLeftMotorSpeed", ctypes.c_ushort), ("wRightMotorSpeed", ctypes.c_ushort)]


class XINPUT_CAPS_EX(ctypes.Structure):  # XInputGetCapabilitiesEx (ordinal 108), layout usado pelo SDL
    _fields_ = [("Type", ctypes.c_ubyte), ("SubType", ctypes.c_ubyte), ("Flags", ctypes.c_ushort),
                ("Gamepad", XINPUT_GAMEPAD), ("LeftMotor", ctypes.c_ushort), ("RightMotor", ctypes.c_ushort),
                ("vendorId", ctypes.c_ushort), ("productId", ctypes.c_ushort),
                ("revisionId", ctypes.c_ushort), ("a4", ctypes.c_ulong)]


def _load_xinput():
    if not hasattr(ctypes, "windll"):
        return None
    for name in ("xinput1_4", "xinput1_3", "xinput9_1_0"):
        try:
            return ctypes.windll.LoadLibrary(name)
        except OSError:
            pass
    return None


XINPUT = _load_xinput()


def _load_caps_ex():
    if XINPUT is None:
        return None
    try:
        f = XINPUT[108]
        f.restype = ctypes.c_ulong
        f.argtypes = [ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.POINTER(XINPUT_CAPS_EX)]
        return f
    except Exception:
        return None


XCAPS = _load_caps_ex()


def read_slot(i):
    """Retorna (botoes, LT, RT, LX, LY, RX, RY) ou None se desconectado."""
    if XINPUT is None or i is None:
        return None
    st = XINPUT_STATE()
    if XINPUT.XInputGetState(i, ctypes.byref(st)) != 0:
        return None
    g = st.Gamepad
    return (g.wButtons, g.bLeftTrigger, g.bRightTrigger,
            g.sThumbLX, g.sThumbLY, g.sThumbRX, g.sThumbRY)


SUBTYPES = {1: "Controle", 2: "Volante", 3: "Arcade stick", 4: "Joystick de voo", 5: "Tapete de dança",
            6: "Guitarra", 7: "Guitarra", 8: "Bateria", 11: "Guitarra baixo", 19: "Arcade pad"}
VENDORS = {0x045E: "Microsoft/Xbox", 0x054C: "Sony", 0x057E: "Nintendo", 0x046D: "Logitech",
           0x0E6F: "PDP", 0x0F0D: "HORI", 0x24C6: "PowerA", 0x20D6: "PowerA", 0x1532: "Razer",
           0x2DC8: "8BitDo", 0x044F: "Thrustmaster", 0x0738: "Mad Catz", 0x2563: "Genérico",
           0x0079: "Genérico", 0x1BAD: "Harmonix", 0x28DE: "Valve", 0x2F24: "Magicsee"}


def controller_info(i):
    """Dados de identificacao do controle no slot i, ou None se vazio."""
    if read_slot(i) is None:
        return None
    info = {"slot": i, "vid": None, "pid": None, "sub": None}
    if XCAPS:
        try:
            c = XINPUT_CAPS_EX()
            if XCAPS(1, i, 0, ctypes.byref(c)) == 0:
                info.update(vid=c.vendorId or None, pid=c.productId or None, sub=c.SubType)
        except Exception:
            pass
    return info


def with_ranks(infos):
    """Controles identicos (mesmo VID:PID) recebem rank 0,1,2... na ordem dos slots."""
    seen = {}
    for inf in infos:
        k = (inf["vid"], inf["pid"])
        inf["rank"] = seen.get(k, 0) if inf["vid"] is not None else 0
        seen[k] = inf["rank"] + 1
    return infos


def profile_key(inf):
    if inf["vid"] is None:
        return "slot%d" % inf["slot"]
    return "%04X:%04X%s" % (inf["vid"], inf["pid"], ("#%d" % inf["rank"]) if inf["rank"] else "")


def describe(inf):
    nome = SUBTYPES.get(inf["sub"], "Controle")
    if inf["vid"] is None:
        return "Controle %d — %s" % (inf["slot"] + 1, nome)
    marca = VENDORS.get(inf["vid"], "Fabricante %04X" % inf["vid"])
    return "Controle %d — %s • %s  [%04X:%04X]" % (inf["slot"] + 1, nome, marca, inf["vid"], inf["pid"])


def vibrate(slot, ms=700):
    if XINPUT is None:
        return
    try:
        v = XINPUT_VIBRATION(60000, 60000)
        XINPUT.XInputSetState(slot, ctypes.byref(v))
        threading.Timer(ms / 1000.0, lambda: XINPUT.XInputSetState(slot, ctypes.byref(XINPUT_VIBRATION(0, 0)))).start()
    except Exception:
        pass


# ----------------------------------------------------------------- HidHide
HH_PATHS = [
    r"C:\Program Files\Nefarius Software Solutions\HidHide\x64\HidHideCLI.exe",
    r"C:\Program Files\Nefarius Software Solutions\HidHide\HidHideCLI.exe",
]
VIDPID1 = re.compile(r"VID_([0-9A-F]{4})&PID_([0-9A-F]{4})", re.I)
VIDPID2 = re.compile(r"VID&[0-9A-F]{4}([0-9A-F]{4})_PID&([0-9A-F]{4})", re.I)  # Bluetooth


def vidpid_of(text):
    m = VIDPID1.search(text) or VIDPID2.search(text)
    return (int(m.group(1), 16), int(m.group(2), 16)) if m else None


def hh_cli():
    for p in HH_PATHS:
        if os.path.exists(p):
            return p
    return shutil.which("HidHideCLI")


def hh_run(cli, args):
    return subprocess.run([cli] + args, capture_output=True, text=True, timeout=20, creationflags=NOWIN)


def hh_groups(cli):
    """Lista de grupos de dispositivos (um grupo = um controle fisico) como conjuntos de caminhos."""
    txt = hh_run(cli, ["--dev-gaming"]).stdout or ""
    groups = []
    try:
        data = json.loads(txt)
        if isinstance(data, dict):
            data = [data]
        for grp in data:
            paths = set()
            for d in grp.get("devices", []):
                if d.get("present", True):
                    for k in ("deviceInstancePath", "baseContainerDeviceInstancePath"):
                        if d.get(k):
                            paths.add(d[k])
            if paths:
                groups.append(paths)
    except Exception:
        rx = r'"(?:deviceInstancePath|baseContainerDeviceInstancePath)"\s*:\s*"((?:[^"\\]|\\.)*)"'
        for m in re.finditer(rx, txt):
            groups.append({m.group(1).replace("\\\\", "\\")})
    return groups


def hh_blacklist(cli):
    txt = hh_run(cli, ["--dev-list"]).stdout or ""
    try:
        data = json.loads(txt)
        return [x for x in data if isinstance(x, str)]
    except Exception:
        return [ln.strip().strip('",') for ln in txt.splitlines() if ln.strip().strip('",[]')]


def hh_hide_one(vid, pid, rank):
    """Esconde SOMENTE o controle escolhido. Retorna (ok, mensagem)."""
    cli = hh_cli()
    if not cli:
        return False, ("HidHide não encontrado. Instale o HidHide e reinicie o PC (veja o README), "
                       "senão o jogo enxerga 2 controles.")
    if vid is None:
        return False, "Não consegui identificar o modelo deste controle, então não escondi nada (o jogo pode ver 2 controles)."
    try:
        cands = [g for g in hh_groups(cli) if any(vidpid_of(p) == (vid, pid) for p in g)]
        if not cands:
            return False, "O HidHide não encontrou este controle. Nada foi escondido (o jogo pode ver 2 controles)."
        paths = sorted(cands[min(rank, len(cands) - 1)])
        hh_run(cli, ["--app-reg", sys.executable])
        for p in paths:
            hh_run(cli, ["--dev-hide", p])
        hh_run(cli, ["--cloak-on"])
        os.makedirs(APP_DIR, exist_ok=True)
        with open(HIDDEN_PATH, "w", encoding="utf-8") as f:
            json.dump(paths, f)
        hh_guardian(cli, paths)
        msg = "Só o controle escolhido foi escondido dos jogos. Os outros continuam normais."
        if len(cands) > 1:
            msg += "\nAtenção: há %d controles idênticos. Se escondeu o errado, desative, escolha o outro e ative de novo." % len(cands)
        return True, msg
    except Exception as ex:
        return False, "Falha ao configurar o HidHide: %s" % ex


def hh_guardian(cli, paths):
    """Processo separado que DESFAZ o esconder se este programa for fechado a forca ou travar."""
    try:
        q = lambda x: x.replace("'", "''")
        cmds = "".join("& '%s' --dev-unhide '%s' | Out-Null; " % (q(cli), q(p)) for p in paths)
        cmds += ("if (-not (& '%s' --dev-list | Where-Object { $_ -match '\\S' -and $_ -notmatch '^[\\[\\]]' })) "
                 "{ & '%s' --cloak-off | Out-Null }; " % (q(cli), q(cli)))
        cmds += "Remove-Item -LiteralPath '%s' -Force -ErrorAction SilentlyContinue" % q(HIDDEN_PATH)
        ps = "Wait-Process -Id %d -ErrorAction SilentlyContinue; %s" % (os.getpid(), cmds)
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass",
                          "-Command", ps], creationflags=NOWIN | 0x00000008)
    except Exception:
        pass


def hh_restore():
    """Desfaz o esconder feito por este app. So desliga o HidHide se nao sobrar nenhum outro dispositivo escondido."""
    if not os.path.exists(HIDDEN_PATH):
        return
    cli = hh_cli()
    try:
        with open(HIDDEN_PATH, "r", encoding="utf-8") as f:
            paths = json.load(f)
        if cli:
            for p in paths:
                hh_run(cli, ["--dev-unhide", p])
            if not hh_blacklist(cli):
                hh_run(cli, ["--cloak-off"])
        os.remove(HIDDEN_PATH)
    except Exception:
        pass


def hh_release_all():
    """Emergencia: tira TODOS os dispositivos da lista de escondidos do HidHide."""
    cli = hh_cli()
    if not cli:
        return False
    try:
        for it in hh_blacklist(cli):
            hh_run(cli, ["--dev-unhide", it])
        hh_run(cli, ["--cloak-off"])
        if os.path.exists(HIDDEN_PATH):
            os.remove(HIDDEN_PATH)
        return True
    except Exception:
        return False


# ----------------------------------------------------------------- Perfis
def default_profile():
    return {"lt": [0, 255], "rt": [0, 255], "ls": None, "rs": None, "deadzone": 0.05}


def load_store():
    try:
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {}
    if isinstance(data, dict) and "lt" in data:  # formato antigo (V1.0): um perfil so
        data = {"_antigo": data}
    return data if isinstance(data, dict) else {}


STORE = load_store()


def get_profile(key):
    p = STORE.get(key)
    if p is None:
        p = STORE.pop("_antigo", None) or default_profile()  # aproveita a calibracao da V1.0 uma vez
        STORE[key] = p
    for k, v in default_profile().items():
        p.setdefault(k, v)
    return p


def save_profile(_p=None):
    try:
        os.makedirs(APP_DIR, exist_ok=True)
        with open(PROFILE_PATH, "w", encoding="utf-8") as f:
            json.dump(STORE, f, indent=2)
    except Exception:
        pass


# ------------------------------------------------------------- Calibracao
def pct(v, full=255.0):
    return int(round(v * 100.0 / full))


def median(a):
    s = sorted(a)
    return s[len(s) // 2] if s else 0


def apply_trigger(v, lo, hi):
    if hi - lo < 20:  # calibracao invalida -> nao mexe
        return v
    x = (v - lo) / float(hi - lo)
    return int(max(0.0, min(1.0, x)) * 255)


def sector_of(dx, dy):
    ang = math.atan2(dy, dx) % (2 * math.pi)
    return int(ang / (2 * math.pi) * SECTORS) % SECTORS


def apply_stick(x, y, cal, deadzone):
    """Normaliza o analogico pelo alcance real medido em cada direcao."""
    if not cal:
        return x, y
    dx, dy = x - cal["cx"], y - cal["cy"]
    r = math.hypot(dx, dy)
    if r < 1:
        return 0, 0
    ang = math.atan2(dy, dx) % (2 * math.pi)
    pos = ang / (2 * math.pi) * SECTORS - 0.5
    i = math.floor(pos)
    f = pos - i
    radii = cal["radii"]
    maxr = radii[i % SECTORS] * (1 - f) + radii[(i + 1) % SECTORS] * f
    maxr = max(maxr, 6000.0)
    n = min(r / maxr, 1.0)
    if n < deadzone:
        return 0, 0
    n = (n - deadzone) / (1.0 - deadzone)
    ox = int(max(-32768, min(32767, dx / r * n * 32767)))
    oy = int(max(-32768, min(32767, dy / r * n * 32767)))
    return ox, oy


def robust_max(samples):
    """Alcance 'tipico' da borda: ignora picos isolados (instabilidade) e tira a media do topo."""
    if len(samples) < 5:
        return 0.0
    s = sorted(samples, reverse=True)
    s = s[min(2, len(s) // 10):]
    top = s[:max(3, len(s) // 10)]
    return sum(top) / float(len(top))


def build_stick_cal(cx, cy, maxes):
    filled = [v for v in maxes if v > 0]
    if len(filled) < SECTORS * 0.75:
        return None
    med = sorted(filled)[len(filled) // 2]
    return {"cx": cx, "cy": cy, "radii": [(v if v > 0 else med) * 0.96 for v in maxes]}


def trigger_cal(peaks, rest):
    """Calcula [min, max] do gatilho a partir dos apertos medidos."""
    pk = sorted(peaks)
    med, q1 = pk[len(pk) // 2], pk[len(pk) // 4]
    hi = 255 if (med >= 245 and q1 >= 240) else max(60, int(min(med * 0.92, q1)))
    rs = sorted(rest)
    lo = int(rs[int(0.95 * (len(rs) - 1))]) if rs else 0
    return [min(lo, 40), hi]


# ------------------------------------------------------------------ Motor
def new_trig_rec():
    return {"peaks": [], "in": False, "cur": 0, "rest": []}


class Engine(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.profile = default_profile()
        self.ident = None
        self.lock = threading.Lock()
        self.running = True
        self.slot = None
        self.raw = None
        self.out = None
        self.pad = None
        self.virtual_on = False
        self.last_sent = None
        self.mode = None
        self.mode_end = 0.0
        self.queue = []
        self.report = []
        self.rec = {}
        self.msg = ""

    # --- controle pelo app
    def select(self, slot, profile, ident):
        with self.lock:
            self.slot, self.profile, self.ident = slot, profile, ident
            self.mode, self.queue, self.raw, self.out = None, [], None, None

    def begin(self, mode):
        with self.lock:
            if self.mode or self.slot is None or self.raw is None:
                return False
            self.report = []
            self.queue = ["sticks"] if mode == "all" else []
            self._start_phase("triggers" if mode == "all" else mode, time.time())
            return True

    def reset_profile(self):
        with self.lock:
            self.profile.clear()
            self.profile.update(default_profile())
            self.mode, self.queue = None, []
            save_profile()
            self.msg = "Configurações deste controle restauradas para o padrão."

    def start_virtual(self, hide=True):
        if vg is None:
            raise RuntimeError("A biblioteca 'vgamepad' não está instalada.\nReinstale o programa pelo instalador.")
        if self.slot is None or self.raw is None:
            raise RuntimeError("Escolha um controle conectado primeiro.")
        ok, note = (hh_hide_one(*self.ident) if hide and self.ident else (True, ""))
        try:
            self.pad = vg.VX360Gamepad()
        except Exception as ex:
            hh_restore()
            raise RuntimeError("Não consegui criar o controle virtual.\n"
                               "O driver ViGEmBus está instalado? (reinstale pelo instalador e reinicie o PC)\n\n%s" % ex)
        self.last_sent = None
        self.virtual_on = True
        return ok, note

    def stop_virtual(self):
        self.virtual_on = False
        pad, self.pad = self.pad, None
        if pad is not None:
            try:
                pad.reset()
                pad.update()
            except Exception:
                pass
            del pad
        hh_restore()

    def stop(self):
        self.running = False
        self.stop_virtual()

    # --- loop principal
    def run(self):
        while self.running:
            s = read_slot(self.slot)
            if s is None:
                self.raw = None
                self.out = None
                if self.virtual_on and self.pad is not None and self.last_sent != "neutral":
                    self.pad.reset()
                    self.pad.update()
                    self.last_sent = "neutral"
                time.sleep(0.02)
                continue
            t = time.time()
            with self.lock:
                if self.mode:
                    self._calibrate(s, t)
                p = self.profile
                dz = p.get("deadzone", 0.05)
                lx, ly = apply_stick(s[3], s[4], p.get("ls"), dz)
                rx, ry = apply_stick(s[5], s[6], p.get("rs"), dz)
                out = (apply_trigger(s[1], *p["lt"]), apply_trigger(s[2], *p["rt"]), lx, ly, rx, ry)
            self.raw = s[1:]
            self.out = out
            if self.virtual_on and self.pad is not None:
                key = (s[0],) + out
                if key != self.last_sent:
                    pad = self.pad
                    pad.report.wButtons = s[0]
                    pad.left_trigger(out[0])
                    pad.right_trigger(out[1])
                    pad.left_joystick(out[2], out[3])
                    pad.right_joystick(out[4], out[5])
                    pad.update()
                    self.last_sent = key
            time.sleep(0.004)

    # --- fases da calibracao
    def _start_phase(self, mode, t):
        self.mode = mode
        if mode == "triggers":
            self.rec = {"last": t, "lt": new_trig_rec(), "rt": new_trig_rec()}
            self.mode_end = t + 25
        else:
            self.rec = {"stage": "center", "cs": [],
                        "lsamp": [[] for _ in range(SECTORS)], "rsamp": [[] for _ in range(SECTORS)]}
            self.mode_end = t + 1.5

    def _next_phase(self, t):
        if self.queue:
            self._start_phase(self.queue.pop(0), t)
        else:
            self.mode = None
            save_profile()
            self.msg = "\n".join(self.report) or "Pronto."

    def _calibrate(self, s, t):
        if not self.mode:
            return
        lt, rt, lx, ly, rx, ry = s[1:]
        r = self.rec
        left = self.mode_end - t
        secs = max(0, int(left) + 1)
        if self.mode == "triggers":
            for k, v in (("lt", lt), ("rt", rt)):
                d = r[k]
                if not d["in"]:
                    if v >= 60:
                        d["in"], d["cur"], r["last"] = True, v, t
                    elif len(d["rest"]) < 3000:
                        d["rest"].append(v)
                else:
                    d["cur"] = max(d["cur"], v)
                    r["last"] = t
                    if v <= 25:  # soltou: registra o pico desse aperto
                        d["peaks"].append(d["cur"])
                        d["in"] = False
            nl, nr = len(r["lt"]["peaks"]), len(r["rt"]["peaks"])
            self.msg = ("Aperte LT e RT até o fundo e SOLTE por completo, 8 vezes cada.\n"
                        "Apertos medidos: LT %d/8   RT %d/8" % (nl, nr))
            if left <= 0 or (nl >= 8 and nr >= 8) or (max(nl, nr) >= 8 and t - r["last"] > 3):
                for k, nome in (("lt", "LT"), ("rt", "RT")):
                    pk = r[k]["peaks"]
                    if len(pk) >= 3:
                        lo, hi = trigger_cal(pk, r[k]["rest"])
                        if hi - lo >= 20:
                            self.profile[k] = [lo, hi]
                            self.report.append(
                                "%s: seus apertos iam de %d%% a %d%% (média %d%%) → agora %d%% já vale 100%%."
                                % (nome, pct(min(pk)), pct(max(pk)), pct(median(pk)), pct(hi)))
                            continue
                    self.report.append("%s: não medido (aperte pelo menos 3 vezes)." % nome)
                self._next_phase(t)
        else:
            if r["stage"] == "center":
                r["cs"].append((lx, ly, rx, ry))
                self.msg = "Solte os analógicos (não encoste neles)..."
                if left <= 0:
                    r["c"] = [median([c[k] for c in r["cs"]]) for k in range(4)]
                    r["stage"] = "rotate"
                    self.mode_end = t + 10
            else:
                c = r["c"]
                for key, x, y, cx, cy in (("lsamp", lx, ly, c[0], c[1]), ("rsamp", rx, ry, c[2], c[3])):
                    dx, dy = x - cx, y - cy
                    rad = math.hypot(dx, dy)
                    if rad > 6000:
                        r[key][sector_of(dx, dy)].append(rad)
                self.msg = "Gire os DOIS analógicos em círculo, até a borda, devagar... %ds" % secs
                if left <= 0:
                    for k, key, ci, nome in (("ls", "lsamp", 0, "esquerdo"), ("rs", "rsamp", 2, "direito")):
                        maxes = [robust_max(sm) for sm in r[key]]
                        cal = build_stick_cal(c[ci], c[ci + 1], maxes)
                        if cal:
                            self.profile[k] = cal
                            got = [m for m in maxes if m > 0]
                            self.report.append(
                                "Analógico %s: alcance de %d%% a %d%% → corrigido, agora chega a 100%% em todas as direções."
                                % (nome, pct(min(got), 32767), pct(max(got), 32767)))
                        else:
                            self.report.append("Analógico %s: não medido (gire em círculo completo até a borda)." % nome)
                    self._next_phase(t)


# -------------------------------------------------------------------- GUI
BG, PANEL, FG, GREEN, RED, DIM = "#1e1e24", "#2a2a33", "#f0f0f0", "#4cc38a", "#e5534b", "#8d8aa8"


class App:
    def __init__(self, root):
        self.root = root
        root.title("Calibrador de Controle V" + APP_VERSION)
        root.configure(bg=BG)
        root.resizable(False, False)
        hh_restore()  # limpa sobras caso o programa tenha fechado de forma inesperada
        self.engine = Engine()
        self.engine.start()
        self.infos = {}          # slot -> info (controles fisicos)
        self.phys = set()        # slots fisicos congelados enquanto a correcao esta ativa
        self.sel = tk.IntVar(value=-1)
        self.ticks = 0

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("raw.Horizontal.TProgressbar", troughcolor=PANEL, background=RED)
        style.configure("fix.Horizontal.TProgressbar", troughcolor=PANEL, background=GREEN)

        tk.Label(root, text="Calibrador de Controle  V" + APP_VERSION, bg=BG, fg=FG,
                 font=("Segoe UI", 16, "bold")).grid(row=0, column=0, columnspan=2, pady=(10, 0))

        left = tk.Frame(root, bg=BG)
        left.grid(row=1, column=0, sticky="n", padx=(14, 7), pady=8)
        right = tk.Frame(root, bg=BG)
        right.grid(row=1, column=1, sticky="n", padx=(7, 14), pady=8)

        # ---- esquerda: escolher controle
        tk.Label(left, text="1) Escolha o controle para corrigir", bg=BG, fg=FG,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        lst = tk.Frame(left, bg=PANEL)
        lst.pack(fill="x", pady=4)
        self.rows = []
        for i in range(4):
            rb = tk.Radiobutton(lst, variable=self.sel, value=i, text="Controle %d — vazio" % (i + 1),
                                bg=PANEL, fg=FG, selectcolor=BG, activebackground=PANEL, activeforeground=FG,
                                anchor="w", justify="left", wraplength=290, state="disabled",
                                command=lambda i=i: self.choose(i))
            bt = tk.Button(lst, text="Vibrar", width=7, state="disabled", command=lambda i=i: vibrate(i))
            rb.grid(row=i, column=0, sticky="w", padx=6, pady=3)
            bt.grid(row=i, column=1, padx=6)
            self.rows.append((rb, bt))
        tk.Label(left, text="Não sabe qual é qual? Clique em “Vibrar”.", bg=BG, fg=DIM,
                 font=("Segoe UI", 8)).pack(anchor="w")
        self.status = tk.Label(left, text="", bg=BG, fg=FG, font=("Segoe UI", 9), wraplength=380, justify="left")
        self.status.pack(anchor="w", pady=(6, 2))

        tk.Label(left, text="2) Calibre", bg=BG, fg=FG, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(6, 0))
        self.btn_all = tk.Button(left, text="CALIBRAR TUDO (automático)", font=("Segoe UI", 10, "bold"),
                                 command=lambda: self.start("all"))
        self.btn_all.pack(fill="x", pady=2)
        sm = tk.Frame(left, bg=BG)
        sm.pack(fill="x")
        self.btn_trig = tk.Button(sm, text="Só gatilhos", command=lambda: self.start("triggers"))
        self.btn_stick = tk.Button(sm, text="Só analógicos", command=lambda: self.start("sticks"))
        self.btn_trig.pack(side="left", expand=True, fill="x", padx=(0, 2))
        self.btn_stick.pack(side="left", expand=True, fill="x", padx=(2, 0))

        tk.Label(left, text="3) Ative e jogue", bg=BG, fg=FG, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(8, 0))
        self.btn_virt = tk.Button(left, text="ATIVAR controle corrigido nos jogos", bg=GREEN, fg="black",
                                  font=("Segoe UI", 10, "bold"), command=self.toggle_virtual)
        self.btn_virt.pack(fill="x", pady=2)
        self.hh_var = tk.BooleanVar(value=True)
        tk.Checkbutton(left, text="Esconder só o original deste controle (HidHide)", variable=self.hh_var,
                       bg=BG, fg=FG, selectcolor=PANEL, activebackground=BG, activeforeground=FG,
                       anchor="w").pack(fill="x")
        tk.Button(left, text="Restaurar padrão deste controle", command=self.reset).pack(fill="x", pady=(6, 2))
        tk.Button(left, text="Liberar controle original (se sumiu nos jogos)", command=self.release).pack(fill="x", pady=2)
        dz = tk.Frame(left, bg=BG)
        dz.pack(pady=(4, 0))
        tk.Label(dz, text="Zona morta:", bg=BG, fg=FG).pack(side="left")
        self.dz = tk.Scale(dz, from_=0, to=25, orient="horizontal", length=170, bg=BG, fg=FG,
                           highlightthickness=0, troughcolor=PANEL, command=self.set_dz)
        self.dz.set(5)
        self.dz.pack(side="left")
        self.dz.bind("<ButtonRelease-1>", lambda e: save_profile())

        # ---- direita: medidores
        tk.Label(right, text="vermelho = controle original   |   verde = corrigido", bg=BG, fg=DIM,
                 font=("Segoe UI", 9)).pack(pady=(0, 4))
        trig = tk.Frame(right, bg=PANEL)
        trig.pack(fill="x")
        self.bars, self.tlabels = {}, {}
        for idx, nome in enumerate(("LT", "RT")):
            tk.Label(trig, text=nome, bg=PANEL, fg=FG, width=4,
                     font=("Segoe UI", 11, "bold")).grid(row=idx * 2, column=0, rowspan=2, padx=6)
            b1 = ttk.Progressbar(trig, length=230, maximum=255, style="raw.Horizontal.TProgressbar")
            b2 = ttk.Progressbar(trig, length=230, maximum=255, style="fix.Horizontal.TProgressbar")
            b1.grid(row=idx * 2, column=1, padx=4, pady=(6, 1))
            b2.grid(row=idx * 2 + 1, column=1, padx=4, pady=(1, 6))
            lab = tk.Label(trig, text="0% → 0%", bg=PANEL, fg=FG, width=11, font=("Segoe UI", 10))
            lab.grid(row=idx * 2, column=2, rowspan=2, padx=6)
            self.bars[nome], self.tlabels[nome] = (b1, b2), lab
        sticks = tk.Frame(right, bg=BG)
        sticks.pack(pady=8)
        self.canv = []
        for nome in ("Analógico esquerdo", "Analógico direito"):
            f = tk.Frame(sticks, bg=BG)
            f.pack(side="left", padx=12)
            c = tk.Canvas(f, width=130, height=130, bg=PANEL, highlightthickness=0)
            c.pack()
            tk.Label(f, text=nome, bg=BG, fg=FG, font=("Segoe UI", 9)).pack()
            self.canv.append(c)
        self.msg = tk.Label(right, text="Escolha o controle e mexa nele para testar.", bg=BG, fg=GREEN,
                            font=("Segoe UI", 10, "bold"), wraplength=380, height=6, justify="left", anchor="nw")
        self.msg.pack(pady=4, fill="x")

        root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh_list()
        self.tick()

    # --- lista de controles
    def refresh_list(self):
        e = self.engine
        found = []
        for i in range(4):
            if e.virtual_on and i not in self.phys:
                continue  # este slot e o controle virtual criado por este app
            inf = controller_info(i)
            if inf:
                found.append(inf)
        with_ranks(found)
        self.infos = {inf["slot"]: inf for inf in found}
        for i, (rb, bt) in enumerate(self.rows):
            inf = self.infos.get(i)
            if inf:
                txt = describe(inf) + ("   ← escolhido" if self.sel.get() == i else "")
                rb.config(text=txt, state="normal")
                bt.config(state="normal")
            else:
                virt = e.virtual_on and i not in self.phys and read_slot(i) is not None
                rb.config(text="Controle %d — %s" % (i + 1, "virtual (criado por este app)" if virt else "vazio"),
                          state="disabled")
                bt.config(state="disabled")
        cur = self.sel.get()
        if (cur not in self.infos) and not e.virtual_on:
            if self.infos:
                last = STORE.get("_ultimo")
                pick = next((s for s, inf in self.infos.items() if profile_key(inf) == last), min(self.infos))
                self.choose(pick)
            else:
                self.sel.set(-1)
                e.select(None, default_profile(), None)

    def choose(self, slot):
        e = self.engine
        if e.virtual_on:
            messagebox.showinfo("Calibrador", "Desative a correção antes de trocar de controle.")
            self.sel.set(e.slot if e.slot is not None else -1)
            return
        inf = self.infos.get(slot)
        if not inf:
            return
        key = profile_key(inf)
        prof = get_profile(key)
        STORE["_ultimo"] = key
        self.sel.set(slot)
        e.select(slot, prof, (inf["vid"], inf["pid"], inf["rank"]))
        self.dz.set(int(prof.get("deadzone", 0.05) * 100))
        save_profile()
        e.msg = "Controle %d escolhido. Pode calibrar." % (slot + 1)
        for i, (rb, _bt) in enumerate(self.rows):
            if i in self.infos:
                rb.config(text=describe(self.infos[i]) + ("   ← escolhido" if i == slot else ""))

    # --- acoes
    def start(self, mode):
        if not self.engine.begin(mode):
            messagebox.showinfo("Calibrador", "Escolha um controle conectado e espere a calibração atual terminar.")

    def set_dz(self, v):
        self.engine.profile["deadzone"] = int(v) / 100.0

    def reset(self):
        if messagebox.askyesno("Restaurar padrão", "Voltar as configurações DESTE controle para o padrão?"):
            self.engine.reset_profile()
            self.dz.set(5)

    def release(self):
        e = self.engine
        if e.virtual_on:
            e.stop_virtual()
            self.btn_virt.config(text="ATIVAR controle corrigido nos jogos", bg=GREEN)
        had_file = os.path.exists(HIDDEN_PATH)
        hh_restore()
        if had_file and not os.path.exists(HIDDEN_PATH):
            e.msg = "Controle original liberado: os jogos já enxergam ele de novo."
        elif messagebox.askyesno("Liberar controles", "Isso desfaz TODOS os dispositivos escondidos no HidHide "
                                 "(inclusive os que você escondeu à mão). Continuar?"):
            ok = hh_release_all()
            e.msg = ("Tudo liberado no HidHide." if ok else
                     "Não consegui liberar sozinho. Abra o HidHide Configuration Client e desmarque o controle.")

    def toggle_virtual(self):
        e = self.engine
        if e.virtual_on:
            e.stop_virtual()
            self.btn_virt.config(text="ATIVAR controle corrigido nos jogos", bg=GREEN)
            e.msg = "Desativado. O controle original voltou para os jogos."
            return
        self.phys = set(self.infos)
        self.msg.config(text="Configurando... aguarde.")
        self.root.update_idletasks()
        try:
            ok, note = e.start_virtual(self.hh_var.get())
        except Exception as ex:
            messagebox.showerror("Erro", str(ex))
            return
        self.btn_virt.config(text="DESATIVAR (jogos voltam ao controle normal)", bg=RED)
        e.msg = note if note else "Controle corrigido ativo."
        if not ok:
            messagebox.showwarning("Atenção", note)

    # --- desenho
    def draw_stick(self, c, raw, fix):
        c.delete("all")
        c.create_oval(10, 10, 120, 120, outline="#666666")
        c.create_line(65, 10, 65, 120, fill="#444444")
        c.create_line(10, 65, 120, 65, fill="#444444")
        for (x, y), col, r in ((raw, RED, 6), (fix, GREEN, 4)):
            px, py = 65 + x / 32768.0 * 55, 65 - y / 32768.0 * 55
            c.create_oval(px - r, py - r, px + r, py + r, fill=col, outline="")

    def tick(self):
        e = self.engine
        raw, out = e.raw, e.out
        self.ticks += 1
        if self.ticks % 30 == 0:
            self.refresh_list()
        adm = "" if is_admin() else "  [sem admin]"
        if not self.infos:
            self.status.config(text="Nenhum controle detectado (conecte um controle Xbox/XInput)", fg=RED)
        elif e.slot is None:
            self.status.config(text="Escolha um controle na lista.", fg=FG)
        else:
            self.status.config(text="Corrigindo o Controle %d%s%s" % (
                e.slot + 1, "  —  ATIVO NOS JOGOS" if e.virtual_on else "", adm), fg=GREEN)
        if raw and out:
            for i, nome in enumerate(("LT", "RT")):
                b1, b2 = self.bars[nome]
                b1["value"], b2["value"] = raw[i], out[i]
                self.tlabels[nome].config(text="%d%% → %d%%" % (pct(raw[i]), pct(out[i])))
            self.draw_stick(self.canv[0], (raw[2], raw[3]), (out[2], out[3]))
            self.draw_stick(self.canv[1], (raw[4], raw[5]), (out[4], out[5]))
        if e.msg:
            self.msg.config(text=e.msg)
        busy = e.mode is not None
        for b in (self.btn_all, self.btn_trig, self.btn_stick):
            b.config(state="disabled" if busy else "normal")
        self.root.after(33, self.tick)

    def close(self):
        save_profile()
        self.engine.stop()
        self.root.destroy()


if __name__ == "__main__":
    ensure_admin()
    atexit.register(hh_restore)
    root = tk.Tk()
    App(root)
    root.mainloop()
