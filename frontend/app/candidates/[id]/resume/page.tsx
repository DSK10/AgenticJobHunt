"use client";

import { useParams, useSearchParams, useRouter } from "next/navigation";
import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApprovalGate } from "@/components/ApprovalGate";
import { ResumeDiff } from "@/components/ResumeDiff";
import { MarkdownContent } from "@/components/MarkdownContent";
import { RunProgress } from "@/components/RunProgress";
import { api, streamRunEvents, type ResumeVersion, type Run } from "@/lib/api";
import { findRunForGate, pickActiveRun } from "@/lib/runs";
import { cn } from "@/lib/utils";
import { ArrowLeft, Loader2, History } from "lucide-react";

export default function ResumePage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const router = useRouter();
  const candidateId = params.id as string;
  const runIdParam = searchParams.get("run");

  const [versions, setVersions] = useState<ResumeVersion[]>([]);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [run, setRun] = useState<Run | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [acceptVersion, setAcceptVersion] = useState(false);
  const [requestChanges, setRequestChanges] = useState(false);
  const [proceedToHunt, setProceedToHunt] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [events, setEvents] = useState<Array<{ type: string; node?: string }>>([]);

  const loadData = useCallback(async () => {
    try {
      const [vers, runs] = await Promise.all([
        api.getResumeVersions(candidateId),
        api.getCandidateRuns(candidateId),
      ]);
      setVersions(vers);
      if (vers.length > 0) setSelectedIdx(vers.length - 1);

      const gateRun = findRunForGate(runs, 2);
      const activeRun = gateRun ?? pickActiveRun(runs, runIdParam);
      if (activeRun) setRun(activeRun);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load resume versions");
    } finally {
      setLoading(false);
    }
  }, [candidateId, runIdParam]);

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 4000);
    return () => clearInterval(interval);
  }, [loadData]);

  useEffect(() => {
    if (!run?.id) return;
    return streamRunEvents(run.id, (event) => {
      setEvents((prev) => [...prev, event as { type: string; node?: string }]);
      if (["completed", "awaiting_decision", "node_completed"].includes(event.type as string)) {
        loadData();
      }
      if (event.type === "completed") {
        router.push(`/candidates/${candidateId}/jobs?run=${run.id}`);
      }
    });
  }, [run?.id, candidateId, router, loadData]);

  const handleSubmitGate2 = async () => {
    let targetRun = run;
    try {
      const runs = await api.getCandidateRuns(candidateId);
      targetRun = findRunForGate(runs, 2) ?? pickActiveRun(runs, runIdParam) ?? run;
    } catch {
      /* use cached run */
    }

    if (!targetRun) {
      setError("No run found.");
      return;
    }
    if (targetRun.status !== "awaiting_gate2") {
      setError(
        `This run is "${targetRun.status}" — not waiting for resume approval. Refresh or open the correct run.`
      );
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await api.submitDecision(targetRun.id, {
        gate: 2,
        accept_version: acceptVersion,
        request_changes: requestChanges,
        proceed_to_hunt: proceedToHunt,
        feedback,
      });
      setRun({ ...targetRun, status: "processing_decisions" });
      if (proceedToHunt || acceptVersion) {
        router.push(`/candidates/${candidateId}/jobs?run=${targetRun.id}`);
      } else if (requestChanges) {
        await loadData();
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to submit decision");
    } finally {
      setSubmitting(false);
    }
  };

  const selected = versions[selectedIdx];
  const previous = selectedIdx > 0 ? versions[selectedIdx - 1] : null;
  const showGate2 = run?.status === "awaiting_gate2";

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link href={`/candidates/${candidateId}/report`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="w-4 h-4 mr-1" /> Back to Report
          </Button>
        </Link>
        <div>
          <h1 className="text-2xl font-bold">Resume Versions</h1>
          <p className="text-sm text-muted-foreground">
            Review AI-improved resume versions with full history.
          </p>
        </div>
      </div>

      {run && (
        <RunProgress currentNode={run.current_node} status={run.status} events={events} />
      )}

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {versions.length === 0 ? (
        <Card className="border-dashed">
          <CardContent className="py-12 text-center">
            <History className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-muted-foreground">
              No improved resume versions yet. Approve auto-improve on the report page.
            </p>
            <Link href={`/candidates/${candidateId}/report`}>
              <Button className="mt-4">Go to Report</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[240px_1fr]">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Version History</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <ul>
                {versions.map((v, idx) => (
                  <li key={v.id}>
                    <button
                      onClick={() => setSelectedIdx(idx)}
                      className={cn(
                        "w-full text-left px-4 py-3 border-b text-sm transition-colors",
                        idx === selectedIdx
                          ? "bg-blue-50 border-l-4 border-l-blue-500 font-medium"
                          : "hover:bg-gray-50"
                      )}
                    >
                      <div>Version {v.version_no}</div>
                      <div className="text-xs text-muted-foreground">
                        {new Date(v.created_at).toLocaleString()}
                      </div>
                      {v.accepted && (
                        <span className="text-xs text-green-600 font-medium">Accepted</span>
                      )}
                    </button>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          <div className="space-y-4">
            {selected && previous ? (
              <ResumeDiff oldValue={previous.content_md} newValue={selected.content_md} />
            ) : selected ? (
              <Card>
                <CardHeader>
                  <CardTitle>Version {selected.version_no}</CardTitle>
                </CardHeader>
                <CardContent className="bg-white">
                  <MarkdownContent content={selected.content_md} />
                </CardContent>
              </Card>
            ) : null}

            {showGate2 && run && (
              <ApprovalGate
                gate={2}
                acceptVersion={acceptVersion}
                requestChanges={requestChanges}
                proceedToHunt={proceedToHunt}
                feedback={feedback}
                onAcceptVersionChange={setAcceptVersion}
                onRequestChangesChange={setRequestChanges}
                onProceedToHuntChange={setProceedToHunt}
                onFeedbackChange={setFeedback}
                onSubmit={handleSubmitGate2}
                loading={submitting}
              />
            )}
          </div>
        </div>
      )}
    </div>
  );
}
