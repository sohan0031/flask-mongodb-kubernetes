# Flask–MongoDB Kubernetes Application (Submission README)

**Project:** Flask + MongoDB deployed on Kubernetes (Minikube) with Horizontal Pod Autoscaling (HPA)  
**Author:** Sohan Patil  
**Purpose:** Submit a complete, working demonstration of a containerized Flask API backed by MongoDB, deployed to Kubernetes with autoscaling and resource controls. This README is submission-ready — copy / paste directly into `README.md`.

---

# Table of contents
1. [Project summary](#project-summary)  
2. [Prerequisites](#prerequisites)  
3. [Repository structure](#repository-structure)  
4. [Files you must submit](#files-you-must-submit)  
5. [Step-by-step setup (Windows PowerShell)](#step-by-step-setup-windows-powershell)  
6. [Step-by-step setup (Linux / macOS)](#step-by-step-setup-linux--macos)  
7. [Kubernetes manifests reference](#kubernetes-manifests-reference)  
8. [Autoscaling test & validation](#autoscaling-test--validation)  
9. [Resource requests & limits — rationale](#resource-requests--limits---rationale)  
10. [Troubleshooting notes](#troubleshooting-notes)  
11. [Cleanup commands](#cleanup-commands)  

---

# Project summary
This project implements a Flask REST API that stores/retrieves JSON documents in MongoDB. The application is containerized with Docker and deployed to a local Kubernetes cluster (Minikube). A `burn` endpoint allows synthetic CPU load generation; this is used to demonstrate Kubernetes Horizontal Pod Autoscaler (HPA) scaling behavior based on CPU utilization.

Key deliverables:
- `app.py` — Flask application (endpoints: `/`, `/data`, `/burn`)
- Docker image for the Flask app
- Kubernetes manifests for MongoDB (StatefulSet + Service), Flask (Deployment + Service), and HPA
- Instructions and scripts to reproduce local deployment and autoscaling results

---

# Prerequisites
- Docker Desktop installed and running
- Minikube installed (and `minikube start` working)
- kubectl CLI installed and configured
- Git (optional)
- Python 3.8+ (for local dev and building/testing `app.py`)

**Windows PowerShell notes**
- Use an elevated PowerShell if you install packages or modify system paths.
- PowerShell's `curl` is an alias for `Invoke-WebRequest` — use `curl.exe` for native curl behavior or use `Invoke-RestMethod` for PowerShell-native HTTP requests.

---

# Repository structure
flask-mongodb-app/ <br>
├── app.py                        <br>
├── requirements.txt               <br>
├── Dockerfile                    <br>
├── .dockerignore                  <br>
├── .env.sample               <br>
├── mongo.yaml                    <br>
├── flask-deployment.yaml          <br>
├── hpa.yaml                      <br>
├── README.md                      <br>
             



---

## Files to submit
- Source: `app.py`, `requirements.txt`  
- Containerization: `Dockerfile`, `.dockerignore`  
- Kubernetes manifests: `mongo.yaml`, `flask-deployment.yaml`, `hpa.yaml`  
- README.md (this file)  
- Autoscaling evidence (screenshots / logs) as described below

---

## Step-by-step setup (Windows PowerShell)
> Run all commands from repository root unless specified.

1. Build Docker image:
  
    docker build -t flask-mongo-app:latest .

2. Start Minikube (if not already running):

    minikube start --memory=4096 --cpus=2

3. (Recommended) Build image in Minikube's Docker so Kubernetes can use it without pushing:

    & minikube -p minikube docker-env | Invoke-Expression
    docker build -t flask-mongo-app:latest .

4. Create namespace (optional but recommended):

    kubectl create namespace flask-app

5. Create Kubernetes secret for Mongo credentials:

    kubectl create secret generic mongo-secret `
      --from-literal=MONGO_INITDB_ROOT_USERNAME=root `
      --from-literal=MONGO_INITDB_ROOT_PASSWORD=examplepassword `
      -n flask-app

6. Deploy MongoDB (StatefulSet + Service):

    kubectl apply -f mongo.yaml
    kubectl -n flask-app get pods -w   # wait until mongo-0 is Running

7. Deploy Flask (Deployment + Service). Ensure `image: flask-mongo-app:latest` in `flask-deployment.yaml`:

    kubectl apply -f flask-deployment.yaml
    kubectl -n flask-app get pods -w

8. Expose and open the Flask service (NodePort). Use Minikube for a working URL on Windows:

    minikube service flask-service -n flask-app
    # or obtain URL:
    minikube service flask-service -n flask-app --url

9. Enable metrics server (required for HPA):

    minikube addons enable metrics-server
    # wait a short while, then verify:
    kubectl top nodes

10. Apply HPA:

    kubectl apply -f hpa.yaml
    kubectl get hpa -n flask-app

11. Generate load and verify autoscaling (see Autoscaling test & validation).

---

## Step-by-step setup (Linux / macOS)
Same steps, use `eval` for docker-env:

    eval $(minikube -p minikube docker-env)
    docker build -t flask-mongo-app:latest .
    kubectl create namespace flask-app
    kubectl create secret generic mongo-secret --from-literal=MONGO_INITDB_ROOT_USERNAME=root --from-literal=MONGO_INITDB_ROOT_PASSWORD=examplepassword -n flask-app
    kubectl apply -f mongo.yaml
    kubectl apply -f flask-deployment.yaml
    minikube service flask-service -n flask-app --url
    minikube addons enable metrics-server
    kubectl apply -f hpa.yaml
    kubectl get hpa -n flask-app -w

---

## Kubernetes manifests reference (summary)
**mongo.yaml** (StatefulSet + Service)
- Runs `mongo:6.0` as StatefulSet with `volumeClaimTemplates` for persistence.
- Uses `MONGO_INITDB_ROOT_USERNAME` and `MONGO_INITDB_ROOT_PASSWORD` from `mongo-secret`.
- Exposes port 27017 via Service.

**flask-deployment.yaml** (Deployment + NodePort Service)
- Deploys `flask-mongo-app:latest` (initial `replicas: 2`).
- Sets `MONGODB_URI` to `mongodb://root:examplepassword@mongo:27017/?authSource=admin`.
- Recommended resources:

    resources:
      requests:
        cpu: "0.2"
        memory: "250Mi"
      limits:
        cpu: "0.5"
        memory: "500Mi"

- NodePort used for local access (example `nodePort: 30007`).

**hpa.yaml** (HorizontalPodAutoscaler)
- `apiVersion: autoscaling/v2`
- `minReplicas: 1`, `maxReplicas: 5`
- Scales on CPU utilization (`averageUtilization: 50`).

---

## Autoscaling test & validation (evidence collection)
1. Start HPA watch:

    kubectl get hpa -n flask-app -w

2. Generate load using `/burn` endpoint. Get the service URL with:

    minikube service flask-service -n flask-app --url

PowerShell example:

    $URL = minikube service flask-service -n flask-app --url
    for ($i=0; $i -lt 100; $i++) {
      curl "$URL/burn?seconds=10&iterations=400000" > $null &
    }

Linux/macOS example:

    URL=$(minikube service flask-service -n flask-app --url)
    for i in {1..100}; do curl "$URL/burn?seconds=10&iterations=400000" >/dev/null & done

3. Evidence to capture (take screenshots in order):
- `01_docker_image_created.png` — `docker images` showing `flask-mongo-app:latest`
- `02_minikube_running.png` — `minikube status` output
- `03_mongo_pod_running.png` — `kubectl get pods -n flask-app` showing `mongo-0` Running
- `04_flask_pods_running.png` — `kubectl get pods -n flask-app` showing Flask app pods Running (multiple if HPA triggered)
- `05_service_exposed.png` — `kubectl get svc -n flask-app` showing NodePort
- `06_app_running_browser.png` — browser view or curl output showing JSON from `/`
- `07_metrics_server_running.png` — `kubectl get pods -n kube-system` showing `metrics-server` Running
- `08_hpa_created.png` — `kubectl get hpa -n flask-app` showing HPA config
- `09_hpa_scaling.png` — `kubectl get pods -n flask-app` (during load) showing increased replicas and `kubectl top pods -n flask-app` showing CPU usage
- `10_final_cluster_state.png` (optional) — `kubectl get all -n flask-app`

4. Example evidence block to paste into submission:

    Autoscaling run: 2025-12-30 17:10 UTC
    Minikube URL: http://127.0.0.1:51643
    Commands executed:
      kubectl get hpa -n flask-app
      kubectl get pods -n flask-app
      kubectl top pods -n flask-app

    Observations:
      - HPA scaled replicas from 1 -> 3 within ~35s after sustained CPU > 50%
      - `kubectl top pods` showed CPU usage ~60-80% on average during peak
      - Screenshots: 08_hpa_created.png, 09_hpa_scaling.png, 07_metrics_server_running.png

---

## Resource requests & limits — rationale
- **Requests** determine scheduling guarantees. Example: `cpu: 0.2`, `memory: 250Mi`.
- **Limits** protect the node from runaway containers. Example: `cpu: 0.5`, `memory: 500Mi`.
- Conservative requests ensure HPA CPU metrics are meaningful on a small Minikube node.

---

## Troubleshooting notes (common issues)
- **ErrImagePull / ImagePullBackOff**  
  - Build the image inside Minikube's Docker daemon:
    
      & minikube -p minikube docker-env | Invoke-Expression
      docker build -t flask-mongo-app:latest .

- **Metrics API not available**  
  - Run `minikube addons enable metrics-server` and wait ~30–60s. Check `kubectl get pods -n kube-system` for the metrics-server pod and `kubectl logs -n kube-system deployment/metrics-server` for troubleshooting.

- **PowerShell curl / Invoke-WebRequest behavior**  
  - Use `curl.exe` or `Invoke-RestMethod`.

- **NodePort access on Windows**  
  - Use `minikube service <svc> --url` or `minikube tunnel` to access services from the host.

---

## Cleanup commands
To remove resources and stop Minikube:

    kubectl delete -f hpa.yaml -n flask-app
    kubectl delete -f flask-deployment.yaml -n flask-app
    kubectl delete -f mongo.yaml -n flask-app
    kubectl delete namespace flask-app
    minikube stop
    minikube delete

To remove local Docker image:

    docker rmi flask-mongo-app:latest





