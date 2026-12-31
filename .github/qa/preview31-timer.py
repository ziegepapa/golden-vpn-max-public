#!/usr/bin/env python3
"""Extract exact candidate units without installing/enabling them on the runner."""
import pathlib
import sys
from unittest.mock import patch
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(sys.argv[1]).resolve()))
import installer
out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
def capture(name, text, start=True):
    assert name in ('golden-blocklists.service','golden-blocklists.timer')
    (out/name).write_text(text)
with patch.object(installer,'install_service',side_effect=capture):
    installer.install_blocklist_timer()
assert (out/'golden-blocklists.service').is_file() and (out/'golden-blocklists.timer').is_file()
print('Extracted exact candidate unit definitions without activating them.')
