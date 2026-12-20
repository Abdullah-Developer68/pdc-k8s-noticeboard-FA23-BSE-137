# Campus Notice Board on Minikube (CSC334 Assignment 4)

Abdullah (FA23-BSE-137), CSC334 Parallel and Distributed Computing (DevOps).

A small Node.js + Express web app ("Campus Notice Board") that stores notices in PostgreSQL, packaged as a Docker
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

## How this was run for the report

To keep the personal laptop untouched, the cluster ran on a temporary EC2 machine
(`infra/pdc-a4-minikube.yaml`, CloudFormation stack `pdc-a4-minikube`, us-east-1). There is no SSH:
commands go through SSM Run Command (`infra/tools/ssmrun.sh`).

- VS Code ran in the browser (openvscode-server) on that machine, with this folder open.
- `infra/tools/vsdrive.py` drove that VS Code headlessly with Playwright: it typed every command into the
  integrated terminal and took the screenshots in `screenshots/`.
- `report/build_report.py` builds the Word report from the COMSATS template.

| Script | What it does |
|--------|--------------|
| `infra/tools/01_setup.sh` | Install kubectl and Minikube, clone the repo, start the cluster, enable metrics-server |
| `infra/tools/02_tools.sh` | Install the browser VS Code and the port 8080 forwarder to the NodePort |
| `infra/tools/phase.sh <steps>` | Run one screenshot phase from `infra/tools/steps/` and download the screenshots |

## Report

`report/build_report.py` builds `Abdullah_FA23-BSE-137_PDC_Assignment4.docx` (saved one folder up) from the
COMSATS template, using the cropped screenshots in `report/img/` and the architecture diagram
(`report/architecture.dot`, rendered with Graphviz).

## Before the viva

The EC2 machine is stopped to save credits. To bring the demo back:

```bash
aws ec2 start-instances --profile Abdullah --region us-east-1 --instance-ids i-06e95968f7cfabe40
# then, on the machine (SSM): minikube does not start by itself after a reboot
minikube start && kubectl get all -n noticeboard
```

The public IP changes after a stop/start (no Elastic IP); the security group only allows the IP it was created
for. When the course is over, delete everything with
`aws cloudformation delete-stack --stack-name pdc-a4-minikube` (empty the `pdc-a4-evidence-*` bucket first).
