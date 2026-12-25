"use client";

import { useEffect, useState } from "react";
import { Activity, api, Status, User } from "@/lib/api";
import { Badge, Due, EditForm, Field, History, LABELS, Modal, Problem, Progress, useLoad } from "@/lib/ui";
import type { FullProject } from "./ProjectContext";

const STATUSES: Status[] = ["todo", "in_progress", "blocked", "done"];
const blank = { title: "", description: "", owner_id: "", start_date: null, due_date: null, status: "todo", percent: 0, priority: "medium" };

export default function Activities({ project, user, openId, onChange }: {
  project: FullProject; user: User; openId: number; onChange: () => void;
}) {
  const { data, error, reload } = useLoad<Activity[]>(`/projects/${project.id}/activities`);
  const [open, setOpen] = useState<Activity | "new">();
  const [view, setView] = useState<"table" | "board">("table");
  const planner = project.role !== "engineer";
  const names = new Map(project.members.map((m) => [m.user_id, m.name]));
  const owner = (id: number | null) => (id ? names.get(id) ?? "Former member" : "Unassigned");
  const format = (name: string, v: unknown) =>
    name === "owner_id" ? owner(v ? Number(v) : null) : v === null || v === "" ? "(empty)" : LABELS[String(v)] ?? String(v);

  useEffect(() => { const found = data?.find((a) => a.id === openId); if (found) setOpen(found); }, [data, openId]);

  const done = () => { setOpen(undefined); reload(); onChange(); };
  const current = open && open !== "new" ? open : undefined;
  const mine = current?.owner_id === user.id;
  const locked = (name: string) => !planner && !(mine && ["status", "percent", "description"].includes(name));

  const options = (values: string[]): [string, string][] => values.map((v) => [v, LABELS[v]]);
  const fields: Field[] = ([
    { name: "title", required: true },
    { name: "description", type: "textarea" },
    { name: "owner_id", type: "select", options: [["", "Unassigned"], ...project.members.map((m) => [m.user_id, m.name] as [number, string])] },
    { name: "start_date", type: "date" },
    { name: "due_date", type: "date" },
    { name: "status", type: "select", options: options(STATUSES) },
    { name: "percent", type: "number" },
    { name: "priority", type: "select", options: options(["low", "medium", "high"]) },
  ] as Field[]).map((f) => ({ ...f, disabled: current ? locked(f.name) : false }));

  async function archive(a: Activity) {
    if (!confirm(`Archive "${a.title}"? Its history is kept.`)) return;
    await api(`/activities/${a.id}`, "PATCH", { base_version: a.version, archived: true, change_note: "Archived" });
    done();
  }

  return (
    <section className="card">
      <div className="row">
        <h2>Activities</h2>
        <div>
          <button aria-pressed={view === "table"} onClick={() => setView("table")}>Table</button>{" "}
          <button aria-pressed={view === "board"} onClick={() => setView("board")}>Board</button>{" "}
          {planner && <button className="primary" onClick={() => setOpen("new")}>Add activity</button>}
        </div>
      </div>
      <Problem text={error} />
      {data && !data.length && <p className="muted">No activities yet.</p>}
      {view === "table" && !!data?.length && (
        <div className="scroll">
          <table>
            <thead><tr><th>Activity</th><th>Owner</th><th>Due</th><th>Status</th><th>Priority</th><th>Progress</th></tr></thead>
            <tbody>{data.map((a) => (
              <tr key={a.id}>
                <td><button className="linklike" onClick={() => setOpen(a)}>{a.title}</button></td>
                <td>{owner(a.owner_id)}</td>
                <td><Due date={a.due_date} status={a.status} /></td>
                <td><Badge value={a.status} /></td>
                <td>{LABELS[a.priority]}</td>
                <td><Progress value={a.percent} /></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      {view === "board" && data && (
        <div className="board">
          {STATUSES.map((s) => (
            <div key={s}>
              <h3>{LABELS[s]} ({data.filter((a) => a.status === s).length})</h3>
              {data.filter((a) => a.status === s).map((a) => (
                <button key={a.id} className="ticket" onClick={() => setOpen(a)}>
                  <strong>{a.title}</strong>
                  <span>{owner(a.owner_id)}</span>
                  <Due date={a.due_date} status={a.status} />
                </button>
              ))}
            </div>
          ))}
        </div>
      )}

      {open === "new" && (
        <Modal title="New activity" onClose={() => setOpen(undefined)}>
          <EditForm fields={fields} initial={blank} submitLabel="Add activity" format={format}
            onSubmit={async (v) => { await api(`/projects/${project.id}/activities`, "POST", v); done(); }} />
        </Modal>
      )}
      {current && (
        <Modal key={current.id} title={current.title} onClose={() => setOpen(undefined)}>
          {(planner || mine)
            ? <EditForm fields={fields} initial={{ ...current }} submitLabel="Save" format={format}
                onSubmit={async (v) => { await api(`/activities/${current.id}`, "PATCH", v); done(); }} />
            : <p className="prose">{current.description || "No description."}</p>}
          {planner && <button onClick={() => archive(current)}>Archive</button>}
          <h3>History</h3>
          <History url={`/activities/${current.id}`} item={current} canRestore={planner} onRestored={done} format={format} />
        </Modal>
      )}
    </section>
  );
}
