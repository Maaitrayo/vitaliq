import { CircleAlert, CircleCheck, RefreshCw } from "lucide-react";
import { backendReadiness } from "../../lib/backend-readiness";

export default async function DataManagementPage() {
  const status = await backendReadiness();
  const ready = status === "ready";

  return (
    <>
      <p className="status" data-state={status}>
        {ready ? <CircleCheck size={18} aria-hidden="true" /> : <CircleAlert size={18} aria-hidden="true" />}
        {ready ? "Ready" : "Unavailable"}
      </p>
      <p className="message">
        {ready
          ? "The service can read the local database."
          : "Check that the local API and PostgreSQL are running, then check again."}
      </p>
      <form action="/data-management" method="get">
        <button className="action" type="submit">
          Check again <RefreshCw size={16} aria-hidden="true" />
        </button>
      </form>
    </>
  );
}
