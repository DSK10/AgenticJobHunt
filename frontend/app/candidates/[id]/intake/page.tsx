"use client";

import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { RunProgress } from "@/components/RunProgress";
import { api, streamRunEvents } from "@/lib/api";
import { Upload, Loader2 } from "lucide-react";

function applyRunEvent(
  event: Record<string, unknown>,
  setters: {
    setEvents: React.Dispatch<React.SetStateAction<Array<{ type: string; node?: string }>>>;
    setCurrentNode: React.Dispatch<React.SetStateAction<string | null>>;
    setRunStatus: React.Dispatch<React.SetStateAction<string>>;
    setError: React.Dispatch<React.SetStateAction<string | null>>;
  }
) {
  const { setEvents, setCurrentNode, setRunStatus, setError } = setters;

  setEvents((prev) => [...prev, event as { type: string; node?: string }]);

  if (event.type === "connected") {
    if (event.status) setRunStatus(event.status as string);
    if (event.current_node) setCurrentNode(event.current_node as string);
  }
  if (event.type === "started") {
    setRunStatus("running");
    if (event.node) setCurrentNode(event.node as string);
  }
  if (event.type === "node_completed" && event.node) {
    setCurrentNode(event.node as string);
    if (event.status) setRunStatus(event.status as string);
  }
  if (event.type === "awaiting_decision") {
    setRunStatus(`awaiting_gate${event.gate}`);
  }
  if (event.type === "interrupted") {
    setRunStatus("awaiting_gate1");
  }
  if (event.type === "error") {
    setError(event.message as string);
    setRunStatus("failed");
  }
}

