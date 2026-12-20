#!/bin/bash
set -uo pipefail
export PATH=$HOME/bin:$PATH
cd ~/pdc-k8s-noticeboard-FA23-BSE-137 && git pull -q
docker build -q -t noticeboard-web:1.0 . && minikube image load noticeboard-web:1.0
kubectl apply -f k8s/
kubectl -n noticeboard rollout status deploy/postgres --timeout=180s
kubectl -n noticeboard rollout status deploy/web --timeout=180s
kubectl get all,pv,pvc,hpa -n noticeboard
MIP=$(minikube ip)
curl -s -X POST -H 'Content-Type: application/json' -d '{"title":"test","body":"hello","category":"Exam"}' http://$MIP:30080/api/notices; echo
for i in 1 2 3 4 5 6; do curl -s http://$MIP:30080/api/info; echo; done
curl -s localhost:8080/health; echo
sleep 60
kubectl top pods -n noticeboard
kubectl get hpa -n noticeboard
