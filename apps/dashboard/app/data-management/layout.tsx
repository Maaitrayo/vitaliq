import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Database } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";

export const metadata: Metadata = { title: "Data management" };

export default function DataManagementLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <header className="page-heading">
        <h1>Data management</h1>
        <p>Check the service that reads your imported data.</p>
      </header>
      <Card>
        <CardHeader>
          <span className="panel-icon" aria-hidden="true"><Database size={22} /></span>
          <CardTitle>Local data service</CardTitle>
        </CardHeader>
        <CardContent><div role="status">{children}</div></CardContent>
      </Card>
    </>
  );
}