export default function IntakePage() {
  const params = useParams();
  const router = useRouter();
  const candidateId = params.id as string;

  const [resume, setResume] = useState<File | null>(null);
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [linkedinPaste, setLinkedinPaste] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [portfolioUrl, setPortfolioUrl] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [runId, setRunId] = useState<string | null>(null);
  const [runStatus, setRunStatus] = useState("pending");
  const [currentNode, setCurrentNode] = useState<string | null>(null);
  const [events, setEvents] = useState<Array<{ type: string; node?: string }>>([]);
  const [error, setError] = useState<string | null>(null);

  const eventSetters = { setEvents, setCurrentNode, setRunStatus, setError };

  const handleTerminalStatus = useCallback(
    (status: string, id: string) => {
      if (status === "awaiting_gate1" || status === "awaiting_gate2") {
        router.push(`/candidates/${candidateId}/report?run=${id}`);
      } else if (status === "completed") {
        router.push(`/candidates/${candidateId}/report?run=${id}`);
      }
    },
    [candidateId, router]
  );

  // Poll run status as fallback (SSE can miss events or connect late)
  useEffect(() => {
    if (!runId) return;

    const poll = async () => {
      try {
        const run = await api.getRun(runId);
        setRunStatus(run.status);
        setCurrentNode(run.current_node);

        if (run.status === "failed") {
          setError(
            run.error_message ||
              "Analysis failed. Check the API terminal logs, then retry."
          );
        }

        if (
          run.status.startsWith("awaiting_gate") ||
          run.status === "completed" ||
          run.status === "failed"
        ) {
          handleTerminalStatus(run.status, runId);
        }
      } catch {
        /* ignore transient poll errors */
      }
    };

    poll();
    const interval = setInterval(poll, 5000);
    return () => clearInterval(interval);
  }, [runId, handleTerminalStatus]);

  useEffect(() => {
    if (!runId) return;
    return streamRunEvents(runId, (event) => {
      applyRunEvent(event, eventSetters);
      if (event.type === "awaiting_decision") {
        handleTerminalStatus(`awaiting_gate${event.gate}`, runId);
      }
      if (event.type === "completed") {
        handleTerminalStatus("completed", runId);
      }
    });
  }, [runId, handleTerminalStatus]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resume) {
      setError("Please upload a resume (PDF or DOCX) before submitting.");
      return;
    }

    setSubmitting(true);
    setError(null);
    setEvents([]);

    const formData = new FormData();
    formData.append("resume", resume);
    formData.append("linkedin_url", linkedinUrl);
    formData.append("linkedin_paste", linkedinPaste);
    formData.append("github_url", githubUrl);
    formData.append("portfolio_url", portfolioUrl);

    try {
      const result = await api.submitIntake(candidateId, formData);
      setRunId(result.run_id);
      setRunStatus("running");
      setSubmitting(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Intake failed");
      setSubmitting(false);
    }
  };

  const isActive =
    runStatus === "running" ||
    runStatus === "starting" ||
    runStatus === "pending" ||
    runStatus === "processing_decisions";

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Profile Intake</h1>
        <p className="text-muted-foreground mt-1">
          Upload your resume and social profiles for AI analysis.
        </p>
      </div>

      {!runId ? (
        <Card>
          <CardHeader>
            <CardTitle>Your Details</CardTitle>
            <CardDescription>
              Resume is required. Social profiles improve analysis quality.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <Label htmlFor="resume">Resume (PDF or DOCX) *</Label>
                <div className="mt-1 flex items-center gap-3">
                  <Input
                    id="resume"
                    type="file"
                    accept=".pdf,.doc,.docx"
                    onChange={(e) => setResume(e.target.files?.[0] || null)}
                    required
                  />
                  {resume && (
                    <span className="text-sm text-muted-foreground truncate max-w-[200px]">
                      {resume.name}
                    </span>
                  )}
                </div>
              </div>

              <div>
                <Label htmlFor="linkedin_url">LinkedIn URL</Label>
                <Input
                  id="linkedin_url"
                  placeholder="https://linkedin.com/in/yourprofile"
                  value={linkedinUrl}
                  onChange={(e) => setLinkedinUrl(e.target.value)}
                />
              </div>

              <div>
                <Label htmlFor="linkedin_paste">LinkedIn About + Experience (paste)</Label>
                <Textarea
                  id="linkedin_paste"
                  placeholder="Paste your LinkedIn About section and key experience bullets..."
                  value={linkedinPaste}
                  onChange={(e) => setLinkedinPaste(e.target.value)}
                  rows={4}
                />
              </div>

              <div>
                <Label htmlFor="github_url">GitHub URL</Label>
                <Input
                  id="github_url"
                  placeholder="https://github.com/username"
                  value={githubUrl}
                  onChange={(e) => setGithubUrl(e.target.value)}
                />
              </div>

              <div>
                <Label htmlFor="portfolio_url">Portfolio Website</Label>
                <Input
                  id="portfolio_url"
                  placeholder="https://yourportfolio.com"
                  value={portfolioUrl}
                  onChange={(e) => setPortfolioUrl(e.target.value)}
                />
              </div>

              {error && (
                <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
                  {error}
                </div>
              )}

              <Button type="submit" disabled={submitting} className="w-full">
                {submitting ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Starting Analysis...
                  </>
                ) : (
                  <>
                    <Upload className="w-4 h-4 mr-2" />
                    Analyze Profile
                  </>
                )}
              </Button>
            </form>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Analyzing Your Profile</CardTitle>
            <CardDescription>
              Live updates every 2 seconds. This may take 1–2 minutes with OpenAI enabled.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <RunProgress currentNode={currentNode} status={runStatus} events={events} />
            {isActive && (
              <p className="text-sm text-muted-foreground mt-3 flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin text-blue-600" />
                Agent is working… current step: {currentNode || "starting"}
              </p>
            )}
            {error && (
              <div className="mt-3 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
                {error}
              </div>
            )}
            {runStatus.startsWith("awaiting_gate") && (
              <Button
                className="mt-4 w-full"
                onClick={() => router.push(`/candidates/${candidateId}/report?run=${runId}`)}
              >
                Review Report & Approve
              </Button>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
