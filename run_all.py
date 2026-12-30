#!/usr/bin/env python3
"""LUNAR GLOBAL DATA ENGINE — point d'entrée principal.

Délègue à lunar_global.orchestrator:main (section 16.2 de la mission).

Usage:
    python run_all.py plan
    python run_all.py check-sources
    python run_all.py collect --profile sample
    python run_all.py prepare
    python run_all.py validate
    python run_all.py package
    python run_all.py handoff
    python run_all.py report
    python run_all.py all --profile sample
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from lunar_global.orchestrator import main

if __name__ == "__main__":
    main()
