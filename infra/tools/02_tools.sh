#!/bin/bash
# Browser VS Code (openvscode-server) on port 3000 and a forwarder from port 8080
# to the web NodePort Service (minikube IP:30080). Both run as systemd services.
set -euo pipefail
cd ~
URL=$(curl -fsSL https://api.github.com/repos/gitpod-io/openvscode-server/releases/latest \
      | python3 -c 'import json,sys;print([a["browser_download_url"] for a in json.load(sys.stdin)["assets"] if a["name"].endswith("linux-x64.tar.gz")][0])')
echo "$URL"
rm -rf ~/openvscode && mkdir ~/openvscode
curl -fsSL "$URL" | tar -xz -C ~/openvscode --strip-components=1
[ -s ~/.vscode-token ] || (openssl rand -hex 16 > ~/.vscode-token && chmod 600 ~/.vscode-token)
mkdir -p ~/.openvscode-server/data/Machine ~/.openvscode-server/data/User
cat > ~/.openvscode-server/data/Machine/settings.json <<'J'
{
  "workbench.colorTheme": "Default Dark Modern",
  "workbench.startupEditor": "none",
  "workbench.tips.enabled": false,
  "security.workspace.trust.enabled": false,
  "editor.fontSize": 15,
  "editor.minimap.enabled": false,
  "terminal.integrated.fontSize": 14,
  "terminal.integrated.defaultProfile.linux": "bash",
  "window.commandCenter": false,
  "chat.disableAIFeatures": true,
  "update.mode": "none",
  "extensions.ignoreRecommendations": true,
  "git.openRepositoryInParentFolders": "never"
}
J
cp ~/.openvscode-server/data/Machine/settings.json ~/.openvscode-server/data/User/settings.json
MIP=$(~/bin/minikube ip)
sudo tee /etc/systemd/system/openvscode.service >/dev/null <<U
[Unit]
Description=Browser VS Code for the PDC-A4 assignment
After=network.target
[Service]
User=ec2-user
WorkingDirectory=/home/ec2-user
Environment=PATH=/home/ec2-user/bin:/usr/local/bin:/usr/bin
ExecStart=/bin/bash -c 'exec /home/ec2-user/openvscode/bin/openvscode-server --host 0.0.0.0 --port 3000 --connection-token "\$(cat /home/ec2-user/.vscode-token)" --server-data-dir /home/ec2-user/.openvscode-server'
Restart=always
[Install]
WantedBy=multi-user.target
U
sudo tee /etc/systemd/system/noticeboard-forward.service >/dev/null <<U
[Unit]
Description=Forward port 8080 to the web-service NodePort inside Minikube
After=docker.service
[Service]
ExecStart=/usr/bin/socat TCP-LISTEN:8080,fork,reuseaddr TCP:$MIP:30080
Restart=always
[Install]
WantedBy=multi-user.target
U
sudo systemctl daemon-reload
sudo systemctl enable --now openvscode noticeboard-forward
sleep 3
systemctl is-active openvscode noticeboard-forward
docker pull -q mcr.microsoft.com/playwright/python:v1.57.0-noble
