# Campus Notice Board on Minikube (CSC334 Assignment 4)

Abdullah (FA23-BSE-137), CSC334 Parallel and Distributed Computing (DevOps).

A small Node.js + Express web app that stores notices in PostgreSQL, packaged as a Docker
image and deployed on a single-node Minikube cluster.

| File | What it creates |
|------|-----------------|
| `k8s/00-namespace.yaml` | Namespace `noticeboard` |
| `k8s/01-config.yaml` | ConfigMap with the database settings and a Secret with the password |
| `k8s/02-db-pv.yaml` | PersistentVolume (1 GiB, hostPath on the Minikube node) |
| `k8s/03-db-pvc.yaml` | PersistentVolumeClaim used by PostgreSQL |
| `k8s/04-db-deployment.yaml` | PostgreSQL Deployment, 1 replica, data on the PVC |
| `k8s/05-db-service.yaml` | ClusterIP Service `postgres-service:5432` |
| `k8s/06-web-deployment.yaml` | Web Deployment, 3 replicas of `noticeboard-web:1.0` |
| `k8s/07-web-service.yaml` | NodePort Service on port 30080 that load-balances the web pods |
| `k8s/08-web-hpa.yaml` | HPA: 1 to 7 web replicas, 70% average memory utilization |

## Run it

```bash
minikube start --driver=docker --cpus=2 --memory=4096
minikube addons enable metrics-server
docker build -t noticeboard-web:1.0 .
minikube image load noticeboard-web:1.0
kubectl apply -f k8s/
kubectl get all -n noticeboard
minikube service web-service -n noticeboard --url

# HPA demo: each request makes one pod hold 40 MiB for 4 minutes
for i in $(seq 1 6); do curl -s -X POST "http://$(minikube ip):30080/api/load?mb=40&seconds=240"; echo; done
kubectl get hpa web-hpa -n noticeboard --watch
```
