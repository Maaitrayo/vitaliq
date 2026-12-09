import { CircleAlert, CircleCheck, Clock3, PackageCheck } from "lucide-react";
import type { LatestAttempt } from "../lib/backend-api";

const states = {
  running: { label: "Processing", tone: "pending", Icon: Clock3 },
  failed: { label: "Failed", tone: "unavailable", Icon: CircleAlert },
  staged: { label: "Staged", tone: "ready", Icon: PackageCheck },
  succeeded: { label: "Published", tone: "ready", Icon: CircleCheck },
};

export function ImportStatus({ attempt, phase, awaitingPublication }: Pick<LatestAttempt, "attempt" | "phase"> & {
  awaitingPublication?: boolean;
}) {
  const key = attempt.status === "succeeded" && phase === "staging" ? "staged" : attempt.status;
  const { label, tone, Icon } = states[key];
  const waiting = key === "staged" && awaitingPublication;

  return (
    <span className="status" data-state={waiting ? "pending" : tone}>
      <Icon size={18} aria-hidden="true" />{waiting ? "Staged · awaiting publication" : label}
    </span>
  );
}
