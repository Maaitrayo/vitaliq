import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { ImportStatus } from "../../../../components/import-status";
import { Card, CardContent, CardHeader, CardTitle } from "../../../../components/ui/card";
import { getImportDetail, isIdParameter } from "../../../../lib/backend-api";
import { formatImportTime } from "../../../../lib/local-day";

export const metadata: Metadata = { title: "Import report" };

function CountsCard({ title, counts, empty }: {
  title: string;
  counts: Record<string, number> | null;
  empty: string;
}) {
  const rows = Object.entries(counts ?? {});
  return (
    <Card>
      <CardHeader><CardTitle>{title}</CardTitle></CardHeader>
      <CardContent>
        {rows.length === 0 ? <p className="message">{empty}</p> : (
          <dl className="data-list report-counts">
            {rows.map(([label, count]) => (
              <div key={label}><dt>{label.replaceAll("_", " ")}</dt><dd>{count.toLocaleString()}</dd></div>
            ))}
          </dl>
        )}
      </CardContent>
    </Card>
  );
}

export default async function ImportReport({ params }: { params: Promise<{ runId: string }> }) {
  const { runId } = await params;
  const result = await getImportDetail(runId);

  return (
    <>
      <Link className="text-action" href="/data-management" prefetch={false}>
        <ArrowLeft size={16} aria-hidden="true" /> Back to data management
      </Link>
      <header className="page-heading">
        <h1>Import report</h1>
        {isIdParameter(runId) && <p>Run #{runId}</p>}
      </header>
      {result.kind !== "ok" ? (
        <p className="message">{result.kind === "missing" ? "Import report not found." : "Import report is unavailable."}</p>
      ) : (
        <>
          <div className="report-summary">
            <dl className="status-list">
              <div>
                <dt>Staging</dt>
                <dd>
                  <ImportStatus attempt={result.data.staging} phase="staging" />
                  <p className="message">
                    Started <time dateTime={result.data.staging.started_at}>{formatImportTime(result.data.staging.started_at)}</time>
                  </p>
                </dd>
              </div>
              <div>
                <dt>Promotion</dt>
                <dd>
                  {result.data.promotion ? (
                    <>
                      <ImportStatus attempt={result.data.promotion} phase="promotion" />
                      {result.data.promotion.finished_at && (
                        <p className="message">
                          Finished <time dateTime={result.data.promotion.finished_at}>{formatImportTime(result.data.promotion.finished_at)}</time>
                        </p>
                      )}
                    </>
                  ) : <p className="message">No promotion attempt yet.</p>}
                  {result.data.promotion_error && (
                    <p className="message">{result.data.promotion_error === "interrupted" ? "Promotion was interrupted." : "Promotion failed."}</p>
                  )}
                </dd>
              </div>
            </dl>
          </div>
          <div className="dashboard-grid">
            <CountsCard title="Staged counts" counts={result.data.staged_counts} empty="Staged counts are available after successful staging." />
            <CountsCard title="Promotion results" counts={result.data.promotion_counts} empty="No promotion counts reported." />
            <CountsCard title="Staging issues" counts={result.data.staging_issues} empty="No staging issues reported." />
            <CountsCard title="Promotion rejections" counts={result.data.promotion_rejections} empty="No promotion rejections reported." />
          </div>
        </>
      )}
    </>
  );
}
