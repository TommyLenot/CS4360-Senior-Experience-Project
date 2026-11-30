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

Requires authorized access to the project's existing AWS account.
Cloning the repository does not grant AWS permissions.

### Install AWS Testing Dependencies

```powershell
python -m pip install boto3 botocore awscrt websocket-client
```

### Authenticate

```powershell
aws login --region us-east-2
aws sts get-caller-identity
```

### Run Cloud Demonstration

From the project root:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File deployment/aws/tests/test-cloud-end-to-end.ps1
```

The cloud testing script is designed to:

- Start the ECS Fargate backend.
- Connect Lambda to the backend.
- Execute authenticated REST and WebSocket requests.
- Stop the ECS task and clear the Lambda backend configuration.

Do not forcibly close the terminal during testing.

### AWS REST API

Base URL:

https://us7nrdubc9.execute-api.us-east-2.amazonaws.com/dev

Available GET endpoints:

- /health
- /datasets
- /models
- /summary
- /alerts
- /traffic
- /investigations

### AWS WebSocket API

Endpoint:

wss://fc35hzqbi6.execute-api.us-east-2.amazonaws.com/dev

Available actions:

- getHealth
- getDatasets
- getModels
- getSummary
- getAlerts
- getTraffic
- getInvestigations

Both APIs require AWS IAM authentication.

### Verify AWS Shutdown

```powershell
aws ecs list-tasks --cluster cs4360-anomaly-cluster --desired-status RUNNING --region us-east-2 --no-cli-pager

aws ecs list-services --cluster cs4360-anomaly-cluster --region us-east-2 --no-cli-pager

aws lambda get-function-configuration --function-name cs4360-anomaly-backend-proxy --region us-east-2 --query Environment --no-cli-pager
```

There should be no running ECS tasks or services, and no
BACKEND_PRIVATE_IP configured in Lambda.

AWS usage may incur charges. Do not leave the backend running.

The AWS demonstration uses authenticated API requests rather than
the local dashboard.

---

## Additional Documentation

- [AWS Deployment](deployment/aws/DEPLOYMENT.md)
- [AWS Operations](deployment/aws/OPERATIONS.md)
- [AWS Security](deployment/aws/SECURITY.md)
- [Combined V2 Integration](deployment/aws/INTEGRATION_V2.md)

The project demonstrates anomaly detection using recorded network
traffic rather than live packet capture.
