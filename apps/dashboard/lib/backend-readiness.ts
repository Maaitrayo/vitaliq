type Readiness = "ready" | "unavailable";

export async function backendReadiness(): Promise<Readiness> {
  const port = process.env.VITALIQ_API_PORT || "8000";
  if (!/^\d{1,5}$/.test(port) || Number(port) < 1 || Number(port) > 65535) {
    return "unavailable";
  }

  try {
    const response = await fetch(`http://127.0.0.1:${port}/ready`, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
    if (response.ok) {
      const payload: { status?: unknown } | null = await response.json();
      if (payload?.status === "ready") return "ready";
    }
  } catch {
    // Keep connection and upstream response details out of the dashboard.
    return "unavailable";
  }

  return "unavailable";
}
