import { getReadiness } from "./backend-api";

type Readiness = "ready" | "unavailable";

export async function backendReadiness(): Promise<Readiness> {
  return (await getReadiness()).kind === "ok" ? "ready" : "unavailable";
}
