"use client";

import { cn } from "@/lib/utils";
import { CheckCircle2, Circle, Loader2 } from "lucide-react";

const STEPS = [
  { id: "ingest", label: "Ingest Profile" },
  { id: "analyze", label: "Analyze" },
  { id: "strategize", label: "Strategy" },
  { id: "report", label: "Report" },
  { id: "gate1", label: "Your Approval" },
  { id: "improve", label: "Improve Resume" },
  { id: "gate2", label: "Review Resume" },
  { id: "discover", label: "Find Jobs" },
  { id: "match", label: "Match Score" },
];

interface RunProgressProps {
  currentNode: string | null;
  status: string;
  events: Array<{ type: string; node?: string }>;
}

export function RunProgress({ currentNode, status, events }: RunProgressProps) {
  const completedNodes = new Set(
    events.filter((e) => e.type === "node_completed" && e.node).map((e) => e.node!)
  );

  const isWaiting = status.startsWith("awaiting_gate");
  const isDone = status === "completed";
  const isFailed = status === "failed";
  const isActive =
    status === "running" || status === "starting" || status === "pending";

  return (
    <div className="w-full">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-medium text-muted-foreground">Pipeline Progress</span>
        <span
          className={cn(
            "text-xs px-2 py-1 rounded-full font-medium",
            isDone && "bg-green-100 text-green-700",
            isWaiting && "bg-amber-100 text-amber-700",
            isFailed && "bg-red-100 text-red-700",
            isActive && "bg-blue-100 text-blue-700",
            !isDone && !isWaiting && !isFailed && !isActive && "bg-gray-100 text-gray-600"
          )}
        >
          {status.replace(/_/g, " ")}
        </span>
      </div>
      <div className="flex flex-wrap gap-2">
        {STEPS.map((step) => {
          const done = completedNodes.has(step.id);
          const active =
            currentNode === step.id ||
            (step.id === "ingest" && (currentNode === "starting" || currentNode === "pipeline"));
          return (
            <div
              key={step.id}
              className={cn(
                "flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-full border",
                done && "bg-green-50 border-green-200 text-green-700",
                active && !done && "bg-blue-50 border-blue-300 text-blue-700",
                !done && !active && "bg-white border-gray-200 text-gray-500"
              )}
            >
              {done ? (
                <CheckCircle2 className="w-3.5 h-3.5" />
              ) : active ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Circle className="w-3.5 h-3.5" />
              )}
              {step.label}
            </div>
          );
        })}
      </div>
    </div>
  );
}
