# -*- coding: utf-8 -*-
"""Baixa os instaladores dos drivers para embutir dentro do instalador final (funciona offline depois)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from instalador import download_latest  # noqa: E402

dest = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "payload", "drivers")
os.makedirs(dest, exist_ok=True)
for repo, prefix in (("nefarius/ViGEmBus", "ViGEmBus"), ("nefarius/HidHide", "HidHide")):
    p = download_latest(repo, prefix, dest, print)
    print(("OK: " + os.path.basename(p)) if p else ("AVISO: nao baixei %s (o instalador tentara baixar na hora)." % prefix))
