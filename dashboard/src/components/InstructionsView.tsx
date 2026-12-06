import {
  Fragment,
  useEffect,
  useState,
  type ReactElement,
  type ReactNode,
} from "react";
import {
  fetchInstructions,
  fetchPolicyWording,
  formatMoney,
  type InstructionsResponse,
  type PolicyWordingResponse,
} from "../api";

function renderInline(text: string): ReactNode {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={index}>{part.slice(2, -2)}</strong>;
    }
    return <Fragment key={index}>{part}</Fragment>;
  });
}

function parseTableRow(line: string): string[] {
  return line
    .trim()
    .replace(/^\||\|$/g, "")
    .split("|")
    .map((cell) => cell.trim());
}

function renderTable(lines: readonly string[], key: string): ReactElement {
  const headerCells = parseTableRow(lines[0] ?? "");
  const bodyRows = lines.slice(2).map(parseTableRow);
  return (
    <div key={key} className="table-wrap">
      <table className="claims-table">
        <thead>
          <tr>
            {headerCells.map((cell) => (
              <th key={cell}>{cell}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {bodyRows.map((row, rowIndex) => (
            <tr key={`${key}-${String(rowIndex)}`}>
              {row.map((cell, cellIndex) => (
                <td
                  key={`${key}-${String(rowIndex)}-${String(cellIndex)}`}
                  className={cellIndex > 0 ? "mono" : undefined}
                >
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function renderMarkdown(markdown: string): ReactElement[] {
  const blocks = markdown.trim().split(/\n\s*\n/);
  return blocks.map((block, index) => {
    const key = `block-${String(index)}`;
    const lines = block.split("\n").map((line) => line.trim());
    const first = lines[0] ?? "";

    if (first.startsWith("# ")) {
      return <h3 key={key}>{first.slice(2)}</h3>;
    }
    if (first.startsWith("## ")) {
      return <h4 key={key}>{first.slice(3)}</h4>;
    }
    if (first.startsWith("|") && lines.length >= 2) {
      return renderTable(lines, key);
    }
    if (lines.every((line) => line.startsWith("- "))) {
      return (
        <ul key={key}>
          {lines.map((line, i) => (
            <li key={`${key}-${String(i)}`}>{renderInline(line.slice(2))}</li>
          ))}
        </ul>
      );
    }
    if (lines.every((line) => /^\d+\.\s/.test(line))) {
      return (
        <ol key={key}>
          {lines.map((line, i) => (
            <li key={`${key}-${String(i)}`}>
              {renderInline(line.replace(/^\d+\.\s/, ""))}
            </li>
          ))}
        </ol>
      );
    }
    return <p key={key}>{renderInline(lines.join(" "))}</p>;
  });
}

export function InstructionsView() {
  const [instructions, setInstructions] = useState<InstructionsResponse | null>(
    null,
  );
  const [wording, setWording] = useState<PolicyWordingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void Promise.all([fetchInstructions(), fetchPolicyWording()])
      .then(([instData, wordingData]) => {
        if (!active) return;
        setInstructions(instData);
        setWording(wordingData);
        setError(null);
      })
      .catch(() => {
        if (active) setError("Could not load agent instructions.");
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) {
    return (
      <div className="alert-panel" role="alert">
        {error}
      </div>
    );
  }

  if (!instructions || !wording) {
    return <p className="muted">Loading instructions...</p>;
  }

  return (
    <section aria-label="Agent instructions" className="stack">
      <div className="page-header">
        <div>
          <h1>Agent instructions</h1>
          <p className="page-subtitle">
            Read-only prompt and policy wording used by the UnderCover Agent.
          </p>
        </div>
        <span className="status-pill status-waiting">Read only</span>
      </div>

      <div className="panel">
        <h2>System instructions</h2>
        <p className="muted" style={{ marginTop: "6px" }}>
          Payout approval limit:{" "}
          <span className="mono">
            {formatMoney(instructions.payout_approval_limit)}
          </span>
        </p>
        <div className="prose-block">{instructions.instructions}</div>
      </div>

      <div className="panel">
        <h2>Policy wording (v{wording.version})</h2>
        <div className="markdown-doc">{renderMarkdown(wording.content)}</div>
      </div>
    </section>
  );
}
