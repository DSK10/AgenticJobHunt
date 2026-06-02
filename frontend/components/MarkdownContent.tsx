"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { cn } from "@/lib/utils";

interface MarkdownContentProps {
  content: string;
  className?: string;
}

export function MarkdownContent({ content, className }: MarkdownContentProps) {
  return (
    <article
      className={cn(
        "resume-markdown prose prose-slate max-w-none",
        "prose-headings:font-semibold prose-headings:text-slate-900",
        "prose-h1:text-2xl prose-h1:mb-2 prose-h1:border-b prose-h1:pb-2",
        "prose-h2:text-lg prose-h2:mt-6 prose-h2:mb-2",
        "prose-h3:text-base prose-h3:mt-4",
        "prose-p:my-2 prose-p:leading-relaxed",
        "prose-li:my-0.5",
        "prose-a:text-blue-600 prose-a:no-underline hover:prose-a:underline",
        "prose-strong:text-slate-900",
        className
      )}
    >
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
    </article>
  );
}
