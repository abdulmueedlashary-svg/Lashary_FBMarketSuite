import { Fragment, memo, useMemo, useState } from "react";
import { Check, ChevronDown, ChevronRight, Copy } from "lucide-react";
import { api } from "../../ipc";

/**
 * Renders inline Markdown cleanly (**bold**, *italic*, ~~strike~~, `code`, [label](https://...))
 * with 100% XSS safety (pure React nodes — zero dangerouslySetInnerHTML).
 */
function renderInline(text: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  const rx =
    /(\*\*[^*\n]+?\*\*|~~[^~\n]+?~~|`[^`\n]+?`|\[[^\]]+\]\(https?:\/\/[^)\s]+\)|(?<!\*)\*[^*\n]+?\*(?!\*))/g;
  let last = 0;
  let match: RegExpExecArray | null;
  let keyIdx = 0;

  while ((match = rx.exec(text)) !== null) {
    if (match.index > last) {
      nodes.push(<Fragment key={`t-${keyIdx++}`}>{text.slice(last, match.index)}</Fragment>);
    }
    const tok = match[0];
    if (tok.startsWith("**") && tok.endsWith("**")) {
      nodes.push(
        <strong key={`b-${keyIdx++}`} className="font-semibold" style={{ color: "var(--text)" }}>
          {tok.slice(2, -2)}
        </strong>,
      );
    } else if (tok.startsWith("~~") && tok.endsWith("~~")) {
      nodes.push(
        <del key={`s-${keyIdx++}`} className="line-through opacity-75">
          {tok.slice(2, -2)}
        </del>,
      );
    } else if (tok.startsWith("*") && tok.endsWith("*") && tok.length > 2) {
      nodes.push(
        <em key={`i-${keyIdx++}`} className="italic">
          {tok.slice(1, -1)}
        </em>,
      );
    } else if (tok.startsWith("`") && tok.endsWith("`")) {
      nodes.push(
        <span key={`c-${keyIdx++}`} className="md-highlight font-mono text-[12.5px]">
          {tok.slice(1, -1)}
        </span>,
      );
    } else if (tok.startsWith("[")) {
      const splitIdx = tok.indexOf("](");
      const label = tok.slice(1, splitIdx);
      const href = tok.slice(splitIdx + 2, -1);
      nodes.push(
        <a
          key={`a-${keyIdx++}`}
          href={href}
          onClick={(e) => {
            e.preventDefault();
            api.openExternalUrl(href).catch(() => {});
          }}
          className="underline underline-offset-2 font-medium cursor-pointer"
          style={{ color: "var(--accent)" }}
        >
          {label}
        </a>,
      );
    }
    last = match.index + tok.length;
  }

  if (last < text.length) {
    nodes.push(<Fragment key={`t-${keyIdx++}`}>{text.slice(last)}</Fragment>);
  }
  return nodes;
}

function CodeBlock({ code, lang }: { code: string; lang: string }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    void navigator.clipboard?.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  };
  return (
    <div className="rounded-lg border overflow-hidden my-2" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-muted)" }}>
      <div className="flex items-center justify-between px-3 py-1.5 border-b" style={{ borderColor: "var(--border)" }}>
        <span className="text-[11px] font-mono" style={{ color: "var(--text-muted)" }}>
          {lang || "Snippet"}
        </span>
        <button
          type="button"
          onClick={copy}
          className="inline-flex items-center gap-1 text-[11px] font-medium hover:underline"
          style={{ color: "var(--text-secondary)" }}
        >
          {copied ? <Check className="h-3 w-3 text-emerald-500" /> : <Copy className="h-3 w-3" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="p-3 text-[12px] font-mono overflow-x-auto leading-relaxed" style={{ color: "var(--text)" }}>
        {code}
      </pre>
    </div>
  );
}

/**
 * Clean, human-readable Markdown renderer for all AI outputs across MarketDesk.
 * Never displays raw `###`, `**`, or unformatted backticks.
 */
export const RichMessage = memo(function RichMessage({
  content,
  thinkingSummary,
  className = "",
}: {
  content: string;
  thinkingSummary?: string | null;
  className?: string;
}) {
  const [showThinking, setShowThinking] = useState(false);

  const { cleaned, blocks } = useMemo(() => {
    const safeRaw = typeof content === "string" ? content : String(content ?? "");
    // Strip any accidental remaining <think> blocks as a secondary UI safety net
    const cleanedText = safeRaw
      .replace(/<(?:think|thinking)>[\s\S]*?<\/(?:think|thinking)>/gi, "")
      .replace(/\r\n/g, "\n")
      .trim();

    const lines = cleanedText.split("\n");
    const outBlocks: React.ReactNode[] = [];
    let i = 0;
    let bKey = 0;

    const isTableStartAt = (idx: number): boolean => {
      if (idx + 1 >= lines.length) return false;
      const cur = lines[idx].trim();
      const nxt = lines[idx + 1].trim();
      return cur.startsWith("|") && cur.endsWith("|") && nxt.includes("---");
    };

    while (i < lines.length) {
      const startIdx = i;
      const line = lines[i];
      const trimmed = line.trim();

      if (!trimmed) {
        i++;
        continue;
      }

      // Fenced code block ```lang
      if (trimmed.startsWith("```")) {
        const lang = trimmed.slice(3).trim();
        const buf: string[] = [];
        i++;
        while (i < lines.length && !lines[i].trim().startsWith("```")) {
          buf.push(lines[i]);
          i++;
        }
        if (i < lines.length) i++; // consume closing ```
        outBlocks.push(<CodeBlock key={`cb-${bKey++}`} code={buf.join("\n")} lang={lang} />);
        continue;
      }

      // Horizontal rule (---, ***, ___)
      if (/^([-*_])\1{2,}$/.test(trimmed)) {
        outBlocks.push(
          <hr key={`hr-${bKey++}`} className="my-2 border-0 border-t" style={{ borderColor: "var(--border)" }} />,
        );
        i++;
        continue;
      }

      // Headings (# through ######)
      const headingMatch = trimmed.match(/^(#{1,6})\s+(.+)$/);
      if (headingMatch) {
        const level = headingMatch[1].length;
        const body = headingMatch[2].trim();
        if (level === 1 || level === 2) {
          outBlocks.push(
            <h2 key={`h-${bKey++}`} className="text-[15.5px] font-semibold leading-snug pt-0.5">
              {renderInline(body)}
            </h2>,
          );
        } else if (level === 3) {
          outBlocks.push(
            <h3 key={`h-${bKey++}`} className="text-[14.5px] font-semibold leading-snug pt-0.5">
              {renderInline(body)}
            </h3>,
          );
        } else {
          outBlocks.push(
            <h4 key={`h-${bKey++}`} className="text-[13.5px] font-semibold leading-snug pt-0.5">
              {renderInline(body)}
            </h4>,
          );
        }
        i++;
        continue;
      }

      // Blockquote (> ...)
      if (trimmed.startsWith(">")) {
        const quoteLines: string[] = [];
        while (i < lines.length && lines[i].trim().startsWith(">")) {
          quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
          i++;
        }
        outBlocks.push(
          <blockquote key={`bq-${bKey++}`}>{renderInline(quoteLines.join(" "))}</blockquote>,
        );
        continue;
      }

      // Markdown table (| a | b | followed by | --- |)
      if (isTableStartAt(i)) {
        const parseRow = (r: string) =>
          r
            .trim()
            .replace(/^\||\|$/g, "")
            .split("|")
            .map((c) => c.trim());
        const headers = parseRow(trimmed);
        i += 2; // skip header + separator
        const rows: string[][] = [];
        while (i < lines.length && lines[i].trim().startsWith("|")) {
          rows.push(parseRow(lines[i]));
          i++;
        }
        outBlocks.push(
          <div key={`tb-${bKey++}`} className="overflow-x-auto rounded-lg border my-1.5" style={{ borderColor: "var(--border)" }}>
            <table className="w-full text-left text-[12.5px]">
              <thead>
                <tr className="table-head">
                  {headers.map((h, idx) => (
                    <th key={idx} className="px-3 py-1.5 font-medium">
                      {renderInline(h)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((r, rIdx) => (
                  <tr key={rIdx} className="table-row">
                    {r.map((cell, cIdx) => (
                      <td key={cIdx} className="px-3 py-1.5">
                        {renderInline(cell)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>,
        );
        continue;
      }

      // Bullet list (-, *, •)
      if (/^[-*•]\s+/.test(trimmed)) {
        const items: string[] = [];
        while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
          items.push(lines[i].trim().replace(/^[-*•]\s+/, ""));
          i++;
        }
        outBlocks.push(
          <ul key={`ul-${bKey++}`} className="space-y-1.5 list-none pl-0">
            {items.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2 text-[13.5px] leading-relaxed">
                <span
                  className="mt-2 h-1.5 w-1.5 rounded-full shrink-0"
                  style={{ backgroundColor: "var(--accent)" }}
                />
                <span className="min-w-0 flex-1">{renderInline(item)}</span>
              </li>
            ))}
          </ul>,
        );
        continue;
      }

      // Numbered list (1. ...)
      if (/^\d+\.\s+/.test(trimmed)) {
        const items: string[] = [];
        while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
          items.push(lines[i].trim().replace(/^\d+\.\s+/, ""));
          i++;
        }
        outBlocks.push(
          <ol key={`ol-${bKey++}`} className="space-y-1.5 list-decimal pl-5 text-[13.5px]">
            {items.map((item, idx) => (
              <li key={idx} className="leading-relaxed">
                {renderInline(item)}
              </li>
            ))}
          </ol>,
        );
        continue;
      }

      // Regular paragraph (group contiguous plain lines — NEVER stalls on stray `|` lines!)
      const para: string[] = [];
      while (
        i < lines.length &&
        lines[i].trim() !== "" &&
        !/^(#{1,6}\s+|```|>|[-*•]\s+|\d+\.\s+|([-*_])\2{2,}$)/.test(lines[i].trim()) &&
        !isTableStartAt(i)
      ) {
        para.push(lines[i].trim());
        i++;
      }
      if (para.length > 0) {
        outBlocks.push(
          <p key={`p-${bKey++}`} className="text-[13.5px] leading-relaxed">
            {renderInline(para.join(" "))}
          </p>,
        );
      }

      // Mathematical forward-progress guarantee: impossible to ever infinite-loop
      if (i === startIdx) {
        outBlocks.push(
          <p key={`p-${bKey++}`} className="text-[13.5px] leading-relaxed">
            {renderInline(trimmed)}
          </p>,
        );
        i++;
      }
    }

    return { cleaned: cleanedText, blocks: outBlocks };
  }, [content]);

  return (
    <div className={`md-prose ${className}`}>
      {thinkingSummary && thinkingSummary.trim().length > 0 && (
        <div className="mb-2">
          <button
            type="button"
            onClick={() => setShowThinking((v) => !v)}
            className="inline-flex items-center gap-1 text-[11.5px] font-medium px-2 py-0.5 rounded-md inset-surface"
            style={{ color: "var(--text-muted)" }}
          >
            {showThinking ? <ChevronDown className="h-3 w-3" /> : <ChevronRight className="h-3 w-3" />}
            Thinking notes
          </button>
          {showThinking && (
            <div
              className="mt-1.5 rounded-lg p-2.5 text-[12px] leading-relaxed border whitespace-pre-wrap"
              style={{
                borderColor: "var(--border)",
                backgroundColor: "var(--surface-muted)",
                color: "var(--text-secondary)",
              }}
            >
              {thinkingSummary.trim()}
            </div>
          )}
        </div>
      )}
      {blocks.length > 0 ? blocks : <p>{cleaned}</p>}
    </div>
  );
});
