import { useEffect, useState } from "react";

export default function AwsStatus() {
  const [status, setStatus] = useState(null);

  const enabled = import.meta.env.VITE_AWS_MODE === "true";

  useEffect(() => {
    if (!enabled) return;

    const checkStatus = async () => {
      try {
        const base = import.meta.env.VITE_API_URL
          || "http://127.0.0.1:8000";

        const response = await fetch(`${base}/aws-status`);

        if (!response.ok) throw new Error("Unavailable");

        setStatus(await response.json());
      } catch {
        setStatus({
          rest: false,
          websocket: false
        });
      }
    };

    checkStatus();

    const timer = setInterval(checkStatus, 30000);

    return () => clearInterval(timer);
  }, [enabled]);

  if (!enabled) return null;

  const indicator = (connected) => ({
    color: connected ? "#22c55e" : "#ef4444",
    fontWeight: "bold"
  });

  return (
    <div style={{
      background: "#142438",
      color: "#ffffff",
      padding: "12px 20px",
      borderBottom: "1px solid #334155",
      display: "flex",
      alignItems: "center",
      gap: "24px",
      flexWrap: "wrap",
      fontSize: "14px"
    }}>
      <strong>AWS Cloud Deployment</strong>

      <span>Region: us-east-2</span>

      <span>
        REST API:{" "}
        <span style={indicator(status?.rest)}>
          {!status ? "Connecting..." :
            status.rest ? "Connected" : "Disconnected"}
        </span>
      </span>

      <span>
        WebSocket API:{" "}
        <span style={indicator(status?.websocket)}>
          {!status ? "Connecting..." :
            status.websocket ? "Connected" : "Disconnected"}
        </span>
      </span>

      <span>Backend: ECS Fargate</span>
    </div>
  );
}