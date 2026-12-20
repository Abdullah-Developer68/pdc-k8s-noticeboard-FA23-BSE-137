#!/bin/bash
set -uo pipefail
export PATH=$HOME/bin:$PATH
cd ~/pdc-k8s-noticeboard-FA23-BSE-137 && git pull -q
docker build -q -t noticeboard-web:1.0 . && minikube image load --overwrite=true noticeboard-web:1.0
kubectl -n noticeboard rollout restart deploy/web; kubectl -n noticeboard rollout status deploy/web --timeout=180s
kubectl -n noticeboard exec deploy/web -- ps -o args | head -3
kubectl apply -f load-generator.yaml
for t in $(seq 1 12); do sleep 20; date +%T; kubectl get hpa -n noticeboard --no-headers; kubectl top pods -n noticeboard --no-headers -l app=web | awk '{printf "%s ", $3}'; echo; done
kubectl delete pod load-generator -n noticeboard
for t in $(seq 1 14); do sleep 20; date +%T; kubectl get hpa -n noticeboard --no-headers; kubectl top pods -n noticeboard --no-headers -l app=web | awk '{printf "%s ", $3}'; echo; done
