"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, type Candidate } from "@/lib/api";
import { Plus, User, ArrowRight, Trash2, Loader2 } from "lucide-react";

export default function DashboardPage() {
  const router = useRouter();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  useEffect(() => {
    api
      .listCandidates()
      .then(setCandidates)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const handleDelete = async (id: string, name: string) => {
    if (
      !window.confirm(
        `Delete "${name}" and all data (reports, resumes, job matches, uploads)? This cannot be undone.`
      )
    ) {
      return;
    }
    setDeletingId(id);
    setError(null);
    try {
      await api.deleteCandidate(id);
      setCandidates((prev) => prev.filter((c) => c.id !== id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to delete candidate");
    } finally {
      setDeletingId(null);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError("Please enter a name.");
      return;
    }
    setCreating(true);
    setError(null);
    try {
      const candidate = await api.createCandidate(name.trim(), email.trim() || undefined);
      setCandidates((prev) => [candidate, ...prev]);
      setName("");
      setEmail("");
      setShowForm(false);
      router.push(`/candidates/${candidate.id}/intake`);
    } catch (e) {
      const message = e instanceof Error ? e.message : "Failed to create candidate";
      setError(
        message.includes("Failed to fetch")
          ? "Cannot reach the API. Start the backend (uvicorn) and check NEXT_PUBLIC_API_URL in frontend/.env.local."
          : message
      );
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-muted-foreground mt-1">
            Manage candidates and start AI-powered profile analysis & job hunts.
          </p>
        </div>
        <Button onClick={() => setShowForm(!showForm)}>
          <Plus className="w-4 h-4 mr-2" />
          New Candidate
        </Button>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm" role="alert">
          {error}
        </div>
      )}

      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle>Create Candidate</CardTitle>
            <CardDescription>Add a new candidate to begin the job hunt pipeline.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="space-y-4 max-w-md">
              <div>
                <Label htmlFor="name">Full Name</Label>
                <Input id="name" value={name} onChange={(e) => setName(e.target.value)} required />
              </div>
              <div>
                <Label htmlFor="email">Email (optional)</Label>
                <Input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
              <Button type="submit" disabled={creating}>
                {creating ? "Creating..." : "Create & Continue to Intake"}
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      {loading ? (
        <p className="text-muted-foreground">Loading candidates...</p>
      ) : candidates.length === 0 ? (
        <Card className="border-dashed">
          <CardContent className="py-12 text-center">
            <User className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-muted-foreground">No candidates yet. Create one to get started.</p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {candidates.map((c) => (
            <Card key={c.id} className="hover:shadow-md transition-shadow">
              <CardHeader>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <CardTitle className="text-lg">{c.name}</CardTitle>
                    <CardDescription>{c.email || "No email"}</CardDescription>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-red-600 hover:text-red-700 hover:bg-red-50"
                    disabled={deletingId === c.id}
                    onClick={() => handleDelete(c.id, c.name)}
                    title="Delete candidate and all data"
                  >
                    {deletingId === c.id ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Trash2 className="w-4 h-4" />
                    )}
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="flex flex-col gap-2">
                <Link href={`/candidates/${c.id}/intake`}>
                  <Button variant="outline" className="w-full">
                    Upload Profile <ArrowRight className="w-4 h-4 ml-2" />
                  </Button>
                </Link>
                <div className="flex gap-2">
                  <Link href={`/candidates/${c.id}/report`} className="flex-1">
                    <Button variant="ghost" size="sm" className="w-full">
                      Report
                    </Button>
                  </Link>
                  <Link href={`/candidates/${c.id}/resume`} className="flex-1">
                    <Button variant="ghost" size="sm" className="w-full">
                      Resume
                    </Button>
                  </Link>
                  <Link href={`/candidates/${c.id}/jobs`} className="flex-1">
                    <Button variant="ghost" size="sm" className="w-full">
                      Jobs
                    </Button>
                  </Link>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
