import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export function App() {
  const [apiStatus, setApiStatus] = useState<string>("checking...");

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((res) => res.json())
      .then((data) => setApiStatus(data.status ?? "ok"))
      .catch(() => setApiStatus("offline"));
  }, []);

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 860, margin: "2rem auto", padding: "0 1rem" }}>
      <h1>MarginGuard — AI Vendor Bill Audit</h1>
      <p>
        Backend API status: <strong>{apiStatus}</strong>
      </p>
      <section style={{ marginTop: "1.5rem", padding: "1rem", border: "1px dashed #ccc", borderRadius: 8 }}>
        <h2>Closing-Time Bill Capture (PWA)</h2>
        <p>Upload 10–20 vendor bill photos here to detect price hikes, duplicate bills, math errors, and GST mismatches.</p>
        <input type="file" accept="image/*,application/pdf" multiple />
      </section>
    </main>
  );
}

export default App;
