"use client";

import { FormEvent, ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, Entry, Versioned } from "./api";

export const LABELS: Record<string, string> = {
  todo: "To do", in_progress: "In progress", blocked: "Blocked", done: "Done",
  low: "Low", medium: "Medium", high: "High", active: "Active", on_hold: "On hold",
  completed: "Completed", manager: "Project manager", lead: "Project lead", engineer: "Engineer",
  admin: "Administrator", title: "Title", description: "Description", owner_id: "Owner",
  start_date: "Start date", due_date: "Due date", status: "Status", percent: "Progress (%)",
  priority: "Priority", archived: "Archived", url: "Address", note: "Note", notes: "Notes", name: "Name",
};

export function useLoad<T>(path: string) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const reload = useCallback(() => {
    api<T>(path).then((d) => { setData(d); setError(""); }).catch((e) => setError(e.message));
  }, [path]);
  useEffect(() => { setData(undefined); reload(); }, [reload]);
  return { data, error, reload };
}

export const Problem = ({ text }: { text: string }) =>
  text ? <p className="problem" role="alert">{text}</p> : null;

export const Badge = ({ value }: { value: string }) =>
  <span className={`badge ${value}`}>{LABELS[value] ?? value}</span>;

export const Progress = ({ value }: { value: number }) => (
  <div className="progress">
    <div className="track"><div style={{ width: `${value}%` }} /></div>
    <span>{value}%</span>
  </div>
);

