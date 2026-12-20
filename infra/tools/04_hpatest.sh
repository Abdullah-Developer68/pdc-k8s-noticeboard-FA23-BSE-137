#!/bin/bash
set -uo pipefail
export PATH=$HOME/bin:$PATH
cd ~/pdc-k8s-noticeboard-FA23-BSE-137 && git pull -q
kubectl apply -f k8s/06-web-deployment.yaml
kubectl -n noticeboard rollout status deploy/web --timeout=180s
sleep 45; kubectl get hpa -n noticeboard
MIP=$(minikube ip)
for i in $(seq 1 6); do curl -s -X POST "http://$MIP:30080/api/load?mb=40&seconds=240"; echo; done
for t in 1 2 3 4 5 6 7 8; do sleep 20; date +%T; kubectl get hpa -n noticeboard --no-headers; kubectl top pods -n noticeboard --no-headers -l app=web | tr '\n' ' '; echo; done
