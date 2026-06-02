"use client";

import { useParams, useSearchParams, useRouter } from "next/navigation";
import { useEffect, useState, useCallback, useRef } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApprovalGate } from "@/components/ApprovalGate";
import { RunProgress } from "@/components/RunProgress";
import { SupplementProfileForm } from "@/components/SupplementProfileForm";
import { api, streamRunEvents, type Report, type Run } from "@/lib/api";
import { findRunForGate, pickActiveRun } from "@/lib/runs";
import { ScoreBadge } from "@/components/ScoreBadge";
import { ArrowLeft, Loader2, CheckCircle, AlertCircle } from "lucide-react";

export default function ReportPage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const router = useRouter();
  const candidateId = params.id as string;
  const runIdParam = searchParams.get("run");

  const [report, setReport] = useState<Report | null>(null);
  const [run, setRun] = useState<Run | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [approveImprove, setApproveImprove] = useState(false);
  const [approveHunt, setApproveHunt] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [events, setEvents] = useState<Array<{ type: string; node?: string }>>([]);
  const [apiUnreachable, setApiUnreachable] = useState(false);
  const [decisionMessage, setDecisionMessage] = useState<string | null>(null);
  const runStatusRef = useRef<string | undefined>();
  const hasReportRef = useRef(false);

  runStatusRef.current = run?.status;
  hasReportRef.current = !!report;

  const loadData = useCallback(async () => {
    try {
      const runs = await api.getCandidateRuns(candidateId);
      const gateRun = findRunForGate(runs, 1);
      const activeRun = gateRun ?? pickActiveRun(runs, runIdParam);
      if (activeRun) setRun(activeRun);

      try {
        const reportData = await api.getReport(candidateId);
        setReport(reportData);
        setError(null);
        setApiUnreachable(false);
      } catch (e) {
        if (e instanceof Error && e.message.includes("404")) {
          if (activeRun?.status === "failed") {
            setError("Analysis failed. Restart the API if needed, then retry from intake.");
          } else if (activeRun?.status === "pending") {
            setError(
              "Analysis never started (stuck on pending). Restart the API server, then submit intake again."
            );
          } else if (activeRun?.status === "running") {
            setError("Analysis in progress…");
          } else {
            setError("Report not ready yet. Waiting for analysis to finish…");
          }
        } else {
          setError(e instanceof Error ? e.message : "Failed to load report");
        }
      }
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Failed to load run status";
      if (msg.includes("Cannot reach the API")) {
        setApiUnreachable(true);
        setError(msg);
      } else {
        setError(msg);
      }
    } finally {
      setLoading(false);
    }
  }, [candidateId, runIdParam]);

  useEffect(() => {
    loadData();
    const interval = setInterval(() => {
      const status = runStatusRef.current;
      const hasReport = hasReportRef.current;
      const stillRunning =
        status === "pending" ||
        status === "running" ||
        (!hasReport && status !== "failed");
      if (stillRunning || (!hasReport && !status)) loadData();
    }, 5000);
    return () => clearInterval(interval);
  }, [loadData]);

  useEffect(() => {
    if (!run?.id) return;
    const status = run.status;
    if (
      status === "completed" ||
      status === "failed" ||
      (status?.startsWith("awaiting_gate") && report)
    ) {
      return;
    }
    const unsub = streamRunEvents(
      run.id,
      (event) => {
        setEvents((prev) => [...prev, event as { type: string; node?: string }]);
        if (event.type === "completed" || event.type === "awaiting_decision") {
          loadData();
        }
        if (event.type === "awaiting_decision" && event.gate === 2) {
          router.push(`/candidates/${candidateId}/resume?run=${run.id}`);
        }
      },
      () => setApiUnreachable(true)
    );
    return unsub;
  }, [run?.id, run?.status, report, candidateId, router, loadData]);

  const handleSubmitGate1 = async () => {
    setDecisionMessage(null);
    let targetRun = run;
    try {
      const runs = await api.getCandidateRuns(candidateId);
      targetRun = findRunForGate(runs, 1) ?? pickActiveRun(runs, runIdParam) ?? run;
    } catch {
      /* use cached run */
    }

    if (!targetRun) {
      setError("No run found. Submit intake first.");
      return;
    }
    if (targetRun.status !== "awaiting_gate1") {
      setError(
        `This run is "${targetRun.status}" — approval was already submitted or the run finished. Refresh the page.`
      );
      return;
    }

    setSubmitting(true);
    try {
      await api.submitDecision(targetRun.id, {
        gate: 1,
        approve_improve: approveImprove,
        approve_hunt: approveHunt,
      });
      setRun({ ...targetRun, status: "processing_decisions" });
      setDecisionMessage("Decision submitted. The agent is continuing…");

      if (approveImprove) {
        router.push(`/candidates/${candidateId}/resume?run=${targetRun.id}`);
      } else if (approveHunt) {
        router.push(`/candidates/${candidateId}/jobs?run=${targetRun.id}`);
      } else {
        await loadData();
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to submit decision");
    } finally {
      setSubmitting(false);
    }
  };

  const showGate1 = run?.status === "awaiting_gate1";

  const handleReanalysisStarted = useCallback(
    async (newRunId: string) => {
      setReport(null);
      setError(null);
      setEvents([]);
      setApiUnreachable(false);
      router.replace(`/candidates/${candidateId}/report?run=${newRunId}`);
      try {
        const newRun = await api.getRun(newRunId);
        setRun(newRun);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Failed to load run");
      }
      setLoading(false);
    },
    [candidateId, router]
  );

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
        <Link href="/">
          <Button variant="ghost" size="sm">
            <ArrowLeft className="w-4 h-4 mr-1" /> Back
          </Button>
        </Link>
        <div>
          <h1 className="text-2xl font-bold">Profile Analysis Report</h1>
          {run && (
            <p className="text-sm text-muted-foreground">
              Run status: <span className="font-medium">{run.status}</span>
            </p>
          )}
        </div>
      </div>

      {run && (
        <RunProgress currentNode={run.current_node} status={run.status} events={events} />
      )}

      {error && !report && (
        <Card className={run?.status === "failed" ? "border-red-200" : "border-amber-200"}>
          <CardContent className="py-8 text-center">
            {run?.status === "failed" ? (
              <AlertCircle className="w-8 h-8 mx-auto text-red-600 mb-4" />
            ) : (
              <Loader2 className="w-8 h-8 animate-spin mx-auto text-amber-600 mb-4" />
            )}
            <p className="text-muted-foreground">{error}</p>
            {apiUnreachable && (
              <Button className="mt-4" variant="outline" onClick={() => loadData()}>
                Retry connection
              </Button>
            )}
            {run?.status === "failed" && (
              <Link href={`/candidates/${candidateId}/intake`}>
                <Button className="mt-4">Retry profile analysis</Button>
              </Link>
            )}
            {run?.status === "pending" && (
              <p className="text-sm text-muted-foreground mt-2">
                Run never started — restart the API server, then submit intake again.
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {error && report && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm" role="alert">
          {error}
        </div>
      )}

      {report && (
        <>
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-green-700">
                  <CheckCircle className="w-5 h-5" /> Strengths
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {report.strengths.map((s, i) => (
                    <li key={i} className="flex items-start gap-2 text-sm">
                      <span className="text-green-500 mt-0.5">+</span>
                      {s}
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-amber-700">
                  <AlertCircle className="w-5 h-5" /> Weaknesses
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {report.weaknesses.map((w, i) => (
                    <li key={i} className="flex items-start gap-2 text-sm">
                      <span className="text-amber-500 mt-0.5">−</span>
                      {w}
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          </div>

          <SupplementProfileForm
            candidateId={candidateId}
            onReanalysisStarted={handleReanalysisStarted}
          />

          <Card>
            <CardHeader>
              <CardTitle>Recommended Roles (Priority Order)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {report.role_priorities.map((role) => (
                  <div
                    key={role.priority}
                    className="flex items-start justify-between gap-4 p-4 rounded-lg border bg-white"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-lg font-bold text-blue-600">#{role.priority}</span>
                        <span className="font-semibold">{role.role}</span>
                        <span className="text-sm text-muted-foreground">({role.seniority})</span>
                      </div>
                      <p className="text-sm text-muted-foreground mt-1">{role.rationale}</p>
                    </div>
                    <ScoreBadge score={role.fit_score} size="sm" />
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {report.recommendations.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Recommendations</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-1 text-sm">
                  {report.recommendations.map((r, i) => (
                    <li key={i}>• {r}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}

          {decisionMessage && (
            <div className="p-3 rounded-lg bg-blue-50 border border-blue-200 text-blue-800 text-sm">
              {decisionMessage}
            </div>
          )}

          {showGate1 && run && (
            <ApprovalGate
              gate={1}
              approveImprove={approveImprove}
              approveHunt={approveHunt}
              onApproveImproveChange={setApproveImprove}
              onApproveHuntChange={setApproveHunt}
              onSubmit={handleSubmitGate1}
              loading={submitting}
            />
          )}

          {!showGate1 && report && (
            <p className="text-sm text-muted-foreground">
              {run?.status === "awaiting_gate2"
                ? "Resume improvement is in progress — review it on the Resume page."
                : run?.status === "completed"
                  ? "This analysis run is complete. Use the links below or start a new intake to run again."
                  : null}
            </p>
          )}

          {!showGate1 && run?.status === "completed" && (
            <div className="flex gap-3">
              <Link href={`/candidates/${candidateId}/resume`}>
                <Button variant="outline">View Resume Versions</Button>
              </Link>
              <Link href={`/candidates/${candidateId}/jobs`}>
                <Button>View Job Matches</Button>
              </Link>
            </div>
          )}
        </>
      )}
    </div>
  );
}
