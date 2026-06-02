"use client";

import { useState } from "react";
import dynamic from "next/dynamic";
import { Button } from "@/components/ui/button";
import { MarkdownContent } from "@/components/MarkdownContent";

const ReactDiffViewer = dynamic(() => import("react-diff-viewer-continued"), { ssr: false });

interface ResumeDiffProps {
  oldValue: string;
  newValue: string;
}

export function ResumeDiff({ oldValue, newValue }: ResumeDiffProps) {
  const [view, setView] = useState<"formatted" | "diff">("formatted");

  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        <Button
          type="button"
          size="sm"
          variant={view === "formatted" ? "default" : "outline"}
          onClick={() => setView("formatted")}
        >
          Formatted
        </Button>
        <Button
          type="button"
          size="sm"
          variant={view === "diff" ? "default" : "outline"}
          onClick={() => setView("diff")}
        >
          Line diff
        </Button>
      </div>

      {view === "formatted" ? (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-lg border bg-white p-5">
            <h3 className="text-sm font-semibold text-muted-foreground mb-3">Previous version</h3>
            <MarkdownContent content={oldValue} />
          </div>
          <div className="rounded-lg border border-blue-200 bg-blue-50/30 p-5">
            <h3 className="text-sm font-semibold text-blue-800 mb-3">Improved version</h3>
            <MarkdownContent content={newValue} />
          </div>
        </div>
      ) : (
        <div className="rounded-lg border overflow-hidden text-sm">
          <ReactDiffViewer
            oldValue={oldValue}
            newValue={newValue}
            splitView
            useDarkTheme={false}
            leftTitle="Previous Version"
            rightTitle="Improved Version"
          />
        </div>
      )}
    </div>
  );
}
