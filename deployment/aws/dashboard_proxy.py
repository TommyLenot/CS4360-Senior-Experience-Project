import json
import urllib.request
import urllib.error

import boto3
import websocket

from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

REGION = "us-east-2"

REST_URL = (
    "https://us7nrdubc9.execute-api.us-east-2.amazonaws.com/dev"
)

WS_URL = (
    "wss://fc35hzqbi6.execute-api.us-east-2.amazonaws.com/dev"
)

session = boto3.Session(region_name=REGION)

app = FastAPI(title="AWS Dashboard Proxy")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET"],
    allow_headers=["*"],
)

ROUTES = {
    "health": "getHealth",
    "datasets": "getDatasets",
    "models": "getModels",
    "summary": "getSummary",
    "alerts": "getAlerts",
    "traffic": "getTraffic",
    "investigations": "getInvestigations",
}


def signed_headers(url):
    credentials = session.get_credentials()

    if credentials is None:
        raise RuntimeError("AWS login required")

    request = AWSRequest(method="GET", url=url)

    SigV4Auth(
        credentials.get_frozen_credentials(),
        "execute-api",
        REGION,
    ).add_auth(request)

    return dict(request.headers.items())


def rest_request(path, query=""):
    url = f"{REST_URL}/{path}"

    if query:
        url += f"?{query}"

    request = urllib.request.Request(
        url,
        headers=signed_headers(url),
    )

    with urllib.request.urlopen(
        request, timeout=35
    ) as response:
        return response.read(), response.status


def websocket_request(action, parameters=None):
    headers = signed_headers(
        WS_URL.replace("wss://", "https://")
    )

    connection = websocket.create_connection(
        WS_URL,
        header=headers,
        timeout=35,
    )

    try:
        payload = dict(parameters or {})
        payload["action"] = action

        connection.send(json.dumps(payload))

        return json.loads(connection.recv())

    finally:
        connection.close()


@app.get("/aws-status")
def aws_status():
    result = {
        "backend": "AWS ECS Fargate",
        "rest": False,
        "websocket": False,
    }

    try:
        _, status = rest_request("health")
        result["rest"] = status == 200
    except Exception:
        pass

    try:
        response = websocket_request("getHealth")
        result["websocket"] = (
            response.get("statusCode") == 200
        )
    except Exception:
        pass

    return result


@app.get("/{path:path}")
def forward_request(path: str, request: Request):
    if path not in ROUTES:
        raise HTTPException(
            status_code=404,
            detail="Unsupported AWS endpoint",
        )

    try:
        # Retrieve investigation results through WebSocket.
        if path == "investigations":
            parameters = dict(request.query_params)

            if "limit" in parameters:
                parameters["limit"] = int(
                    parameters["limit"]
                )

            response = websocket_request(
                ROUTES[path],
                parameters,
            )

            return Response(
                content=json.dumps(response.get("data")),
                status_code=int(
                    response.get("statusCode", 502)
                ),
                media_type="application/json",
            )

        # Retrieve other dashboard data through REST.
        body, status = rest_request(
            path,
            request.url.query,
        )

        return Response(
            content=body,
            status_code=status,
            media_type="application/json",
        )

    except urllib.error.HTTPError as error:
        return Response(
            content=error.read(),
            status_code=error.code,
            media_type="application/json",
        )

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=str(error),
        )