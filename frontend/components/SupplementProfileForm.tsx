"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { RunProgress } from "@/components/RunProgress";
import { api, streamRunEvents, type ProfileSources } from "@/lib/api";
import { RefreshCw, Loader2, Link2 } from "lucide-react";

interface SupplementProfileFormProps {
  candidateId: string;
  onReanalysisStarted: (runId: string) => void;
}

export function SupplementProfileForm({
  candidateId,
  onReanalysisStarted,
}: SupplementProfileFormProps) {
  const [expanded, setExpanded] = useState(true);
  const [sources, setSources] = useState<ProfileSources | null>(null);
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [linkedinPaste, setLinkedinPaste] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [portfolioUrl, setPortfolioUrl] = useState("");
  const [resume, setResume] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [runId, setRunId] = useState<string | null>(null);
  const [runStatus, setRunStatus] = useState("");
  const [currentNode, setCurrentNode] = useState<string | null>(null);
  const [events, setEvents] = useState<Array<{ type: string; node?: string }>>([]);

  useEffect(() => {
    api
      .getProfileSources(candidateId)
      .then((s) => {
        setSources(s);
        if (s.linkedin_url) setLinkedinUrl(s.linkedin_url);
        if (s.github_url) setGithubUrl(s.github_url);
        if (s.portfolio_url) setPortfolioUrl(s.portfolio_url);
      })
      .catch(() => setSources(null));
  }, [candidateId]);

  useEffect(() => {
    if (!runId) return;

    const closeStream = streamRunEvents(runId, (event) => {
      setEvents((prev) => [...prev, event as { type: string; node?: string }]);
      if (event.type === "node_completed" && event.node) {
        setCurrentNode(event.node as string);
      }
      if (event.type === "awaiting_decision" || event.type === "interrupted") {
        onReanalysisStarted(runId);
        setRunId(null);
      }
    });

    const poll = async () => {
      try {
        const run = await api.getRun(runId);
        setRunStatus(run.status);
        setCurrentNode(run.current_node);
        if (run.status.startsWith("awaiting_gate") || run.status === "completed") {
          onReanalysisStarted(runId);
          setRunId(null);
        }
        if (run.status === "failed") {
          setError(run.error_message || "Re-analysis failed.");
          setRunId(null);
        }
      } catch (e) {
        if (e instanceof Error && e.message.includes("Cannot reach the API")) {
          setError(e.message);
        }
      }
    };
    poll();
    const interval = setInterval(poll, 5000);
    return () => {
      closeStream();
      clearInterval(interval);
    };
  }, [runId, onReanalysisStarted]);

  const handleReanalyze = async () => {
    const hasNew =
      linkedinPaste.trim() ||
      linkedinUrl.trim() ||
      githubUrl.trim() ||
      portfolioUrl.trim() ||
      resume;

    if (!hasNew) {
      setError("Add at least one new detail (LinkedIn text, URLs, or resume) before re-analyzing.");
      return;
    }

    setSubmitting(true);
    setError(null);
    setEvents([]);

    const formData = new FormData();
    formData.append("linkedin_url", linkedinUrl);
    formData.append("linkedin_paste", linkedinPaste);
    formData.append("github_url", githubUrl);
    formData.append("portfolio_url", portfolioUrl);
    if (resume) formData.append("resume", resume);

    try {
      const result = await api.reanalyzeProfile(candidateId, formData);
      setRunId(result.run_id);
      setRunStatus("running");
      setSubmitting(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Re-analysis failed");
      setSubmitting(false);
    }
  };

  const missingHints = [
    !sources?.has_linkedin_text && "LinkedIn About + experience",
    !sources?.has_github_data && "GitHub profile URL",
    !sources?.has_portfolio_text && sources?.portfolio_url === "" && "Portfolio URL",
  ].filter(Boolean) as string[];

  return (
    <Card className="border-blue-200 bg-blue-50/40">
      <CardHeader>
        <div className="flex items-start justify-between gap-4">
          <div>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Link2 className="w-5 h-5 text-blue-600" />
              Add missing details & re-analyze
            </CardTitle>
            <CardDescription>
              Address gaps from your weaknesses (e.g. LinkedIn paste, GitHub URL). Your
              existing resume is reused unless you upload a new one.
            </CardDescription>
          </div>
          <Button variant="ghost" size="sm" onClick={() => setExpanded(!expanded)}>
            {expanded ? "Hide" : "Show"}
          </Button>
        </div>
        {missingHints.length > 0 && (
          <p className="text-sm text-amber-800 mt-2">
            Suggested additions: {missingHints.join(" · ")}
          </p>
        )}
      </CardHeader>

      {expanded && (
        <CardContent className="space-y-4">
          {sources && (
            <div className="text-xs text-muted-foreground grid gap-1 p-3 bg-white rounded-md border">
              <span>
                Resume on file: {sources.has_resume ? "Yes" : "No — upload below or use intake"}
              </span>
              <span>LinkedIn text: {sources.has_linkedin_text ? "Yes" : "Missing"}</span>
              <span>GitHub data: {sources.has_github_data ? "Yes" : "Missing"}</span>
              <span>Portfolio: {sources.has_portfolio_text ? "Yes" : "Missing"}</span>
            </div>
          )}

          <div>
            <Label htmlFor="relinkedin_url">LinkedIn URL</Label>
            <Input
              id="relinkedin_url"
              placeholder="https://linkedin.com/in/yourprofile"
              value={linkedinUrl}
              onChange={(e) => setLinkedinUrl(e.target.value)}
            />
          </div>

          <div>
            <Label htmlFor="relinkedin_paste">LinkedIn About + Experience (paste)</Label>
            <Textarea
              id="relinkedin_paste"
              placeholder="Paste your About section, headline, and key roles..."
              value={linkedinPaste}
              onChange={(e) => setLinkedinPaste(e.target.value)}
              rows={5}
            />
          </div>

          <div>
            <Label htmlFor="regithub_url">GitHub URL</Label>
            <Input
              id="regithub_url"
              placeholder="https://github.com/username"
              value={githubUrl}
              onChange={(e) => setGithubUrl(e.target.value)}
            />
          </div>

          <div>
            <Label htmlFor="reportfolio_url">Portfolio website</Label>
            <Input
              id="reportfolio_url"
              placeholder="https://yourportfolio.com"
              value={portfolioUrl}
              onChange={(e) => setPortfolioUrl(e.target.value)}
            />
          </div>

          <div>
            <Label htmlFor="reresume">Replace resume (optional)</Label>
            <Input
              id="reresume"
              type="file"
              accept=".pdf,.doc,.docx"
              onChange={(e) => setResume(e.target.files?.[0] || null)}
            />
          </div>

          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
              {error}
            </div>
          )}

          {runId && (
            <RunProgress currentNode={currentNode} status={runStatus || "running"} events={events} />
          )}

          <Button onClick={handleReanalyze} disabled={submitting || !!runId} className="w-full">
            {submitting ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Starting re-analysis…
              </>
            ) : runId ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Re-analyzing…
              </>
            ) : (
              <>
                <RefreshCw className="w-4 h-4 mr-2" />
                Re-analyze profile
              </>
            )}
          </Button>
        </CardContent>
      )}
    </Card>
  );
}
