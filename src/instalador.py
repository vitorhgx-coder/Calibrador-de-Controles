# -*- coding: utf-8 -*-
"""
Instalador / Desinstalador - Calibrador de Controle V1.1.1

- Copia o programa para C:\\Program Files\\Calibrador de Controle
- Cria atalho na Area de Trabalho e no Menu Iniciar
- Instala os drivers necessarios (ViGEmBus e HidHide) se faltarem
- Registra o desinstalador em Configuracoes > Aplicativos
Rodando com --uninstall, remove tudo.
"""
import ctypes
import glob
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import winreg
except ImportError:  # fora do Windows
    winreg = None

APP_NAME = "Calibrador de Controle"
APP_VERSION = "1.1.1"
EXE_NAME = "CalibradorControle.exe"
UNINSTALL_NAME = "Desinstalar.exe"
REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\CalibradorControle"
INSTALL_DIR = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), APP_NAME)
USER_DATA = os.path.join(os.environ.get("APPDATA", ""), "CalibradorControle")
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
HH_CLI = [r"C:\Program Files\Nefarius Software Solutions\HidHide\x64\HidHideCLI.exe",
          r"C:\Program Files\Nefarius Software Solutions\HidHide\HidHideCLI.exe"]
OK_CODES = (0, 3010, 1641)  # 3010/1641 = instalou, precisa reiniciar

BG, PANEL, FG, GREEN, RED = "#1e1e24", "#2a2a33", "#f0f0f0", "#4cc38a", "#e5534b"


# ------------------------------------------------------------- utilidades
def ensure_admin():
    if not hasattr(ctypes, "windll"):
        return
    try:
        if ctypes.windll.shell32.IsUserAnAdmin():
            return
    except Exception:
        return
    args = sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable,
                                        " ".join('"%s"' % a for a in args), None, 1)
    sys.exit(0)


def payload(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "payload", *parts)


def run(cmd, timeout=120):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN)
    except Exception as ex:
        class R:  # resultado falso em caso de erro
            returncode, stdout, stderr = -1, "", str(ex)
        return R()


def q(s):
    return s.replace("'", "''")


def make_shortcut(folder, name, target, args, workdir, icon, desc):
    ps = ("$ws=New-Object -ComObject WScript.Shell;"
          "$d=[Environment]::GetFolderPath('%s');"
          "$l=$ws.CreateShortcut((Join-Path $d '%s.lnk'));"
          "$l.TargetPath='%s';$l.Arguments='%s';$l.WorkingDirectory='%s';"
          "$l.IconLocation='%s,0';$l.Description='%s';$l.Save()") % (
        folder, q(name), q(target), q(args), q(workdir), q(icon), q(desc))
    return run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps]).returncode == 0


def remove_shortcuts():
    ps = ("foreach($f in 'Desktop','CommonDesktopDirectory','Programs','CommonPrograms'){"
          "$d=[Environment]::GetFolderPath($f);"
          "foreach($n in '%s.lnk','Desinstalar %s.lnk'){"
          "$p=Join-Path $d $n; if(Test-Path $p){Remove-Item $p -Force}}}") % (APP_NAME, APP_NAME)
    run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps])


def service_exists(name):
    return run(["sc", "query", name]).returncode == 0


def vigem_installed():
    return service_exists("ViGEmBus") or os.path.exists(r"C:\Windows\System32\drivers\ViGEmBus.sys")


def hidhide_installed():
    return service_exists("HidHide") or any(os.path.exists(p) for p in HH_CLI)


def download_latest(repo, prefix, dest_dir, log=print):
    """Baixa o instalador .exe da ultima versao no GitHub. Retorna o caminho ou None."""
    try:
        req = urllib.request.Request("https://api.github.com/repos/%s/releases/latest" % repo,
                                     headers={"User-Agent": "CalibradorControle"})
        data = json.load(urllib.request.urlopen(req, timeout=30))
        for a in data.get("assets", []):
            n = a.get("name", "")
            if n.lower().startswith(prefix.lower()) and n.lower().endswith(".exe"):
                os.makedirs(dest_dir, exist_ok=True)
                dest = os.path.join(dest_dir, n)
                log("Baixando %s ..." % n)
                req2 = urllib.request.Request(a["browser_download_url"], headers={"User-Agent": "CalibradorControle"})
                with urllib.request.urlopen(req2, timeout=120) as r, open(dest, "wb") as f:
                    shutil.copyfileobj(r, f)
                return dest
    except Exception as ex:
        log("Não consegui baixar (%s)." % ex)
    return None


