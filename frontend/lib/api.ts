import { API_URL } from "./utils";

export interface Candidate {
  id: string;
  name: string;
  email: string | null;
  job_keywords: string;
  job_location: string;
  created_at: string;
}

export interface JobSearchPreferences {
  keywords: string;
  location: string;
}

export interface Run {
  id: string;
  candidate_id: string;
  status: string;
  current_node: string | null;
  checkpoint_thread_id: string;
  created_at: string;
  error_message?: string | null;
}

export interface RolePriority {
  role: string;
  priority: number;
  seniority: string;
  rationale: string;
  fit_score: number;
}

export interface Report {
  id: string;
  candidate_id: string;
  strengths: string[];
  weaknesses: string[];
  role_priorities: RolePriority[];
  recommendations: string[];
  raw_md: string;
  created_at: string;
}

export interface ResumeVersion {
  id: string;
  version_no: number;
  content_md: string;
  diff_from_prev: string | null;
  accepted: boolean;
  created_at: string;
}

export interface JobListing {
  source: string;
  external_id: string;
  title: string;
  company: string;
  location: string;
  url: string;
  description: string;
}

export interface ProfileSources {
  has_resume: boolean;
  linkedin_url: string;
  has_linkedin_text: boolean;
  github_url: string;
  has_github_data: boolean;
  portfolio_url: string;
  has_portfolio_text: boolean;
}

export interface JobMatch {
  id: string;
  score: number;
  reasons: string[];
  job: JobListing;
  computed_at: string;
}

const API_UNREACHABLE =
  "Cannot reach the API. Start the backend (e.g. `uvicorn app.main:app --reload --port 8001`) and ensure NEXT_PUBLIC_API_URL matches that port.";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: {
        ...(options?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
        ...options?.headers,
      },
    });
  } catch (err) {
    if (err instanceof TypeError) {
      throw new Error(`${API_UNREACHABLE} (${API_URL})`);
    }
    throw err;
  }
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  listCandidates: () => request<Candidate[]>("/candidates"),
  createCandidate: (name: string, email?: string) =>
    request<Candidate>("/candidates", {
      method: "POST",
      body: JSON.stringify({ name, email }),
    }),
  getCandidate: (id: string) => request<Candidate>(`/candidates/${id}`),
  deleteCandidate: (id: string) =>
    request<{ deleted: boolean; candidate_id: string }>(`/candidates/${id}`, {
      method: "DELETE",
    }),
  updateJobPreferences: (id: string, prefs: JobSearchPreferences) =>
    request<Candidate>(`/candidates/${id}/job-preferences`, {
      method: "PATCH",
      body: JSON.stringify(prefs),
    }),
  submitIntake: (candidateId: string, formData: FormData) =>
    request<{ run_id: string; candidate_id: string; status: string }>(
      `/candidates/${candidateId}/intake`,
      { method: "POST", body: formData }
    ),
  getProfileSources: (candidateId: string) =>
    request<ProfileSources>(`/candidates/${candidateId}/profile-sources`),
  reanalyzeProfile: (candidateId: string, formData: FormData) =>
    request<{ run_id: string; candidate_id: string; status: string; message: string }>(
      `/candidates/${candidateId}/reanalyze`,
      { method: "POST", body: formData }
    ),
  getReport: (candidateId: string) => request<Report>(`/candidates/${candidateId}/report`),
  getResumeVersions: (candidateId: string) =>
    request<ResumeVersion[]>(`/candidates/${candidateId}/resume-versions`),
  getJobs: (candidateId: string) => request<JobMatch[]>(`/candidates/${candidateId}/jobs`),
  researchJobs: (candidateId: string, prefs?: JobSearchPreferences) =>
    request<{
      run_id: string;
      candidate_id: string;
      status: string;
      message: string;
      keywords?: string;
      location?: string;
    }>(`/candidates/${candidateId}/research-jobs`, {
      method: "POST",
      ...(prefs ? { body: JSON.stringify(prefs) } : {}),
    }),
  getCandidateRuns: (candidateId: string) => request<Run[]>(`/candidates/${candidateId}/runs`),
  getRun: (runId: string) => request<Run>(`/runs/${runId}`),
  submitDecision: (
    runId: string,
    decision: {
      gate: number;
      approve_improve?: boolean;
      approve_hunt?: boolean;
      accept_version?: boolean;
      request_changes?: boolean;
      proceed_to_hunt?: boolean;
      feedback?: string;
    }
  ) =>
    request<{ run_id: string; gate: number; status: string }>(`/runs/${runId}/decisions`, {
      method: "POST",
      body: JSON.stringify(decision),
    }),
};

const TERMINAL_RUN_EVENT_TYPES = new Set([
  "completed",
  "failed",
  "interrupted",
  "awaiting_decision",
]);

function parseRunEvent(e: MessageEvent, fallbackType: string): Record<string, unknown> | null {
  try {
    const data = JSON.parse(e.data) as Record<string, unknown>;
    return { ...data, type: (data.type as string) || fallbackType };
  } catch {
    return null;
  }
}

export function streamRunEvents(
  runId: string,
  onEvent: (event: Record<string, unknown>) => void,
  onError?: (err: Event) => void
): () => void {
  const es = new EventSource(`${API_URL}/runs/${runId}/stream`);

  const dispatch = (event: Record<string, unknown>) => {
    onEvent(event);
    const type = event.type as string;
    if (TERMINAL_RUN_EVENT_TYPES.has(type)) {
      es.close();
    }
  };

  es.addEventListener("progress", (e) => {
    const event = parseRunEvent(e, "progress");
    if (event) dispatch(event);
  });

  es.addEventListener("status", (e) => {
    const event = parseRunEvent(e, "status");
    if (event) dispatch(event);
  });

  es.onerror = (err) => {
    onError?.(err);
  };

  return () => es.close();
}
