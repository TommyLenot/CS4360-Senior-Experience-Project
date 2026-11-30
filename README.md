# Network Anomaly Detection and Automated Threat Analysis

CS4360 Senior Experience — MSU Denver

## 1. Required Software

- [Python 3.12](https://www.python.org/downloads/)
- [Node.js 24](https://nodejs.org/)
- [Git](https://git-scm.com/downloads)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Docker demo only)
- [AWS CLI v2](https://aws.amazon.com/cli/) (AWS demo only)

All commands below use Windows PowerShell.

## 2. Initial Setup

Clone the repository:

```powershell
git clone https://github.com/TommyLenot/CS4360-Senior-Experience-Project.git
cd CS4360-Senior-Experience-Project
```

If already cloned:

```powershell
git checkout master
git pull origin master
```

Install backend dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-backend.txt
.\.venv\Scripts\python.exe -m pip install torch==2.15.0+cpu --index-url https://download.pytorch.org/whl/cpu
```

Download NSL-KDD test data:

```powershell
New-Item -ItemType Directory -Force data/raw
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/Jehuty4949/NSL_KDD/master/KDDTest+.txt" -OutFile "data/raw/KDDTest+.txt"
```

Install frontend dependencies:

```powershell
cd frontend
npm.cmd install
cd ..
```

Trained models and CICIDS2017 demonstration data are included.
No additional model training is required.

Initial setup only needs to be completed once.

---

## Method 1: Local Demo

### Terminal 1 — Backend

From the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.api.app:app --host 127.0.0.1 --port 8000
```

### Terminal 2 — Frontend

From the project root:

```powershell
cd frontend
$env:VITE_API_URL = "http://127.0.0.1:8000"
npm.cmd run dev
```

Open http://localhost:5173

Local API documentation: http://127.0.0.1:8000/docs

Select a dataset, detection model, and alert to demonstrate
anomaly detection and AI investigation.

To stop, press Ctrl+C in both terminals.

---

## Method 2: Docker Demo

Stop the local backend before starting Docker.

Open Docker Desktop and wait for the engine to start.

### Terminal 1 — Docker Backend

From the project root:

```powershell
docker info
docker build -f Dockerfile.backend -t cs4360-anomaly-backend:v2 .
docker run --rm -d --name anomaly-backend --memory 2g -p 127.0.0.1:8000:8000 cs4360-anomaly-backend:v2
docker logs -f anomaly-backend
```

### Terminal 2 — Frontend

```powershell
cd frontend
$env:VITE_API_URL = "http://127.0.0.1:8000"
npm.cmd run dev
```

Open http://localhost:5173

### Stop Docker

Press Ctrl+C in the frontend terminal.

In the Docker terminal, press Ctrl+C to exit the log viewer, then run:

```powershell
docker stop anomaly-backend
```

---

## Method 3: AWS-Connected Dashboard

This method runs the Dockerized backend on AWS ECS Fargate and connects the React dashboard through authenticated REST and WebSocket APIs.

Install AWS CLI v2 and use an authorized login to the project's AWS account.

### Step 1 — Install AWS Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r deployment/aws/requirements-dashboard.txt
```

### Step 2 — Sign In to AWS

```powershell
$env:AWS_PAGER = ""
aws login --region us-east-2
aws sts get-caller-identity
```

### Step 3 — Start AWS Backend V2

Run from the project root. Keep this PowerShell terminal open.

```powershell
$region = "us-east-2"
$cluster = "cs4360-anomaly-cluster"
$lambda = "cs4360-anomaly-backend-proxy"

$existing = aws ecs list-tasks --cluster $cluster --region $region | ConvertFrom-Json

if ($LASTEXITCODE -ne 0 -or $existing.taskArns.Count -gt 0) {
    throw "Unable to verify that the cluster is idle."
}

$launch = aws ecs run-task --cluster $cluster --task-definition cs4360-anomaly-backend:2 --launch-type FARGATE --count 1 --network-configuration file://deployment/aws/config/ecs-backend-network.json --region $region | ConvertFrom-Json

$taskArn = $launch.tasks[0].taskArn

if (-not $taskArn) {
    throw "ECS task failed to launch."
}

aws ecs wait tasks-running --cluster $cluster --tasks $taskArn --region $region
```

### Step 4 — Connect Lambda to the Backend

```powershell
$task = (aws ecs describe-tasks --cluster $cluster --tasks $taskArn --region $region | ConvertFrom-Json).tasks[0]

$privateIp = ($task.attachments | ForEach-Object { $_.details } | Where-Object { $_.name -eq "privateIPv4Address" } | Select-Object -First 1).value

aws lambda update-function-configuration --function-name $lambda --environment "Variables={BACKEND_PRIVATE_IP=$privateIp}" --region $region --no-cli-pager

aws lambda wait function-updated --function-name $lambda --region $region

aws ecs describe-tasks --cluster $cluster --tasks $taskArn --region $region --query "tasks[0].{Status:lastStatus,Health:healthStatus}"
```

Wait until Status is RUNNING and Health is HEALTHY.

### Step 5 — Start the AWS Dashboard Proxy

Open a second PowerShell terminal from the project root.

```powershell
.\.venv\Scripts\python.exe -m uvicorn dashboard_proxy:app --app-dir deployment/aws --host 127.0.0.1 --port 8000
```

Keep this terminal running. Do not start the regular local FastAPI backend.

The proxy signs AWS requests using the authorized AWS session. Dashboard data is retrieved through REST, while investigation results are retrieved through WebSocket.

### Step 6 — Start the React Dashboard

Open a third PowerShell terminal from the project root.

```powershell
cd frontend

$env:VITE_API_URL="http://127.0.0.1:8000"
$env:VITE_AWS_MODE="true"

npm.cmd install
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open http://127.0.0.1:5173

The dashboard displays:

- AWS Cloud Deployment
- AWS Region: us-east-2
- REST API connection status
- WebSocket API connection status
- ECS Fargate backend

Both NSL-KDD and CICIDS2017 can be selected through the dashboard. Detection summaries, network traffic, security alerts and AI investigation results are retrieved from the cloud backend.

### Step 7 — Shut Down AWS

Press Ctrl+C in the frontend and dashboard proxy terminals.

In the frontend terminal, clear AWS mode:

```powershell
Remove-Item Env:VITE_AWS_MODE -ErrorAction SilentlyContinue
```

Return to the original AWS terminal.

```powershell
aws ecs stop-task --cluster $cluster --task $taskArn --region $region --no-cli-pager

aws ecs wait tasks-stopped --cluster $cluster --tasks $taskArn --region $region

aws lambda update-function-configuration --function-name $lambda --environment "Variables={}" --region $region --no-cli-pager

aws lambda wait function-updated --function-name $lambda --region $region
```

Confirm shutdown:

```powershell
aws ecs list-tasks --cluster $cluster --region $region

aws lambda get-function-configuration --function-name $lambda --region $region --query Environment
```

There should be no running tasks and no backend IP configured.

**AWS usage may incur charges. Never leave the backend running.**

The frontend and authenticated proxy run locally, while the detection and investigation backend runs on AWS. Cloud API access currently supports read-only dashboard operations.

---


## Additional Documentation

- [AWS Deployment](deployment/aws/DEPLOYMENT.md)
- [AWS Operations](deployment/aws/OPERATIONS.md)
- [AWS Security](deployment/aws/SECURITY.md)
- [Combined V2 Integration](deployment/aws/INTEGRATION_V2.md)

The project demonstrates anomaly detection using recorded network
traffic rather than live packet capture.

