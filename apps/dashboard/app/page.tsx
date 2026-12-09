import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight, Database } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";

export const metadata: Metadata = { title: "Overview" };

export default function OverviewPage() {
  return (
    <>
      <header className="page-heading">
        <h1>Overview</h1>
        <p>Your personal health dashboard.</p>
      </header>
      <Card>
        <CardHeader>
          <span className="panel-icon" aria-hidden="true"><Database size={22} /></span>
          <CardTitle>Data management</CardTitle>
          <CardDescription>Check whether the local data service is ready.</CardDescription>
        </CardHeader>
        <CardContent>
          <Link className="action" href="/data-management" prefetch={false}>
            Check service status <ArrowUpRight size={16} aria-hidden="true" />
          </Link>
        </CardContent>
      </Card>
    </>
  );
}
