"""Builds the Assignment 4 report from the COMSATS template.

Usage: python build_report.py TEMPLATE.docx OUT.docx
"""
import pathlib
import sys

from docxkit import Report

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
IMG = HERE / 'img'


def src(rel):
    return (REPO / rel).read_text()


def img(name):
    return str(IMG / f'{name}.png')


def build(template, out):
    r = Report(template)

    # ------------------------------------------------------------------ cover page
    r.replace_text('[Course Name (Course Code)]', 'Parallel and Distributed Computing (CSC334)')
    r.replace_text('[Assignment #N / Lab Report]', 'Assignment 4')
    r.replace_text('[Topic or Title of the Work]', 'Deploying a Web Application on Kubernetes (Minikube)')
    r.replace_text('[Assignment #N]', 'Assignment 4 (Part-I, CLO5)')
    r.replace_text('[Topic]', 'Deployments, Services, PV/PVC and Horizontal Pod Autoscaler')
    r.set_cell_lines('Submitted By', ['Abdullah (FA23-BSE-137)'])
    r.replace_text('[Instructor Name]', 'Dr. Muhammad Imran')
    for tbl in r.doc.tables:  # no submission date on the cover
        for row in tbl.rows:
            if row.cells[0].text.strip() == 'Submission Date':
                row._tr.getparent().remove(row._tr)
    r.replace_text('[Course Code] Assignment #N', 'CSC334 Assignment 4')
    r.strip_sample_content(9)

    r.doc_title('Campus Notice Board on Minikube')
    r.toc_placeholder()

    # ------------------------------------------------------------------ 1. Introduction
    r.h(1, '1. Introduction', page_break=True)
    r.p('Kubernetes is an open-source container orchestration platform that automates the deployment, '
        'scaling and load balancing of containerised applications. In this assignment I deployed a small '
        'database-backed web application, the **Campus Notice Board**, on **Minikube**, a single-node '
        'Kubernetes cluster. The web server is packaged as a Docker image, the database keeps its data on a '
        'Persistent Volume, and a Horizontal Pod Autoscaler (HPA) changes the number of web replicas '
        'between 1 and 7 based on memory utilization.')
    r.p('Every command shown in the screenshots was typed into the integrated terminal of VS Code and really '
        'ran on the cluster. The report follows the work in the order it was done, from setting up the '
        'cluster to watching the autoscaler scale the web server up and down.')

    r.h(2, '1.1 Objectives')
    r.table(['Learning outcome', 'Where it is covered', 'Marks'], [
        ['Write YAML manifests for Deployments and Services that handle incoming traffic',
         'Sections 5.4 to 5.7, 6 and 7', '4'],
        ['Write a YAML manifest that attaches a persistent volume to the database server',
         'Sections 5.2, 5.3, 6.2 and 8', '2'],
        ['Write a YAML manifest for an HPA that scales replicas on memory utilization',
         'Sections 5.8 and 9', '4'],
    ], [5, 3, 1], caption='Assignment outcomes and where each one is covered')

    r.h(2, '1.2 Working Environment')
    r.p('To keep my own laptop untouched, the whole assignment ran on a separate, temporary virtual machine '
        'on AWS (EC2) created from a CloudFormation template. It has no SSH access; I managed it through AWS '
        'Systems Manager. VS Code ran as a browser-based server (openvscode-server) on the same machine, '
        'with the project folder open, so editing the files and running `kubectl` both happened in VS Code.')
    r.table(['Component', 'Version / detail'], [
        ['Host machine', 'AWS EC2 m7i-flex.large (2 vCPU, 8 GB RAM), Amazon Linux 2023, Docker'],
        ['Minikube', 'v1.39.0, docker driver, 2 CPUs and 4 GB memory for the node'],
        ['Kubernetes', 'Server v1.37.0, kubectl client v1.38.0, container runtime containerd 2.3.4'],
        ['Add-ons', 'metrics-server (needed by the HPA), storage-provisioner, default-storageclass'],
        ['Web server', 'Node.js 22 (Alpine), Express 5, node-postgres (pg) 8'],
        ['Database server', 'PostgreSQL 16 (postgres:16-alpine)'],
        ['Editor', 'VS Code (openvscode-server 1.109.5) in the browser'],
        ['Source code', 'github.com/Abdullah-Developer68/pdc-k8s-noticeboard-FA23-BSE-137'],
    ], [2, 6], caption='Tools and versions used', bold_first=True)

    # ------------------------------------------------------------------ 2. Application
    r.h(1, '2. The Application', page_break=True)
    r.h(2, '2.1 Overview')
    r.p('The Campus Notice Board is a simple web application where students and staff post notices such as '
        'exam schedules, holidays and events. Notices are stored in a PostgreSQL table. The main features are:')
    r.bullets([
        '**Post, list and delete notices** from a single web page (title, category and details).',
        '**Pod name on every response:** the header shows which pod served the page, and each notice records '
        'the pod that saved it. This makes the load balancing done by the Service visible.',
        '**Health endpoint** (`/health`) used by the readiness and liveness probes. It also checks the '
        'database connection.',
        '**Memory load endpoint** (`/api/load`) used only for the HPA demonstration. The pod that receives the '
        'request holds a given amount of memory for a given number of seconds and then releases it.',
    ])
    r.h(2, '2.2 Architecture')
    r.p('Figure 1 shows how the parts fit together. Users reach the web pods through the `web-service` '
        'NodePort Service, which spreads the requests across all ready pods. The web pods reach PostgreSQL '
        'through the internal `postgres-service` ClusterIP Service. PostgreSQL stores its files on the '
        '`postgres-pvc` claim, which is bound to the `postgres-pv` volume on the Minikube node. The HPA '
        'watches the memory use of the web pods and changes the replica count of the `web` Deployment.')
    r.figure(str(HERE / 'architecture.png'), 'Architecture of the deployment')
    r.h(2, '2.3 REST API')
    r.table(['Method', 'Path', 'Purpose'], [
        ['GET', '/', 'Web page (HTML, CSS and JavaScript from the public folder)'],
        ['GET', '/api/notices', 'List all notices and the pod that answered'],
        ['POST', '/api/notices', 'Save a new notice (title, body, category)'],
        ['DELETE', '/api/notices/:id', 'Delete a notice'],
        ['GET', '/api/info', 'Pod name, pod IP, node and memory use of the pod that answered'],
        ['POST', '/api/load?mb=&seconds=', 'Hold memory for the HPA test (limited to 200 MiB, 900 s)'],
        ['GET', '/health', 'Health check used by the probes, includes a database query'],
    ], [1.2, 2.6, 5], caption='Endpoints of the web server')
    r.h(2, '2.4 Source Code')
    r.p('The server is in `src/server.js` and the database code in `src/db.js`. The database settings '
        '(`PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`) are read from environment variables, which '
        'Kubernetes fills in from a ConfigMap and a Secret. Because the database pod may start after the web '
        'pods, `db.init()` retries the connection up to 30 times before giving up. The complete source is in '
        'Appendix A.')
    r.figure(img('c02_server_js'), 'src/server.js open in VS Code')
    r.figure(img('c03_db_js'), 'src/db.js: connection pool (with the error handler added in Section 8.1), table creation with retries, and queries')

    # ------------------------------------------------------------------ 3. Minikube
    r.h(1, '3. Setting Up the Minikube Cluster', page_break=True)
    r.p('The EC2 machine was created with the CloudFormation template `infra/pdc-a4-minikube.yaml`. It '
        'installs Docker, git, socat and conntrack and opens only two ports, and only to my own IP address. '
        'Then I followed these steps on the machine:')
    r.steps([
        'Downloaded the latest stable `kubectl` and `minikube` binaries into `~/bin` and added that folder to `PATH`.',
        'Cloned the project repository from GitHub into the home folder.',
        'Started a single-node cluster with the docker driver: `minikube start --driver=docker --cpus=2 --memory=4096`.',
        'Enabled the metrics-server add-on, which the HPA needs to read pod memory: `minikube addons enable metrics-server`.',
        'Checked the versions, the cluster status, the node and the add-ons (figure below).',
    ])
    r.code('mkdir -p ~/bin && cd ~/bin\n'
           'curl -fsSLo kubectl "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"\n'
           'curl -fsSLo minikube https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64\n'
           "chmod +x kubectl minikube && echo 'export PATH=$HOME/bin:$PATH' >> ~/.bashrc\n"
           'git clone https://github.com/Abdullah-Developer68/pdc-k8s-noticeboard-FA23-BSE-137.git ~/pdc-k8s-noticeboard-FA23-BSE-137\n'
           'minikube start --driver=docker --cpus=2 --memory=4096\n'
           'minikube addons enable metrics-server', title='Cluster setup commands')
    r.figure(img('t01_cluster'), 'minikube and kubectl versions, cluster status, the node and the enabled add-ons')
    r.p('The node is `Ready`, its internal IP is `192.168.49.2` (the Minikube IP used later to reach the '
        'NodePort Service), and `metrics-server` is enabled.')

    # ------------------------------------------------------------------ 4. Docker image
    r.h(1, '4. Packaging the Application as a Docker Image', page_break=True)
    r.p('The web server is packaged with the Dockerfile below. It starts from the small `node:22-alpine` '
        'image, installs only the production dependencies (copied before the source so this layer is cached), '
        'copies the code and runs as the unprivileged `node` user. The `--expose-gc` flag lets the load '
        'endpoint return memory to the operating system as soon as it is released, which makes the HPA '
        'scale-down visible sooner.')
    r.code(src('Dockerfile'), title='Dockerfile')
    r.figure(img('c01_dockerfile'), 'The Dockerfile in VS Code')
    r.p('Minikube in this version uses containerd as its container runtime, so it does not see images in the '
        'host\'s Docker. The image is therefore built with Docker and then copied into the cluster with '
        '`minikube image load`. The web Deployment uses `imagePullPolicy: IfNotPresent`, so Kubernetes uses '
        'this loaded image instead of trying to download it from a registry.')
    r.steps([
        'Built the image: `docker build -t noticeboard-web:1.0 .` (first figure below).',
        'Checked the image in Docker: `docker images noticeboard-web`.',
        'Loaded it into the Minikube node: `minikube image load noticeboard-web:1.0`.',
        'Confirmed that the node has it: `minikube image ls | grep noticeboard` (second figure below).',
    ])
    r.figure(img('t02_docker_build'), 'docker build output: the six Dockerfile steps and the tagged image')
    r.figure(img('t03_image_load'), 'The 173 MB image in Docker, loaded into Minikube and listed by the node')

    # ------------------------------------------------------------------ 5. YAML manifests
    r.h(1, '5. Kubernetes YAML Manifests', page_break=True)
    r.p('All manifests are in the `k8s/` folder and are numbered in the order they are applied. Each server '
        'has a Deployment and Service pair, the database also has a PV and PVC, and the web server has an HPA. '
        'The load generator in the project root is only used to test the HPA and is not part of the application.')
    r.table(['File', 'Kind', 'Purpose'], [
        ['00-namespace.yaml', 'Namespace', 'Keeps all objects of the app in the noticeboard namespace'],
        ['01-config.yaml', 'ConfigMap, Secret', 'Database host, port, name and user; database password'],
        ['02-db-pv.yaml', 'PersistentVolume', '1 GiB of storage on the node (hostPath), reclaim policy Retain'],
        ['03-db-pvc.yaml', 'PersistentVolumeClaim', 'The database\'s request for 1 GiB, bound to postgres-pv'],
        ['04-db-deployment.yaml', 'Deployment', 'PostgreSQL, 1 replica, data directory on the PVC'],
        ['05-db-service.yaml', 'Service (ClusterIP)', 'Internal address postgres-service:5432'],
        ['06-web-deployment.yaml', 'Deployment', 'Web server, 3 replicas of noticeboard-web:1.0'],
        ['07-web-service.yaml', 'Service (NodePort)', 'Load-balances traffic to the web pods on port 30080'],
        ['08-web-hpa.yaml', 'HorizontalPodAutoscaler', '1 to 7 web replicas, target 70% memory utilization'],
        ['load-generator.yaml', 'Pod', 'Test traffic that raises memory use (HPA demo only)'],
    ], [2.6, 2.4, 5], caption='Manifest files')

    r.h(2, '5.1 Namespace, ConfigMap and Secret')
    r.p('The Namespace groups every object of the application. The ConfigMap holds the non-secret '
        'connection settings and the Secret holds the password; both servers read them, so the database user '
        'and password are defined only once. `PGHOST` is the name of the database Service, which the cluster '
        'DNS resolves to its ClusterIP.')
    r.code(src('k8s/00-namespace.yaml'), title='k8s/00-namespace.yaml')
    r.code(src('k8s/01-config.yaml'), title='k8s/01-config.yaml')
    r.figure(img('c05_config_secret'), '01-config.yaml in VS Code')

    r.h(2, '5.2 Persistent Volume (PV)')
    r.p('The PV provides 1 GiB of storage from the directory `/data/noticeboard-postgres` on the Minikube '
        'node (`hostPath`, created if it does not exist). `persistentVolumeReclaimPolicy: Retain` keeps the '
        'data even if the claim is deleted. The PV is cluster-wide, so it has no namespace. The label '
        '`app: postgres` lets the claim select exactly this volume.')
    r.code(src('k8s/02-db-pv.yaml'), title='k8s/02-db-pv.yaml')
    r.figure(img('c06_pv'), '02-db-pv.yaml in VS Code')

    r.h(2, '5.3 Persistent Volume Claim (PVC)')
    r.p('The PVC is the database\'s request for storage: 1 GiB, `ReadWriteOnce` (one node can mount it for '
        'writing). The same `storageClassName: manual` and the label selector make Kubernetes bind it to '
        '`postgres-pv` instead of creating a new volume with the default storage class.')
    r.code(src('k8s/03-db-pvc.yaml'), title='k8s/03-db-pvc.yaml')
    r.figure(img('c07_pvc'), '03-db-pvc.yaml in VS Code')

    r.h(2, '5.4 Database Deployment')
    r.p('PostgreSQL runs with exactly **one replica**, as required. Important settings:')
    r.bullets([
        '`strategy: Recreate` stops the old pod before starting a new one, so two PostgreSQL processes never '
        'use the same data directory during an update.',
        'The database name, user and password come from the ConfigMap and Secret (`configMapKeyRef`, `secretKeyRef`).',
        'The PVC is mounted at `/var/lib/postgresql/data`, and `PGDATA` points to the `pgdata` sub-folder, '
        'so every database file is written to the persistent volume.',
        'The readiness probe runs `pg_isready`, so the Service only sends traffic once the database accepts connections.',
    ])
    r.code(src('k8s/04-db-deployment.yaml'), title='k8s/04-db-deployment.yaml')
    r.figure(img('c08_db_deployment'), '04-db-deployment.yaml in VS Code (first 62 lines)')

    r.h(2, '5.5 Database Service')
    r.p('A `ClusterIP` Service gives the database a stable name and IP inside the cluster. Pods come and go '
        'with new IPs, but the web pods always connect to `postgres-service:5432`. The database is not '
        'reachable from outside the cluster.')
    r.code(src('k8s/05-db-service.yaml'), title='k8s/05-db-service.yaml')
    r.figure(img('c09_db_service'), '05-db-service.yaml in VS Code')

    r.h(2, '5.6 Web Deployment')
    r.p('The web Deployment runs the `noticeboard-web:1.0` image with **3 replicas** at the start; once the '
        'HPA is applied it owns the replica count. Important settings:')
    r.bullets([
        '`envFrom` loads all keys of the ConfigMap and the Secret as environment variables.',
        'The Downward API (`fieldRef`) passes the pod name, pod IP and node name to the app, which shows them on every response.',
        '**Resource requests and limits.** The HPA measures memory utilization as a percentage of the '
        '**request** (96Mi). The 384Mi limit leaves room for the load test.',
        'Readiness and liveness probes call `/health`. A pod gets traffic only when it can reach the database, '
        'and it is restarted if it stops answering.',
    ])
    r.code(src('k8s/06-web-deployment.yaml'), title='k8s/06-web-deployment.yaml')
    r.figure(img('c10_web_deployment'), '06-web-deployment.yaml in VS Code (first 62 lines)')

    r.h(2, '5.7 Web Service')
    r.p('The web Service selects every pod with the label `app: web` and spreads incoming connections across '
        'the ready ones. Type `NodePort` opens port **30080** on the Minikube node, so the application is '
        'reachable at `http://<minikube-ip>:30080`. Service port 80 forwards to container port 3000.')
    r.code(src('k8s/07-web-service.yaml'), title='k8s/07-web-service.yaml')
    r.figure(img('c11_web_service'), '07-web-service.yaml in VS Code')

    r.h(2, '5.8 Horizontal Pod Autoscaler (HPA)')
    r.p('The HPA uses the `autoscaling/v2` API. It targets the `web` Deployment and keeps the **average memory '
        'utilization** of the web pods near **70%** of their 96Mi request (about 67Mi per pod), with '
        '`minReplicas: 1` and `maxReplicas: 7` as required. The optional `behavior` section controls the speed: '
        'scale up at once by up to 2 pods every 30 seconds, and scale down by 1 pod every 30 seconds after the '
        'memory has stayed low for 60 seconds. Without it, Kubernetes waits 5 minutes before scaling down.')
    r.code(src('k8s/08-web-hpa.yaml'), title='k8s/08-web-hpa.yaml')
    r.figure(img('c12_hpa'), '08-web-hpa.yaml in VS Code')

    r.h(2, '5.9 Load Generator (test only)')
    r.p('To make memory use rise in a controlled way, a BusyBox pod calls the web Service once a second. Each '
        'call makes the receiving pod hold 10 MiB for 60 seconds, so while it runs the pods hold about '
        '600 MiB between them. Because requests go through the Service, new pods added by the HPA also get '
        'their share. When the pod is deleted, the memory is released within 60 seconds.')
    r.code(src('load-generator.yaml'), title='load-generator.yaml')
    r.figure(img('c13_load_generator'), 'load-generator.yaml in VS Code')

    # ------------------------------------------------------------------ 6. Deploying
    r.h(1, '6. Deploying to the Cluster', page_break=True)
    r.p('The manifests were applied one pair at a time, in dependency order, from the VS Code terminal. '
        'In each screenshot below, the file being applied is open in the editor and the command and its output '
        'are in the terminal.')
    r.h(2, '6.1 Namespace, ConfigMap and Secret')
    r.code('kubectl apply -f k8s/00-namespace.yaml -f k8s/01-config.yaml\n'
           'kubectl get namespace noticeboard && kubectl get configmap,secret -n noticeboard')
    r.figure(img('t04_apply_ns_config'), 'Creating the namespace, ConfigMap and Secret')
    r.h(2, '6.2 Persistent Volume and Claim')
    r.code('kubectl apply -f k8s/02-db-pv.yaml -f k8s/03-db-pvc.yaml\n'
           'kubectl get pv,pvc -n noticeboard')
    r.figure(img('t05_apply_pv_pvc'), 'The PV and the PVC are created and immediately Bound to each other')
    r.p('Both show `STATUS Bound`: the claim `noticeboard/postgres-pvc` is bound to `postgres-pv` '
        '(1Gi, RWO, Retain, storage class manual).')
    r.h(2, '6.3 Database Deployment and Service')
    r.code('kubectl apply -f k8s/04-db-deployment.yaml -f k8s/05-db-service.yaml\n'
           'kubectl rollout status deployment/postgres -n noticeboard --timeout=180s\n'
           'kubectl get deployment,pods,service -n noticeboard -l app=postgres -o wide')
    r.figure(img('t06_apply_db'), 'PostgreSQL rolled out with one replica, and its ClusterIP Service')
    r.h(2, '6.4 Web Deployment and Service')
    r.code('kubectl apply -f k8s/06-web-deployment.yaml -f k8s/07-web-service.yaml\n'
           'kubectl rollout status deployment/web -n noticeboard --timeout=180s')
    r.figure(img('t07_apply_web'), 'The web Deployment rolls out its 3 replicas')
    r.h(2, '6.5 Verifying the Deployment')
    r.p('`kubectl get all` lists every object in the namespace: one PostgreSQL pod and three web pods, all '
        '`Running` and ready, the two Services, the two Deployments and their ReplicaSets.')
    r.figure(img('t08_get_all'), 'kubectl get all -n noticeboard -o wide')
    r.figure(img('t09_describe_pvc'), 'The PVC is Bound to postgres-pv and used by the PostgreSQL pod')
    r.p('`Used By` shows that the PostgreSQL pod is using the claim. `df` inside the pod reports the node\'s '
        'disk, because a hostPath volume is a folder on the Minikube node\'s own filesystem.')
    r.figure(img('t10_web_service'), 'The web Service: NodePort 30080, and endpoints pointing at the three web pods')
    r.p('The `Endpoints` line and the EndpointSlice list the IPs of the three web pods (port 3000). These are '
        'the pods the Service sends traffic to.')
    f_logs = r.figure(img('t11_web_logs'), 'Logs of the web pods: each one connected to the database and started')
    r.p('One pod (`lvnd2`) logged `duplicate key value violates unique constraint` on its first attempt. All '
        'three pods started at the same moment and ran `CREATE TABLE IF NOT EXISTS` together. PostgreSQL '
        'does not guarantee that this statement is safe when run concurrently, so one of them lost the race. '
        'The retry loop in `db.init()` tried again two seconds later, found the table and started normally. '
        'This is exactly the situation the retry loop was written for.')

    # ------------------------------------------------------------------ 7. Testing
    r.h(1, '7. Testing the Application', page_break=True)
    r.h(2, '7.1 Using the Web Interface')
    r.p('The application was opened at the NodePort address `http://192.168.49.2:30080/`. The header shows '
        'the name of the pod that served the page.')
    r.figure(img('w01_app_empty'), 'The notice board before any notice is posted')
    r.figure(img('w02_app_saved'), 'Posting the first notice: it is saved and the answer names the pod that saved it')
    r.figure(img('w03_app_list'), 'Four notices saved in PostgreSQL and listed by the app')
    r.h(2, '7.2 Load Balancing Across Replicas')
    r.p('Ten requests to `/api/info` through the Service were answered by all three web pods '
        '(`web-7666c498f-6lwnb`, `-lvnd2` and `-zlms6`). The pod IPs match the pod list below them. This shows '
        'the Service spreading incoming traffic across the replicas.')
    r.code('for i in $(seq 1 10); do curl -s http://$(minikube ip):30080/api/info; echo; done\n'
           'kubectl get pods -n noticeboard -l app=web -o wide')
    r.figure(img('t12_load_balancing'), 'Requests through the NodePort Service are answered by different pods')
    r.h(2, '7.3 Data in the Database')
    r.figure(img('t13_db_rows'), 'The notices table in PostgreSQL, queried with psql inside the database pod')
    r.p('The `served_by` column shows that notices were saved by different web pods, and all of them wrote '
        'to the same database through `postgres-service`. psql shows the times in UTC; the web page shows '
        'the same times in Pakistan time (UTC+5), for example 01:24:30 UTC is 6:24:30 AM.')

    # ------------------------------------------------------------------ 8. Persistence
    r.h(1, '8. Verifying Data Persistence', page_break=True)
    r.p('To prove that the data does not live inside the database container, I deleted the **whole PostgreSQL '
        'Deployment** (not just its pod), checked that the claim and volume were still there, created the '
        'Deployment again and queried the table.')
    r.steps([
        'Deleted the Deployment: `kubectl delete -f k8s/04-db-deployment.yaml`, then waited for the pod to disappear.',
        'Listed pods and claims: no PostgreSQL pod is left, but `postgres-pvc` is still `Bound` to `postgres-pv` (first figure below). The web pods show `0/1` ready and 1 restart; Section 8.1 explains why.',
        'Applied the same manifest again and waited for the rollout. The new pod has a different name.',
        'Ran the same query: all four notices are still there, with the same ids and times.',
        'Listed `/data/noticeboard-postgres/pgdata` on the Minikube node: the PostgreSQL files are stored there.',
    ])
    f_del = r.figure(img('t14_db_deleted'), 'After deleting the database Deployment, the PVC and PV still exist and are Bound')
    r.figure(img('t15_data_persisted'), 'The recreated PostgreSQL pod (new name) still has all four notices')
    r.figure(img('t16_hostpath'), 'The PostgreSQL data files in the hostPath folder on the Minikube node')
    r.figure(img('w04_app_after_restart'), 'The web app still shows every notice after the database was recreated')
    r.h(2, '8.1 A Problem Found by This Test')
    r.p(f'The data survived, but Figure {f_del} shows something else: right after PostgreSQL was deleted, all '
        'three web pods were `0/1` ready with `RESTARTS 1 (3s ago)`, and the cluster events show their '
        'readiness probes failing with `connect: connection refused`. The Node.js process itself had stopped, '
        'so Kubernetes had restarted the containers. The cause is in node-postgres: when '
        'the database server closes an idle pooled connection, the pool emits an `error` event, and with no '
        'listener for it Node.js ends the process. Kubernetes restarted the pods, so users only saw a short '
        'outage, but a database restart should not crash the web server.')
    r.p('I fixed it by adding an error handler to the pool in `src/db.js`. Then I rebuilt the image, '
        'loaded it again with `--overwrite=true`, restarted the Deployment and repeated the test by deleting '
        'the database pod.')
    r.code("pool.on('error', (err) => {\n  console.error(`Idle database connection closed: ${err.message}`);\n});",
           title='src/db.js (added)')
    r.figure(img('t26_fix_rollout'), 'The fix in db.js; rebuilding the image, loading it and rolling out the web Deployment')
    r.figure(img('t27_fix_verified'), 'Deleting the database pod again: the web pod keeps running (0 restarts) and only logs the closed connection')
    r.figure(img('w06_app_after_fix'), 'The application keeps working after the database pod is replaced')

    # ------------------------------------------------------------------ 9. HPA
    hpa_section(r)

    # ------------------------------------------------------------------ 10. Problems
    r.h(1, '10. Problems Faced and Solutions', page_break=True)
    r.p('Before the final run shown in this report, I did a trial run to check every step. These are the '
        'problems I found during the trial and the final run, and how I solved them:')
    r.table(['Problem', 'Cause', 'Solution'], [
        ['`eval $(minikube docker-env)` could not be used to build the image inside Minikube',
         'Minikube v1.39 uses containerd as the runtime by default, not Docker',
         'Built the image with the host Docker and copied it in with `minikube image load`; set `imagePullPolicy: IfNotPresent`'],
        ['First load test: the HPA removed the very pod that was holding the test memory',
         'The memory was allocated by a few one-off requests just after the HPA had decided to scale down',
         'Used a load generator pod that sends a request every second through the Service, so the load is spread over the live pods all the time'],
        ['Memory stayed high for a while after the test allocations were released',
         'Node.js frees memory only when its garbage collector runs',
         'Started Node with `--expose-gc` and called `global.gc()` after each release'],
        ['Choosing the memory request: the app reported about 67 MiB per pod (process RSS), which would be above 100% of a 64Mi request',
         'metrics-server and the HPA use the container working set (about 16 to 18Mi when idle), not the RSS the process reports',
         'Measured with `kubectl top`, then set the request to 96Mi (idle is about 18%) and the limit to 384Mi to leave room for the load test'],
        [f'At start-up one web pod logged `duplicate key value violates unique constraint` (Figure {f_logs})',
         'All three pods ran `CREATE TABLE IF NOT EXISTS` at the same moment, which PostgreSQL does not serialise',
         'No change needed: the retry loop in `db.init()` retried after 2 s and the pod started normally'],
        ['Web pods restarted when the database pod was deleted (Section 8.1)',
         'node-postgres ends the process on an unhandled error from an idle pooled connection',
         'Added `pool.on(\'error\')` in db.js, rebuilt the image and verified that the pods no longer restart'],
        ['During the HPA test the single web pod was OOM-killed once (Section 9.3)',
         'All load hit the only replica before new replicas were ready, and it passed its 384Mi limit',
         'Kubernetes restarted it on its own and the HPA then spread the load over 7 pods. A higher minReplicas would avoid it'],
        ['Keeping my own laptop unchanged',
         'Minikube needs Docker, a 4 GB node and several downloads',
         'Ran everything on a temporary EC2 machine (CloudFormation) with VS Code in the browser'],
    ], [3, 3, 4], caption='Problems found and their solutions')

    # ------------------------------------------------------------------ 11. Repository
    r.h(1, '11. Source Code Repository')
    r.p('All code, the manifests and the scripts used for this report are in the public GitHub repository '
        '`github.com/Abdullah-Developer68/pdc-k8s-noticeboard-FA23-BSE-137`.')
    r.figure(img('w05_github_repo'), 'The GitHub repository of the project')

    # ------------------------------------------------------------------ 12. Conclusion
    r.h(1, '12. Conclusion', page_break=True)
    r.p('In this assignment I packaged a Node.js and PostgreSQL web application as a Docker image and deployed '
        'it on a Minikube cluster with well-indented YAML manifests: a Deployment and Service pair for each '
        'server, a Persistent Volume and Claim for the database, and a Horizontal Pod Autoscaler for the web '
        'server.')
    r.bullets([
        '**Deployments and Services:** the web Service balanced requests across all web replicas, and the '
        'web pods reached the single PostgreSQL replica through its ClusterIP Service by name.',
        '**Persistent storage:** the notices survived deleting and recreating the whole database Deployment, '
        'because the data lives on the PV and not in the container. The same test also exposed a bug that '
        'made the web pods restart when the database restarted, which I fixed.',
        HPA_CONCLUSION,
    ])
    r.p('The most useful lesson was that the HPA measures utilization against the pod\'s resource '
        '**request**, so choosing realistic requests matters as much as the HPA manifest itself.')

    r.h(1, 'References')
    for ref in [
        '[1] Kubernetes Documentation, "Deployments". https://kubernetes.io/docs/concepts/workloads/controllers/deployment/',
        '[2] Kubernetes Documentation, "Service". https://kubernetes.io/docs/concepts/services-networking/service/',
        '[3] Kubernetes Documentation, "Persistent Volumes". https://kubernetes.io/docs/concepts/storage/persistent-volumes/',
        '[4] Kubernetes Documentation, "Horizontal Pod Autoscaling". https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/',
        '[5] Minikube Documentation, "Pushing images" and "Addons". https://minikube.sigs.k8s.io/docs/',
        '[6] Docker Official Images, "postgres". https://hub.docker.com/_/postgres',
    ]:
        r.p(ref, align='left')

    r.h(1, 'Appendix A: Application Source Code', page_break=True)
    r.code(src('src/server.js'), title='src/server.js')
    r.code(src('src/db.js'), title='src/db.js')
    r.code(src('package.json'), title='package.json')

    r.fill_toc()
    r.save(out)
    print('saved', out, 'figures', r.fig, 'tables', r.tab)


