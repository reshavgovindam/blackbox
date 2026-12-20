"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import type { EventRecord } from "@/lib/blackbox/schemas";
import EvidenceValue from "./EvidenceValue";
import { evidenceTime, humanize } from "@/lib/blackbox/presentation";

const PAGE_SIZE = 8;

export default function ExecutionOrbit({
  events,
}: {
  events: EventRecord[];
}) {
  const canvas = useRef<HTMLCanvasElement>(null);

  const [selected, setSelected] = useState(() =>
    Math.max(
      0,
      events.findIndex(
        (event) => event.event_type === "policy_evaluation",
      ),
    ),
  );

  const offset = Math.floor(selected / PAGE_SIZE) * PAGE_SIZE;

  const visible = useMemo(
    () => events.slice(offset, offset + PAGE_SIZE),
    [events, offset],
  );

  const positions = useMemo(
    () =>
      visible.map((_, index) => {
        const angle =
          -Math.PI / 2 +
          (index * Math.PI * 2) / visible.length;

        return {
          x: 50 + 36 * Math.cos(angle),
          y: 50 + 38 * Math.sin(angle),
        };
      }),
    [visible],
  );

  useEffect(() => {
    const element = canvas.current;
    if (!element) return;

    const context = element.getContext("2d");
    if (!context) return;

    const reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;

    let frame = 0;
    let width = 0;
    let height = 0;

    const resize = () => {
      const bounds = element.getBoundingClientRect();
      width = bounds.width;
      height = bounds.height;

      const ratio = Math.min(window.devicePixelRatio || 1, 2);

      element.width = width * ratio;
      element.height = height * ratio;

      context.setTransform(ratio, 0, 0, ratio, 0, 0);
    };

    resize();

    const observer = new ResizeObserver(resize);
    observer.observe(element);

    const points = Array.from({ length: 2200 }, (_, i) => {
      const y = 1 - (2 * (i + 0.5)) / 2200;
      const angle = i * 2.399963;
      const radius = Math.sqrt(1 - y * y);

      return {
        x: Math.cos(angle) * radius,
        y,
        z: Math.sin(angle) * radius,
      };
    });

    const start = performance.now();

    const draw = (time: number) => {
      context.clearRect(0, 0, width, height);

      const cx = width / 2;
      const cy = height / 2;
      const radius = Math.min(width, height) * 0.26;

      const phase = reducedMotion
        ? 0
        : (time - start) * 0.00012;

      context.lineWidth = 0.8;

      for (let i = 0; i < 3; i++) {
        context.beginPath();

        context.ellipse(
          cx,
          cy,
          width * (0.34 + i * 0.02),
          height * (0.36 + i * 0.02),
          0,
          0,
          Math.PI * 2,
        );

        context.strokeStyle = "rgba(170,190,150,0.25)";
        context.stroke();
      }

      positions.forEach((position, index) => {
        const x = (position.x / 100) * width;
        const y = (position.y / 100) * height;

        context.beginPath();
        context.moveTo(cx, cy);
        context.lineTo(x, y);

        context.strokeStyle =
          index + offset === selected
            ? "#d7e4b3"
            : "rgba(170,190,150,0.12)";

        context.stroke();
      });

      const cos = Math.cos(phase);
      const sin = Math.sin(phase);

      points.forEach((point, index) => {
        const x = point.x * cos - point.z * sin;
        const z = point.x * sin + point.z * cos;

        const distortion =
          1 + 0.1 * Math.sin(point.y * 16 + phase);

        context.globalAlpha = 0.25 + (z + 1) * 0.3;

        context.fillStyle =
          index % 11 === 0 ? "#efe7c8" : "#b5c7a1";

        context.fillRect(
          cx + x * radius * distortion,
          cy + point.y * radius * distortion,
          index % 17 === 0 ? 2 : 1,
          index % 17 === 0 ? 2 : 1,
        );
      });

      context.globalAlpha = 1;

      for (let i = 0; i < 6; i++) {
        context.beginPath();

        context.ellipse(
          cx,
          cy,
          radius * 1.06,
          radius * 0.38,
          (i * Math.PI) / 6 + phase * 0.2,
          0,
          Math.PI * 2,
        );

        context.strokeStyle = "rgba(190,210,160,0.3)";
        context.stroke();
      }

      if (!reducedMotion) {
        frame = requestAnimationFrame(draw);
      }
    };

    frame = requestAnimationFrame(draw);

    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
    };
  }, [positions, selected, offset]);

  const active = events[selected];

  if (!active) {
    return <p>No execution events recorded.</p>;
  }

  return (
    <div className="anatomy">
      <section className="orbit-section">
        <div className="section-label">
          EXECUTION ANATOMY
          <span>{events.length} LOADED EVENTS</span>
        </div>

        <div className="orbit">
          <canvas ref={canvas} aria-hidden="true" />

          <div className="orbit-core">
            <small>Selected event</small>
            <strong>{humanize(active.event_type)}</strong>
          </div>

          {visible.map((event, index) => (
            <button
              key={event.event_id}
              type="button"
              className={
                "orbit-node " +
                event.status +
                (selected === index + offset ? " selected" : "")
              }
              aria-pressed={selected === index + offset}
              aria-label={`Event ${index + offset + 1}: ${humanize(event.event_type)}, ${event.status}`}
              style={{
                left: positions[index].x + "%",
                top: positions[index].y + "%",
              }}
              onClick={() => setSelected(index + offset)}
            >
              <span className="node-marker" aria-hidden="true"><i /></span>

              <strong>
                {humanize(event.event_type)}
              </strong>

              <small>{event.status}</small>
            </button>
          ))}
        </div>

        <div className="orbit-controls">
          <button
            disabled={selected === 0}
            onClick={() => setSelected(selected - 1)}
          >
            Previous
          </button>

          <span>Event {selected + 1} of {events.length}</span>

          <button
            disabled={selected === events.length - 1}
            onClick={() => setSelected(selected + 1)}
          >
            Next
          </button>
        </div>
      </section>

      <aside className="event-inspector">
        <div className="section-label">
          EVENT INSPECTOR
        </div>

        <h2>
          {humanize(active.event_type)}
        </h2>

        <dl>
          <dt>Status</dt>
          <dd className={"status " + active.status}>
            {humanize(active.status)}
          </dd>

          <dt>Agent</dt>
          <dd>{active.agent_id}</dd>

          <dt>Action</dt>
          <dd>{humanize(active.action)}</dd>

          <dt>Recorded at</dt>
          <dd><EvidenceValue key={active.event_id} value={active.recorded_at} label="exact time" preview={evidenceTime(active.recorded_at)} /></dd>

          {active.model_name && (
            <>
              <dt>Model</dt>
              <dd>{active.model_name}</dd>
            </>
          )}

          {active.duration_ms != null && (
            <>
              <dt>Duration</dt>
              <dd>{active.duration_ms} ms</dd>
            </>
          )}
        </dl>

        <details>
          <summary>Inspect technical metadata</summary>
          <p className="small-note">Action: <code>{active.action}</code></p>
          <EvidenceValue key={active.event_id + "-id"} value={active.event_id} label="event ID" />

          <pre>
            {JSON.stringify(active.metadata, null, 2)}
          </pre>
        </details>

        <p className="small-note">
          The particle sculpture is illustrative.
          Event data comes from the backend.
        </p>
      </aside>
    </div>
  );
}
