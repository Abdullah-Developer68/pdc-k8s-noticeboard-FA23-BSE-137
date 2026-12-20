#!/bin/bash
# Installs kubectl and Minikube, clones the repository and starts the cluster.
set -euxo pipefail
mkdir -p ~/bin ~/ev
cd ~/bin
KVER=$(curl -fsSL https://dl.k8s.io/release/stable.txt)
curl -fsSLo kubectl "https://dl.k8s.io/release/$KVER/bin/linux/amd64/kubectl"
curl -fsSLo minikube https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
chmod +x kubectl minikube
grep -q 'HOME/bin' ~/.bashrc || echo 'export PATH=$HOME/bin:$PATH' >> ~/.bashrc
export PATH=$HOME/bin:$PATH
[ -d ~/pdc-k8s-noticeboard-FA23-BSE-137 ] || git clone https://github.com/Abdullah-Developer68/pdc-k8s-noticeboard-FA23-BSE-137.git ~/pdc-k8s-noticeboard-FA23-BSE-137
minikube start --driver=docker --cpus=2 --memory=4096
minikube addons enable metrics-server
kubectl version
minikube version
kubectl get nodes -o wide