def ensure_driver(label, installed_fn, prefix, repo, winget_id, log):
    """Retorna True se instalou agora (pede reinicio), False se ja existia ou falhou."""
    if installed_fn():
        log("%s: já instalado." % label)
        return False
    log("%s: instalando..." % label)
    found = glob.glob(payload("drivers", prefix + "*.exe"))
    path = found[0] if found else download_latest(repo, prefix, os.path.join(tempfile.gettempdir(), "calib_drv"), log)
    ok = False
    if path:
        rc = run([path, "/exenoui", "/qn", "/norestart"], timeout=600).returncode
        ok = rc in OK_CODES and installed_fn()
    if not ok and shutil.which("winget"):
        log("%s: tentando pelo winget..." % label)
        run(["winget", "install", "--id", winget_id, "-e", "--silent",
             "--accept-package-agreements", "--accept-source-agreements"], timeout=900)
        ok = installed_fn()
    if not ok and path:
        log("%s: abrindo o instalador normal — clique em Avançar/Instalar." % label)
        try:
            subprocess.run([path], timeout=900)
        except Exception:
            pass
        ok = installed_fn()
    log("%s: %s" % (label, "instalado ✔" if ok else "NÃO foi possível instalar (veja o README)"))
    return ok


def restore_hidden(log=print):
    """Desfaz o 'esconder controle' do HidHide, se o app tiver deixado algo escondido."""
    f = os.path.join(USER_DATA, "escondidos.json")
    if not os.path.exists(f):
        return
    cli = next((p for p in HH_CLI if os.path.exists(p)), None)
    try:
        paths = json.load(open(f, encoding="utf-8"))
        if cli:
            for p in paths:
                run([cli, "--dev-unhide", p])
            rest = (run([cli, "--dev-list"]).stdout or "").strip().strip("[]").strip()
            if not rest:  # so desliga o HidHide se nao sobrou nenhum outro dispositivo escondido
                run([cli, "--cloak-off"])
        os.remove(f)
        log("Controle original liberado novamente.")
    except Exception:
        pass


# ---------------------------------------------------------------- instalar
def do_install(opts, log):
    if not getattr(sys, "frozen", False):
        raise RuntimeError("Rode o Instalador_CalibradorControle_V1.1.1.exe gerado pelo CRIAR_INSTALADOR.bat.")
    log("Fechando o programa, se estiver aberto...")
    run(["taskkill", "/f", "/im", EXE_NAME])
    time.sleep(1)

    log("Criando a pasta %s" % INSTALL_DIR)
    os.makedirs(INSTALL_DIR, exist_ok=True)
    exe = os.path.join(INSTALL_DIR, EXE_NAME)
    unins = os.path.join(INSTALL_DIR, UNINSTALL_NAME)
    shutil.copy2(payload(EXE_NAME), exe)
    shutil.copy2(sys.executable, unins)
    log("Programa copiado ✔")

    if opts["desktop"]:
        ok = make_shortcut("Desktop", APP_NAME, exe, "", INSTALL_DIR, exe, "Calibrador de Controle V" + APP_VERSION)
        log("Atalho na Área de Trabalho %s" % ("✔" if ok else "(falhou)"))
    make_shortcut("Programs", APP_NAME, exe, "", INSTALL_DIR, exe, "Calibrador de Controle V" + APP_VERSION)
    make_shortcut("Programs", "Desinstalar " + APP_NAME, unins, "--uninstall", INSTALL_DIR, unins, "Desinstalar")
    log("Atalhos do Menu Iniciar ✔")

    if winreg:
        try:
            size_kb = int(os.path.getsize(exe) / 1024)
            with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, REG_KEY, 0,
                                    winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY) as k:
                for name, val in (("DisplayName", APP_NAME), ("DisplayVersion", APP_VERSION),
                                  ("Publisher", "Calibrador de Controle"), ("InstallLocation", INSTALL_DIR),
                                  ("DisplayIcon", exe),
                                  ("UninstallString", '"%s" --uninstall' % unins)):
                    winreg.SetValueEx(k, name, 0, winreg.REG_SZ, val)
                for name, val in (("NoModify", 1), ("NoRepair", 1), ("EstimatedSize", size_kb)):
                    winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, val)
            log("Registrado em Configurações > Aplicativos ✔")
        except Exception as ex:
            log("Aviso: não consegui registrar o desinstalador (%s)" % ex)

    reboot = False
    if opts["drivers"]:
        log("Verificando drivers necessários...")
        a = ensure_driver("ViGEmBus (controle virtual)", vigem_installed, "ViGEmBus",
                          "nefarius/ViGEmBus", "ViGEm.ViGEmBus", log)
        b = ensure_driver("HidHide (esconde o controle original)", hidhide_installed, "HidHide",
                          "nefarius/HidHide", "Nefarius.HidHide", log)
        reboot = a or b
    return exe, reboot


# -------------------------------------------------------------- desinstalar
def do_uninstall(delete_data, log):
    log("Fechando o programa...")
    run(["taskkill", "/f", "/im", EXE_NAME])
    time.sleep(1)
    restore_hidden(log)
    remove_shortcuts()
    log("Atalhos removidos ✔")
    if winreg:
        try:
            winreg.DeleteKeyEx(winreg.HKEY_LOCAL_MACHINE, REG_KEY, winreg.KEY_WOW64_64KEY)
        except Exception:
            pass
    if delete_data:
        shutil.rmtree(USER_DATA, ignore_errors=True)
        log("Configurações apagadas ✔")
    # a pasta (e este proprio .exe) sao apagados logo depois que o desinstalador fechar
    subprocess.Popen('cmd /c ping 127.0.0.1 -n 3 >nul & rmdir /s /q "%s"' % INSTALL_DIR,
                     shell=True, creationflags=NOWIN | 0x00000008)
    log("Arquivos removidos ✔")


