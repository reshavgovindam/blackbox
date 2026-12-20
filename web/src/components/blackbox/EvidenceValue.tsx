"use client";

import { useState } from "react";
import { shortIdentifier } from "@/lib/blackbox/presentation";

export default function EvidenceValue({
  value, label, preview,
}: { value: string; label: string; preview?: string }) {
  const [message, setMessage] = useState("");

  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setMessage("Copied.");
    } catch {
      setMessage("Clipboard unavailable. Select the full value to copy.");
    }
  }

  return (
    <details className="evidence-value">
      <summary>
        <span className="evidence-value-preview">{preview ?? shortIdentifier(value)}</span>
        <span className="evidence-reveal">Reveal {label}</span>
      </summary>
      <div className="evidence-value-expanded">
        <code>{value}</code>
        <button type="button" onClick={copy} aria-label={`Copy full ${label}`}>Copy</button>
        <span role="status" className="copy-message">{message}</span>
      </div>
    </details>
  );
}
