"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScoreBadge } from "@/components/ScoreBadge";
import type { JobMatch } from "@/lib/api";
import { ExternalLink, MapPin, Building2 } from "lucide-react";

interface JobCardProps {
  match: JobMatch;
}

export function JobCard({ match }: JobCardProps) {
  const { job, score, reasons } = match;

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-4">
          <div>
            <CardTitle className="text-lg">{job.title}</CardTitle>
            <div className="flex flex-wrap items-center gap-3 mt-2 text-sm text-muted-foreground">
              <span className="flex items-center gap-1">
                <Building2 className="w-4 h-4" />
                {job.company}
              </span>
              <span className="flex items-center gap-1">
                <MapPin className="w-4 h-4" />
                {job.location || "Location N/A"}
              </span>
            </div>
          </div>
          <ScoreBadge score={score} />
        </div>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-muted-foreground line-clamp-3 mb-4">{job.description}</p>
        {reasons.length > 0 && (
          <ul className="text-sm space-y-1 mb-4">
            {reasons.map((r, i) => (
              <li key={i} className="flex items-start gap-2">
                <span className="text-green-500 mt-0.5">•</span>
                {r}
              </li>
            ))}
          </ul>
        )}
        <div className="flex items-center justify-between">
          <span className="text-xs text-muted-foreground capitalize">Source: {job.source}</span>
          {job.url && (
            <a
              href={job.url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-sm text-blue-600 hover:underline flex items-center gap-1"
            >
              View job <ExternalLink className="w-3.5 h-3.5" />
            </a>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