# ---------------------------------------------------------------------- HPA section
HPA_CONCLUSION = ('**Autoscaling:** the HPA kept one replica while the app was idle, scaled the web server up to '
                  'the maximum of 7 replicas under memory load and back down when the load stopped.')


def hpa_section(r):
    r.h(1, '9. Autoscaling with the Horizontal Pod Autoscaler', page_break=True)
    r.h(2, '9.1 How the HPA Decides')
    r.p('Every 15 seconds the HPA controller reads the memory use of each web pod from metrics-server, '
        'averages it as a percentage of the 96Mi request, and computes the replica count it wants:')
    r.code('desiredReplicas = ceil( currentReplicas x currentUtilization / targetUtilization )')
    r.table(['Situation', 'Pods', 'Avg. use', 'Calculation', 'Result'], [
        ['Idle, just after the HPA is created', '3', '19%', 'ceil(3 x 19 / 70) = ceil(0.81) = 1', '3 -> 2 -> 1 (1 pod per 30 s)'],
        ['Load starts', '1', '207%', 'ceil(1 x 207 / 70) = ceil(2.96) = 3', '3 (at most +2 pods per 30 s)'],
        ['Load continues', '3', '148%', 'ceil(3 x 148 / 70) = ceil(6.34) = 7', '5, then 7 (+2 per 30 s)'],
        ['Load at the maximum', '7', '108%', 'ceil(7 x 108 / 70) = ceil(10.8) = 11', '7 (capped by maxReplicas)'],
        ['Load stopped', '7', '17%', 'ceil(7 x 17 / 70) = ceil(1.7) = 2', '7 -> 6 -> ... -> 2, then 1'],
    ], [2.6, 1.1, 1.2, 3.3, 2.6], caption='The HPA calculation with the values measured in this test')
    hpa_body(r)


