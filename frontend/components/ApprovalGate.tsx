"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";
import { Sparkles, Search } from "lucide-react";

interface ApprovalGateProps {
  gate: 1 | 2;
  approveImprove?: boolean;
  approveHunt?: boolean;
  acceptVersion?: boolean;
  requestChanges?: boolean;
  proceedToHunt?: boolean;
  feedback?: string;
  onApproveImproveChange?: (v: boolean) => void;
  onApproveHuntChange?: (v: boolean) => void;
  onAcceptVersionChange?: (v: boolean) => void;
  onRequestChangesChange?: (v: boolean) => void;
  onProceedToHuntChange?: (v: boolean) => void;
  onFeedbackChange?: (v: string) => void;
  onSubmit: () => void;
  loading?: boolean;
}

export function ApprovalGate({
  gate,
  approveImprove = false,
  approveHunt = false,
  acceptVersion = false,
  requestChanges = false,
  proceedToHunt = false,
  feedback = "",
  onApproveImproveChange,
  onApproveHuntChange,
  onAcceptVersionChange,
  onRequestChangesChange,
  onProceedToHuntChange,
  onFeedbackChange,
  onSubmit,
  loading,
}: ApprovalGateProps) {
  const [validationHint, setValidationHint] = useState<string | null>(null);

  const handleGate1Submit = () => {
    if (!approveImprove && !approveHunt) {
      setValidationHint("Select at least one option above, then submit.");
      return;
    }
    setValidationHint(null);
    onSubmit();
  };

  const handleGate2Submit = () => {
    if (!acceptVersion && !requestChanges && !proceedToHunt) {
      setValidationHint("Select at least one option above, then submit.");
      return;
    }
    setValidationHint(null);
    onSubmit();
  };

  if (gate === 1) {
    return (
      <Card className="border-amber-200 bg-amber-50/50">
        <CardHeader>
          <CardTitle className="text-lg">Human-in-the-Loop Approval</CardTitle>
          <CardDescription>
            Review the analysis report above, then choose your next steps.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <label
            className={cn(
              "flex items-start gap-3 p-4 rounded-lg border cursor-pointer transition-colors",
              approveImprove ? "border-blue-400 bg-blue-50" : "border-gray-200 bg-white"
            )}
          >
            <input
              type="checkbox"
              checked={approveImprove}
              onChange={(e) => onApproveImproveChange?.(e.target.checked)}
              className="mt-1"
            />
            <div>
              <div className="flex items-center gap-2 font-medium">
                <Sparkles className="w-4 h-4 text-blue-600" />
                Auto-improve my resume
              </div>
              <p className="text-sm text-muted-foreground mt-1">
                AI will rewrite your resume addressing weaknesses. You&apos;ll review diffs before
                accepting.
              </p>
            </div>
          </label>

          <label
            className={cn(
              "flex items-start gap-3 p-4 rounded-lg border cursor-pointer transition-colors",
              approveHunt ? "border-green-400 bg-green-50" : "border-gray-200 bg-white"
            )}
          >
            <input
              type="checkbox"
              checked={approveHunt}
              onChange={(e) => onApproveHuntChange?.(e.target.checked)}
              className="mt-1"
            />
            <div>
              <div className="flex items-center gap-2 font-medium">
                <Search className="w-4 h-4 text-green-600" />
                Proceed to job hunt
              </div>
              <p className="text-sm text-muted-foreground mt-1">
                Find and rank matching jobs from Google, LinkedIn, and other platforms (mock data in
                v1).
              </p>
            </div>
          </label>

          {validationHint && (
            <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-md px-3 py-2">
              {validationHint}
            </p>
          )}

          <Button
            type="button"
            onClick={handleGate1Submit}
            disabled={loading}
            className="w-full"
          >
            {loading ? "Submitting..." : "Submit Decisions"}
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-amber-200 bg-amber-50/50">
      <CardHeader>
        <CardTitle className="text-lg">Review Improved Resume</CardTitle>
        <CardDescription>Accept this version, request changes, or proceed to job hunt.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            type="checkbox"
            checked={acceptVersion}
            onChange={(e) => onAcceptVersionChange?.(e.target.checked)}
          />
          <span className="font-medium">Accept this resume version</span>
        </label>

        <label className="flex items-center gap-2 cursor-pointer">
          <input
            type="checkbox"
            checked={requestChanges}
            onChange={(e) => onRequestChangesChange?.(e.target.checked)}
          />
          <span className="font-medium">Request another improvement pass</span>
        </label>

        <label className="flex items-center gap-2 cursor-pointer">
          <input
            type="checkbox"
            checked={proceedToHunt}
            onChange={(e) => onProceedToHuntChange?.(e.target.checked)}
          />
          <span className="font-medium">Proceed to job hunt with this resume</span>
        </label>

        {requestChanges && (
          <div>
            <Label htmlFor="feedback">Feedback for next revision</Label>
            <textarea
              id="feedback"
              value={feedback}
              onChange={(e) => onFeedbackChange?.(e.target.value)}
              className="mt-1 flex min-h-[80px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              placeholder="e.g. Emphasize leadership experience, shorten summary..."
            />
          </div>
        )}

        {validationHint && (
          <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-md px-3 py-2">
            {validationHint}
          </p>
        )}

        <Button type="button" onClick={handleGate2Submit} disabled={loading} className="w-full">
          {loading ? "Submitting..." : "Submit Decision"}
        </Button>
      </CardContent>
    </Card>
  );
}
