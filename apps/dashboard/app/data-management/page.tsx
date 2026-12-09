import type { Metadata } from "next";
import Link from "next/link";
import { CircleAlert, CircleCheck, Database, RefreshCw } from "lucide-react";
import { ImportStatus } from "../../components/import-status";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { getImportHistory, isIdParameter } from "../../lib/backend-api";
import { backendReadiness } from "../../lib/backend-readiness";
import { formatImportTime } from "../../lib/local-day";

export const metadata: Metadata = { title: "Data management" };

export default async function DataManagementPage({ searchParams }: {
  searchParams: Promise<{ before_id?: string | string[] }>;
}) {
  const { before_id: beforeId } = await searchParams;
  const validCursor = beforeId === undefined || isIdParameter(beforeId);
  const [status, history] = await Promise.all([
    backendReadiness(),
    validCursor ? getImportHistory(beforeId) : null,
  ]);
  const ready = status === "ready";
  const data = history?.kind === "ok" ? history.data : null;

  return (
    <>
      <header className="page-heading">
        <h1>Data management</h1>
        <p>Review import activity and local service status.</p>
      </header>
      <div className="dashboard-grid">
        <Card>
          <CardHeader>
            <span className="panel-icon" aria-hidden="true"><Database size={22} /></span>
            <CardTitle>Local data service</CardTitle>
          </CardHeader>
          <CardContent>
            <div role="status">
              <p className="status" data-state={status}>
                {ready ? <CircleCheck size={18} aria-hidden="true" /> : <CircleAlert size={18} aria-hidden="true" />}
                {ready ? "Ready" : "Unavailable"}
              </p>
              <p className="message">
                {ready
                  ? "The service can read the local database."
                  : "Check that the local API and PostgreSQL are running, then check again."}
              </p>
            </div>
            <form action="/data-management" method="get">
              {isIdParameter(beforeId) && <input type="hidden" name="before_id" value={beforeId} />}
              <button className="action" type="submit">
                Check again <RefreshCw size={16} aria-hidden="true" />
              </button>
            </form>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Import history</CardTitle></CardHeader>
          <CardContent>
            {!validCursor && <p className="message">This history page is invalid.</p>}
            {validCursor && !data && <p className="message">Import history is unavailable.</p>}
            {data?.runs.length === 0 && <p className="message">No import runs on this page.</p>}
            {data && data.runs.length > 0 && (
              <ul className="history-list">
                {data.runs.map(({ staging, promotion }) => (
                  <li key={staging.id}>
                    <Link className="text-action" href={`/data-management/imports/${staging.id}`} prefetch={false}>
                      View report for run #{staging.id}
                    </Link>
                    <p className="message"><time dateTime={staging.started_at}>{formatImportTime(staging.started_at)}</time></p>
                    <ImportStatus attempt={promotion ?? staging} phase={promotion ? "promotion" : "staging"} awaitingPublication />
                  </li>
                ))}
              </ul>
            )}
            {(beforeId !== undefined || data?.next_before_id) && (
              <div className="inline-actions">
                {beforeId !== undefined && <Link className="action action-secondary" href="/data-management" prefetch={false}>Newest runs</Link>}
                {data?.next_before_id && (
                  <Link className="action action-secondary" href={`/data-management?before_id=${data.next_before_id}`} prefetch={false}>Older runs</Link>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </>
  );
}
