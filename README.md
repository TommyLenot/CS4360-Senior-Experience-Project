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

## Method 3: AWS REST and WebSocket API Demo

Install AWS CLI v2 and use an authorized login to the project's AWS account.

### Step 1 — Install AWS Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install boto3 botocore awscrt websocket-client
```

### Step 2 — Sign In to AWS

```powershell
aws login --region us-east-2
aws sts get-caller-identity
```

### Step 3 — Start AWS Backend V2

Run from the project root. Keep this PowerShell terminal open.

```powershell
$env:AWS_PAGER = ""
$region = "us-east-2"
$cluster = "cs4360-anomaly-cluster"
$lambda = "cs4360-anomaly-backend-proxy"

$existing = aws ecs list-tasks --cluster $cluster --region $region | ConvertFrom-Json

if ($LASTEXITCODE -ne 0 -or $existing.taskArns.Count -gt 0) {
    throw "Unable to verify that the cluster is idle."
}

$launch = aws ecs run-task `
    --cluster $cluster `
    --task-definition cs4360-anomaly-backend:2 `
    --launch-type FARGATE `
    --count 1 `
    --network-configuration file://deployment/aws/config/ecs-backend-network.json `
    --region $region | ConvertFrom-Json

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

aws lambda update-function-configuration `
    --function-name $lambda `
    --environment "Variables={BACKEND_PRIVATE_IP=$privateIp}" `
    --region $region

aws lambda wait function-updated --function-name $lambda --region $region
```

Check that the backend is healthy before accessing the APIs:

```powershell
aws ecs describe-tasks --cluster $cluster --tasks $taskArn --region $region --query "tasks[0].{Status:lastStatus,Health:healthStatus}"
```

Wait until Status is RUNNING and Health is HEALTHY.

### Step 5 — Demonstrate REST and WebSocket APIs

```powershell
@"
import json
import urllib.request
import boto3
import websocket
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

region = "us-east-2"
credentials = boto3.Session(region_name=region).get_credentials().get_frozen_credentials()

rest = "https://us7nrdubc9.execute-api.us-east-2.amazonaws.com/dev"
ws_url = "wss://fc35hzqbi6.execute-api.us-east-2.amazonaws.com/dev"

def headers(url):
    request = AWSRequest(method="GET", url=url)
    SigV4Auth(credentials, "execute-api", region).add_auth(request)
    return dict(request.headers.items())

print("REST API")
for path in [
    "/health",
    "/datasets",
    "/models?dataset=nslkdd",
    "/models?dataset=cicids2017",
    "/summary?dataset=cicids2017&model=agent",
    "/investigations?dataset=cicids2017&model=agent&limit=3"
]:
    url = rest + path
    request = urllib.request.Request(url, headers=headers(url))
    with urllib.request.urlopen(request, timeout=35) as response:
        print(path, response.status)
        print(response.read().decode())

print("WebSocket API")
signed = headers(ws_url.replace("wss://", "https://"))
ws = websocket.create_connection(
    ws_url,
    header=signed,
    timeout=35
)

try:
    for payload in [
        {"action": "getHealth"},
        {"action": "getDatasets"},
        {"action": "getModels", "dataset": "nslkdd"},
        {"action": "getModels", "dataset": "cicids2017"},
        {"action": "getSummary", "dataset": "cicids2017", "model": "agent"},
        {"action": "getInvestigations", "dataset": "cicids2017", "model": "agent", "limit": 3}
    ]:
        ws.send(json.dumps(payload))
        print(ws.recv())
finally:
    ws.close()
"@ | .\.venv\Scripts\python.exe -
```

### Step 6 — Shut Down AWS

Always run these commands after the demonstration, even if an API request fails.

```powershell
aws ecs stop-task --cluster $cluster --task $taskArn --region $region

aws ecs wait tasks-stopped --cluster $cluster --tasks $taskArn --region $region

aws lambda update-function-configuration --function-name $lambda --environment "Variables={}" --region $region

aws lambda wait function-updated --function-name $lambda --region $region
```

Verify shutdown:

```powershell
aws ecs list-tasks --cluster $cluster --region $region

aws lambda get-function-configuration --function-name $lambda --region $region --query Environment
```

There should be no running tasks and no backend IP configured.

AWS usage may incur charges. Never leave the backend running.

The cloud demonstration uses authenticated REST and WebSocket requests.
The browser dashboard currently uses the local backend.

---
## Additional Documentation

- [AWS Deployment](deployment/aws/DEPLOYMENT.md)
- [AWS Operations](deployment/aws/OPERATIONS.md)
- [AWS Security](deployment/aws/SECURITY.md)
- [Combined V2 Integration](deployment/aws/INTEGRATION_V2.md)

The project demonstrates anomaly detection using recorded network
traffic rather than live packet capture.

