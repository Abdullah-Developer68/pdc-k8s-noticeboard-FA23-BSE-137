#!/bin/bash
# Removes everything from the trial run so the recorded run starts from a clean cluster.
set -uo pipefail
export PATH=$HOME/bin:$PATH
kubectl delete namespace noticeboard --wait=true
kubectl delete pv postgres-pv --wait=true
minikube ssh -- sudo rm -rf /data/noticeboard-postgres
minikube image rm noticeboard-web:1.0 docker.io/library/noticeboard-web:1.0 2>/dev/null
docker rmi -f noticeboard-web:1.0; docker builder prune -af >/dev/null
cd ~/pdc-k8s-noticeboard-FA23-BSE-137 && git pull -q && git log --oneline | head -3
grep -q 'pdc-a4' ~/.bashrc || cat >> ~/.bashrc <<'B'
export PS1='\[\e[1;32m\]ec2-user@pdc-a4\[\e[0m\]:\[\e[1;34m\]\w\[\e[0m\]\$ '
source <(kubectl completion bash)
B
python3 - <<'P'
import json, pathlib
for p in ["~/.openvscode-server/data/Machine/settings.json", "~/.openvscode-server/data/User/settings.json"]:
    p = pathlib.Path(p).expanduser(); s = json.loads(p.read_text())
    s.update({"terminal.integrated.gpuAcceleration": "off", "terminal.integrated.fontSize": 13,
              "terminal.integrated.enablePersistentSessions": False, "workbench.layoutControl.enabled": False,
              "terminal.integrated.tabs.enabled": False, "editor.fontSize": 14, "workbench.editor.enablePreview": False,
              "files.exclude": {"**/.git": True}, "terminal.integrated.cursorBlinking": False})
    p.write_text(json.dumps(s, indent=2))
P
sudo systemctl restart openvscode
kubectl get ns; kubectl get pv; minikube image ls | grep -c noticeboard
