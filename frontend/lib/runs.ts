import type { Run } from "./api";

const PREFERRED_STATUSES = [
  "awaiting_gate1",
  "awaiting_gate2",
  "running",
  "pending",
  "processing_decisions",
  "starting",
] as const;

/** Pick the run the UI should track (actionable run beats latest completed). */
export function pickActiveRun(runs: Run[], runIdParam?: string | null): Run | undefined {
  if (!runs.length) return undefined;

  if (runIdParam) {
    const match = runs.find((r) => r.id === runIdParam);
    if (match) return match;
  }

  for (const status of PREFERRED_STATUSES) {
    const found = runs.find((r) => r.status === status);
    if (found) return found;
  }

  return runs[0];
}

export function findRunForGate(runs: Run[], gate: 1 | 2): Run | undefined {
  return runs.find((r) => r.status === `awaiting_gate${gate}`);
}