def hpa_body(r):
    r.h(2, '9.2 Applying the HPA')
    r.code('kubectl apply -f k8s/08-web-hpa.yaml\nkubectl get hpa -n noticeboard')
    r.figure(img('t17_apply_hpa'), 'Creating the HPA: two seconds later it already reads 17% average memory against the 70% target')
    r.figure(img('t18_hpa_idle'), 'kubectl top pods and the HPA status while the app is idle')
    r.figure(img('t19_hpa_min_replicas'), 'With low memory use, the HPA scaled the idle web Deployment down to its minimum')
    r.p('While the application is idle each web pod uses about 18Mi, which is 19% of its 96Mi request. '
        'That is far below the 70% target, so the HPA removed two of the three replicas. The events at the '
        'bottom of Figure {} show `New size: 2` and then `New size: 1` with the reason **All metrics below '
        'target**. The behavior section, conditions and current metric are also listed.'.format(r.fig))
    r.h(2, '9.3 Scaling Up Under Memory Load')
    r.code('kubectl apply -f load-generator.yaml\n'
           'kubectl logs load-generator -n noticeboard --tail=6\n'
           'kubectl get hpa web-hpa -n noticeboard --watch')
    r.figure(img('t20_load_generator'), 'Starting the load generator; each line is one pod holding 10 MiB for 60 s')
    r.figure(img('t21_hpa_watch_up'), 'kubectl get hpa --watch: memory rises above 70% and the replica count climbs to 7')
    r.p('Within a minute the single pod reached 207% of its request. The HPA scaled to 3, then to 5 and 7, '
        'adding at most 2 pods every 30 seconds as set in the behavior section. Even with 7 pods the average '
        'stayed above 100%, but the HPA did not go further because `maxReplicas` is 7.')
    r.figure(img('t22_pods_scaled_up'), 'Seven web pods running, with memory use spread across them')
    r.p('`kubectl top` shows that the load is now spread over all seven pods (67Mi to 136Mi each). One pod, '
        '`web-7666c498f-zlms6`, shows 2 restarts. The first is the database-restart crash from Section 8.1. '
        'The second, about four minutes before this screenshot, was an out-of-memory kill. The Minikube '
        'node\'s kernel log records `Memory cgroup out of memory: Killed process ... (node) anon-rss:390460kB`, '
        'which is just above the 384Mi limit. When the load generator started, this pod was the only replica '
        'and received every request (all six log lines in the load generator figure name it). Its memory '
        'grew past the limit before the new pods were ready. Kubernetes restarted it on its own, and once the '
        'HPA had added pods the load was shared and there were no more restarts. In production, a higher '
        '`minReplicas` would give more headroom for a sudden burst of load.')
    r.figure(img('t23_hpa_events_up'), 'kubectl describe hpa: the scaling events and their reasons')
    r.h(2, '9.4 Scaling Down After the Load Stops')
    r.code('kubectl delete pod load-generator -n noticeboard\n'
           'kubectl get hpa web-hpa -n noticeboard --watch')
    r.figure(img('t24_hpa_watch_down'), 'After the load generator is deleted, memory falls and the HPA removes pods one at a time')
    r.figure(img('t25_hpa_scaled_down'), 'Final state: back to the minimum, with the scale-down events')
    r.p('About a minute after the load generator was deleted, the held memory was released and the average '
        'fell to 17%. After the 60-second stabilization window, the HPA removed one pod every 30 seconds '
        '(7, 6, 5, 4, 3, 2, 1), exactly as the scale-down policy says. The events list the whole run: three '
        'scale-ups with the reason **memory resource utilization (percentage of request) above target**, '
        'then six scale-downs with the reason **All metrics below target**.')
    r.h(2, '9.5 Summary of the Test')
    r.table(['Phase', 'Average memory', 'Replicas', 'What the HPA did'], [
        ['Idle after deployment', '19%', '3 -> 1', 'Scaled down to minReplicas'],
        ['Load generator started', '207%', '1 -> 3', 'Scale-up, +2 pods'],
        ['Load continues', '148%', '3 -> 5 -> 7', 'Scale-up, +2 pods every 30 s'],
        ['Load at maximum', '100% to 108%', '7', 'Held at maxReplicas'],
        ['Load generator deleted', '23% then 17%', '7 -> 1', 'Scale-down, 1 pod every 30 s'],
    ], [2.6, 2, 1.8, 3.6], caption='Replica count during the autoscaling test')


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
