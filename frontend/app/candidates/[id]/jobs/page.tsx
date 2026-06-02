"use client";

import { useParams, useSearchParams, useRouter } from "next/navigation";
import { useEffect, useState, useMemo, useCallback } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { JobCard } from "@/components/JobCard";
import { RunProgress } from "@/components/RunProgress";
import { api, streamRunEvents, type JobMatch, type Run } from "@/lib/api";
import { pickActiveRun } from "@/lib/runs";
import { ArrowLeft, Loader2, Search, SlidersHorizontal, RefreshCw } from "lucide-react";

type SortOption = "score_desc" | "score_asc" | "company";

export default function JobsPage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const router = useRouter();
  const candidateId = params.id as string;
  const runIdParam = searchParams.get("run");

  const [jobs, setJobs] = useState<JobMatch[]>([]);
  const [run, setRun] = useState<Run | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [sourceFilter, setSourceFilter] = useState<string>("all");
  const [minScore, setMinScore] = useState(0);
  const [sort, setSort] = useState<SortOption>("score_desc");
  const [researching, setResearching] = useState(false);
  const [events, setEvents] = useState<Array<{ type: string; node?: string }>>([]);
  const [jobKeywords, setJobKeywords] = useState("");
  const [jobLocation, setJobLocation] = useState("India");

  const load = useCallback(async () => {
    try {
      const [jobData, runs, candidate] = await Promise.all([
        api.getJobs(candidateId),
        api.getCandidateRuns(candidateId),
        api.getCandidate(candidateId),
      ]);
      setJobKeywords(candidate.job_keywords || "");
      setJobLocation(candidate.job_location || "India");
      setJobs(jobData);
      const activeRun = pickActiveRun(runs, runIdParam);
      if (activeRun) setRun(activeRun);
      setError(null);
    } catch (e) {
      if (e instanceof Error && e.message.includes("404")) {
        setError("No job matches yet. Run job search from the report page or use Re-search jobs.");
      } else {
        setError(e instanceof Error ? e.message : "Failed to load jobs");
      }
    } finally {
      setLoading(false);
    }
  }, [candidateId, runIdParam]);

  useEffect(() => {
    load();
    const interval = setInterval(load, 5000);
    return () => clearInterval(interval);
  }, [load]);

  const isJobSearchActive =
    researching ||
    run?.status === "pending" ||
    run?.status === "running" ||
    (run?.current_node === "discover" || run?.current_node === "match");

  useEffect(() => {
    if (!run?.id || !isJobSearchActive) return;
    const close = streamRunEvents(run.id, (event) => {
      setEvents((prev) => [...prev, event as { type: string; node?: string }]);
      if (event.type === "completed" || event.type === "error") {
        setResearching(false);
        load();
      }
    });
    return close;
  }, [run?.id, isJobSearchActive, load]);

  const handleResearchJobs = async () => {
    setResearching(true);
    setError(null);
    setEvents([]);
    try {
      const result = await api.researchJobs(candidateId, {
        keywords: jobKeywords.trim(),
        location: jobLocation.trim() || "India",
      });
      router.replace(`/candidates/${candidateId}/jobs?run=${result.run_id}`);
      const newRun = await api.getRun(result.run_id);
      setRun(newRun);
    } catch (e) {
      setResearching(false);
      setError(e instanceof Error ? e.message : "Failed to start job search");
    }
  };

  const sources = useMemo(() => {
    const set = new Set(jobs.map((j) => j.job.source));
    return ["all", ...Array.from(set)];
  }, [jobs]);

  const filtered = useMemo(() => {
    let result = [...jobs];

    if (search) {
      const q = search.toLowerCase();
      result = result.filter(
        (j) =>
          j.job.title.toLowerCase().includes(q) ||
          j.job.company.toLowerCase().includes(q) ||
          j.job.location.toLowerCase().includes(q)
      );
    }

    if (sourceFilter !== "all") {
      result = result.filter((j) => j.job.source === sourceFilter);
    }

    result = result.filter((j) => j.score >= minScore);

    result.sort((a, b) => {
      if (sort === "score_desc") return b.score - a.score;
      if (sort === "score_asc") return a.score - b.score;
      return a.job.company.localeCompare(b.job.company);
    });

    return result;
  }, [jobs, search, sourceFilter, minScore, sort]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link href={`/candidates/${candidateId}/report`}>
            <Button variant="ghost" size="sm">
              <ArrowLeft className="w-4 h-4 mr-1" /> Back
            </Button>
          </Link>
          <div>
            <h1 className="text-2xl font-bold">Job Matches</h1>
            <p className="text-sm text-muted-foreground">
              Searches Google Jobs (via SerpAPI) for India. Set keywords and city, then Re-search.
            </p>
          </div>
        </div>
        <Button
          onClick={handleResearchJobs}
          disabled={researching || isJobSearchActive}
          variant="outline"
        >
          {researching || isJobSearchActive ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              Searching…
            </>
          ) : (
            <>
              <RefreshCw className="w-4 h-4 mr-2" />
              Re-search jobs
            </>
          )}
        </Button>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm" role="alert">
          {error}
        </div>
      )}

      {(researching || isJobSearchActive) && run && (
        <RunProgress
          currentNode={run.current_node}
          status={run.status === "running" ? "running" : run.status}
          events={events}
        />
      )}

      <div className="p-4 bg-white rounded-lg border space-y-4">
        <p className="text-sm font-medium">Job search preferences</p>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <Label htmlFor="job_keywords">Job keywords</Label>
            <Input
              id="job_keywords"
              placeholder="e.g. machine learning engineer, NLP, Python"
              value={jobKeywords}
              onChange={(e) => setJobKeywords(e.target.value)}
            />
            <p className="text-xs text-muted-foreground mt-1">
              Comma-separated. Combined with roles from your report.
            </p>
          </div>
          <div>
            <Label htmlFor="job_location">Location (India)</Label>
            <Input
              id="job_location"
              placeholder="e.g. Bangalore, Mumbai, Remote India"
              value={jobLocation}
              onChange={(e) => setJobLocation(e.target.value)}
            />
          </div>
        </div>
      </div>

      <div className="flex flex-wrap gap-3 items-center p-4 bg-white rounded-lg border">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            placeholder="Search title, company, location..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9"
          />
        </div>

        <div className="flex items-center gap-2">
          <SlidersHorizontal className="w-4 h-4 text-muted-foreground" />
          <select
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="h-10 rounded-md border border-input bg-background px-3 text-sm"
          >
            {sources.map((s) => (
              <option key={s} value={s}>
                {s === "all" ? "All sources" : s}
              </option>
            ))}
          </select>

          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as SortOption)}
            className="h-10 rounded-md border border-input bg-background px-3 text-sm"
          >
            <option value="score_desc">Highest match</option>
            <option value="score_asc">Lowest match</option>
            <option value="company">Company A-Z</option>
          </select>

          <div className="flex items-center gap-2 text-sm">
            <label>Min score:</label>
            <input
              type="range"
              min={0}
              max={100}
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
              className="w-24"
            />
            <span className="w-8">{minScore}%</span>
          </div>
        </div>
      </div>

      {jobs.length === 0 && !isJobSearchActive && (
        <div className="text-center py-12 space-y-4">
          <p className="text-muted-foreground">
            No jobs yet. Re-search pulls fresh listings from Remotive, Remote OK, and other providers.
          </p>
          <Button onClick={handleResearchJobs}>
            <RefreshCw className="w-4 h-4 mr-2" />
            Search jobs now
          </Button>
          <Link href={`/candidates/${candidateId}/report`} className="block">
            <Button variant="link">Back to Report</Button>
          </Link>
        </div>
      )}

      {!error && filtered.length === 0 && jobs.length > 0 && (
        <p className="text-center text-muted-foreground py-12">No jobs match your filters.</p>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {filtered.map((match) => (
          <JobCard key={match.id} match={match} />
        ))}
      </div>

      {filtered.length > 0 && (
        <p className="text-sm text-muted-foreground text-center">
          Showing {filtered.length} of {jobs.length} jobs
        </p>
      )}
    </div>
  );
}