# ---------------------------------------------------------------------- GUI
class Window:
    def __init__(self, uninstall=False):
        self.uninstall = uninstall
        self.q = queue.Queue()
        self.exe = None
        r = self.root = tk.Tk()
        r.title("%s %s V%s" % ("Desinstalar" if uninstall else "Instalar", APP_NAME, APP_VERSION))
        r.configure(bg=BG)
        r.resizable(False, False)
        tk.Label(r, text=APP_NAME, bg=BG, fg=FG, font=("Segoe UI", 18, "bold")).pack(pady=(16, 0))
        tk.Label(r, text="Versão %s" % APP_VERSION, bg=BG, fg="#aaaaaa").pack()
        txt = ("Será removido do seu computador." if uninstall else
               "Instala em:\n%s" % INSTALL_DIR)
        tk.Label(r, text=txt, bg=BG, fg=FG, font=("Segoe UI", 9), justify="center").pack(pady=8)

        self.v_desktop = tk.BooleanVar(value=True)
        self.v_drivers = tk.BooleanVar(value=True)
        self.v_data = tk.BooleanVar(value=False)
        opts = tk.Frame(r, bg=BG)
        opts.pack()
        cfg = dict(bg=BG, fg=FG, selectcolor=PANEL, activebackground=BG, activeforeground=FG, anchor="w")
        if uninstall:
            tk.Checkbutton(opts, text="Apagar também minhas calibrações salvas", variable=self.v_data, **cfg).pack(fill="x")
        else:
            tk.Checkbutton(opts, text="Criar atalho na Área de Trabalho", variable=self.v_desktop, **cfg).pack(fill="x")
            tk.Checkbutton(opts, text="Instalar drivers necessários (ViGEmBus e HidHide), se faltarem",
                           variable=self.v_drivers, **cfg).pack(fill="x")

        self.log_box = tk.Text(r, width=62, height=11, bg=PANEL, fg=FG, relief="flat", state="disabled",
                               font=("Consolas", 9))
        self.log_box.pack(padx=16, pady=10)
        self.bar = ttk.Progressbar(r, mode="indeterminate", length=420)
        self.bar.pack(pady=(0, 8))
        bf = tk.Frame(r, bg=BG)
        bf.pack(pady=(0, 14))
        self.btn_go = tk.Button(bf, text="Desinstalar" if uninstall else "Instalar", width=16,
                                bg=RED if uninstall else GREEN, fg="black", font=("Segoe UI", 10, "bold"),
                                command=self.start)
        self.btn_go.pack(side="left", padx=4)
        self.btn_open = tk.Button(bf, text="Abrir agora", width=14, command=self.open_app, state="disabled")
        if not uninstall:
            self.btn_open.pack(side="left", padx=4)
        tk.Button(bf, text="Fechar", width=10, command=r.destroy).pack(side="left", padx=4)
        r.after(100, self.poll)

    def log(self, msg):
        self.q.put(("log", msg))

    def poll(self):
        try:
            while True:
                kind, val = self.q.get_nowait()
                if kind == "log":
                    self.log_box.config(state="normal")
                    self.log_box.insert("end", val + "\n")
                    self.log_box.see("end")
                    self.log_box.config(state="disabled")
                elif kind == "done":
                    self.bar.stop()
                    self.btn_go.config(state="disabled")
                    if self.exe:
                        self.btn_open.config(state="normal")
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def start(self):
        self.btn_go.config(state="disabled")
        self.bar.start(12)
        threading.Thread(target=self.work, daemon=True).start()

    def work(self):
        try:
            if self.uninstall:
                do_uninstall(self.v_data.get(), self.log)
                self.log("\nPronto! O programa foi desinstalado.")
                self.log("(Os drivers ViGEmBus e HidHide foram mantidos; remova em Aplicativos se quiser.)")
            else:
                opts = {"desktop": self.v_desktop.get(), "drivers": self.v_drivers.get()}
                self.exe, reboot = do_install(opts, self.log)
                self.log("\nInstalação concluída! Use o atalho \"%s\"." % APP_NAME)
                if reboot:
                    self.log("IMPORTANTE: REINICIE O PC antes de usar (drivers novos instalados).")
        except Exception as ex:
            self.log("\nERRO: %s" % ex)
            self.exe = None
        self.q.put(("done", None))

    def open_app(self):
        if self.exe and os.path.exists(self.exe):
            subprocess.Popen([self.exe], cwd=INSTALL_DIR)


if __name__ == "__main__":
    ensure_admin()
    uninstall = "--uninstall" in sys.argv
    if uninstall and not messagebox.askyesno("Desinstalar", "Remover o %s deste computador?" % APP_NAME):
        sys.exit(0)
    w = Window(uninstall)
    w.root.mainloop()