export function Due({ date, status }: { date: string | null; status: string }) {
  if (!date) return <span className="muted">No due date</span>;
  const today = new Date().toLocaleDateString("en-CA");
  const late = date < today && status !== "done";
  const text = new Date(`${date}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
  return <span className={late ? "late" : ""}>{text}{late ? " · overdue" : ""}</span>;
}

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { ref.current?.showModal(); }, []);
  return (
    <dialog ref={ref} onClose={onClose} aria-label={title}>
      <header><h2>{title}</h2><button type="button" onClick={onClose}>Close</button></header>
      {children}
    </dialog>
  );
}

export interface Field {
  name: string; label?: string; type?: "text" | "textarea" | "date" | "number" | "select" | "email" | "password" | "url";
  options?: [string | number, string][]; required?: boolean; disabled?: boolean;
}

type Values = Record<string, unknown>;
const show = (value: unknown) => value === null || value === "" || value === undefined ? "(empty)" : LABELS[String(value)] ?? String(value);

/**
 * One form for creating and editing. For an existing versioned item only changed
 * fields are sent, and a clash with someone else's save is shown before anything
 * is overwritten.
 */
export function EditForm({ fields, initial, submitLabel, onSubmit, format = (_, v) => show(v) }: {
  fields: Field[]; initial: Values; submitLabel: string;
  onSubmit: (values: Values) => Promise<unknown>; format?: (name: string, value: unknown) => string;
}) {
  const [values, setValues] = useState<Values>(initial);
  const [base, setBase] = useState<Values>(initial);
  const [error, setError] = useState("");
  const [theirs, setTheirs] = useState<Values>();
  const [busy, setBusy] = useState(false);
  const editing = typeof initial.version === "number";

  async function submit(event: FormEvent) {
    event.preventDefault();
    const payload: Values = {};
    for (const f of fields) {
      if (f.disabled) continue;
      let v = values[f.name];
      if (v === "" && (f.type === "date" || f.name === "owner_id")) v = null;
      else if (v !== null && v !== undefined && (f.type === "number" || f.name === "owner_id")) v = Number(v);
      if (!editing || v !== base[f.name]) payload[f.name] = v;
    }
    if (editing) {
      if (!Object.keys(payload).length && !values.change_note) return setError("Nothing has changed.");
      payload.base_version = base.version;
      payload.change_note = values.change_note ?? "";
    }
    setBusy(true);
    setError("");
    try {
      await onSubmit(payload);
    } catch (e) {
      const err = e as ApiError;
      if (err.status === 409 && err.current) setTheirs(err.current);
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const clash = theirs && fields.filter((f) => String(theirs[f.name] ?? "") !== String(values[f.name] ?? ""));

  function useTheirs() {
    setValues(theirs!); setBase(theirs!); setTheirs(undefined); setError("");
  }
  function keepMine() {
    // Keep only what this person changed; take everything else from the newer version.
    const merged: Values = { ...theirs };
    for (const f of fields) if (values[f.name] !== base[f.name]) merged[f.name] = values[f.name];
    merged.change_note = values.change_note;
    setValues(merged); setBase(theirs!); setTheirs(undefined);
    setError("Your changes are now on top of the latest version. Check them and save again.");
  }

  return (
    <form onSubmit={submit}>
      {fields.map((f) => {
        const common = {
          id: `f-${f.name}`, required: f.required, disabled: f.disabled,
          value: String(values[f.name] ?? ""),
          onChange: (e: { target: { value: string } }) => setValues({ ...values, [f.name]: e.target.value }),
        };
        return (
          <label key={f.name} htmlFor={common.id}>
            {f.label ?? LABELS[f.name] ?? f.name}
            {f.type === "textarea" ? <textarea rows={4} {...common} />
              : f.type === "select" ? <select {...common}>{f.options!.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>
              : <input type={f.type ?? "text"} min={f.type === "number" ? 0 : undefined} max={f.type === "number" ? 100 : undefined} {...common} />}
          </label>
        );
      })}
      {editing && (
        <label htmlFor="f-change_note">What changed and why (optional)
          <input id="f-change_note" maxLength={300} value={String(values.change_note ?? "")}
            onChange={(e) => setValues({ ...values, change_note: e.target.value })} />
        </label>
      )}
      <Problem text={error} />
      {clash && (
        <div className="clash">
          <table>
            <thead><tr><th>Field</th><th>Saved by someone else</th><th>Yours</th></tr></thead>
            <tbody>{clash.map((f) => (
              <tr key={f.name}><td>{f.label ?? LABELS[f.name]}</td><td>{format(f.name, theirs![f.name])}</td><td>{format(f.name, values[f.name])}</td></tr>
            ))}</tbody>
          </table>
          <button type="button" onClick={useTheirs}>Discard mine</button>{" "}
          <button type="button" onClick={keepMine}>Keep my changes</button>
        </div>
      )}
      <button className="primary" disabled={busy || !!theirs}>{submitLabel}</button>
    </form>
  );
}

export function History({ url, item, canRestore, onRestored, format = (_, v) => show(v) }: {
  url: string; item: Versioned; canRestore: boolean; onRestored: () => void;
  format?: (name: string, value: unknown) => string;
}) {
  const { data, error } = useLoad<Entry[]>(`${url}/history`);
  const [problem, setProblem] = useState("");

  async function restore(version: number) {
    if (!confirm(`Restore version ${version}? This saves it as a new version.`)) return;
    try {
      await api(`${url}/restore`, "POST", { version, base_version: data![0].version });
      onRestored();
    } catch (e) {
      setProblem((e as Error).message);
    }
  }

  return (
    <div>
      <Problem text={error || problem} />
      <ol className="history">
        {data?.map((entry, i) => {
          const previous = data[i + 1];
          const changed = previous
            ? Object.keys(entry.snapshot).filter((k) => entry.snapshot[k] !== previous.snapshot[k]) : [];
          return (
            <li key={entry.version}>
              <div className="row">
                <strong>Version {entry.version}{entry.version === item.version ? " (current)" : ""}</strong>
                <span className="muted">{entry.changed_by} · {new Date(entry.changed_at).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" })}</span>
                {canRestore && i > 0 && <button onClick={() => restore(entry.version)}>Restore</button>}
              </div>
              {entry.note && <p>{entry.note}</p>}
              {changed.map((k) => (
                <p key={k} className="change">
                  {LABELS[k] ?? k}: <del>{format(k, previous!.snapshot[k])}</del> → <ins>{format(k, entry.snapshot[k])}</ins>
                </p>
              ))}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
