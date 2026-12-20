#!/bin/bash
cd ~/pdc-k8s-noticeboard-FA23-BSE-137 && git pull -q && git log --oneline | head -1
python3 - <<'P'
import json, pathlib
for p in ["~/.openvscode-server/data/Machine/settings.json", "~/.openvscode-server/data/User/settings.json"]:
    p = pathlib.Path(p).expanduser(); s = json.loads(p.read_text())
    s.update({"terminal.integrated.suggest.enabled": False, "terminal.integrated.shellIntegration.enabled": False,
              "workbench.panel.opensMaximized": "never"})
    p.write_text(json.dumps(s, indent=2))
P
