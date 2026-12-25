"use client";

import { useState } from "react";
import Link from "next/link";
import { api, Personal, Project, Task, User } from "@/lib/api";
import { Badge, Due, EditForm, Field, History, LABELS, Modal, Problem, Progress, useLoad } from "@/lib/ui";

interface Data { projects: Project[]; tasks: Task[]; personal: Personal[]; overdue: number }

const statuses: [string, string][] = ["todo", "in_progress", "blocked", "done"].map((s) => [s, LABELS[s]]);
const fields: Field[] = [
  { name: "title", required: true },
  { name: "notes", type: "textarea" },
  { name: "status", type: "select", options: statuses },
  { name: "due_date", type: "date" },
];

export default function Portal({ user }: { user: User }) {
  const { data, error, reload } = useLoad<Data>("/portal");
  const [open, setOpen] = useState<Personal | "new">();
  if (!data) return <Problem text={error} />;
  const done = () => { setOpen(undefined); reload(); };

  async function archive(item: Personal) {
    await api(`/personal/${item.id}`, "PATCH", { base_version: item.version, archived: true, change_note: "Removed" });
    done();
  }

  return (
    <>
      <h1>Hello, {user.name}</h1>
      <div className="stats">
        <div><span>Projects</span><strong>{data.projects.length}</strong></div>
        <div><span>Open tasks</span><strong>{data.tasks.filter((t) => t.status !== "done").length}</strong></div>
        <div><span>Overdue</span><strong className={data.overdue ? "late" : ""}>{data.overdue}</strong></div>
        <div><span>Personal items</span><strong>{data.personal.filter((p) => p.status !== "done").length}</strong></div>
      </div>

      <section className="card">
        <h2>My projects</h2>
        {!data.projects.length && <p className="muted">You are not on a project yet. A project manager can send you an invite link.</p>}
        {data.projects.map((p) => (
          <div className="line" key={p.id}>
            <Link href={`/projects/${p.id}`}>{p.code} · {p.name}</Link>
            <span className="muted">{LABELS[p.role]}</span>
            <Progress value={p.progress} />
          </div>
        ))}
      </section>

      <div className="columns">
        <section className="card">
          <h2>My tasks</h2>
          {!data.tasks.length && <p className="muted">Nothing is assigned to you.</p>}
          {data.tasks.map((t) => (
            <div className="item" key={t.id}>
              <Link href={`/projects/${t.project_id}/activities?open=${t.id}`}>{t.title}</Link>
              <div className="meta"><Badge value={t.status} /><span>{t.project_name}</span><Due date={t.due_date} status={t.status} /></div>
            </div>
          ))}
        </section>
        <section className="card">
          <div className="row"><h2>Personal work</h2><button onClick={() => setOpen("new")}>Add item</button></div>
          <p className="muted">Only you can see these.</p>
          {data.personal.map((p) => (
            <div className="item" key={p.id}>
              <button className="linklike" onClick={() => setOpen(p)}>{p.title}</button>
              <div className="meta"><Badge value={p.status} /><Due date={p.due_date} status={p.status} /></div>
            </div>
          ))}
        </section>
      </div>

      {open === "new" && (
        <Modal title="New personal item" onClose={() => setOpen(undefined)}>
          <EditForm fields={fields} initial={{ title: "", notes: "", status: "todo", due_date: null }} submitLabel="Add item"
            onSubmit={async (v) => { await api("/personal", "POST", v); done(); }} />
        </Modal>
      )}
      {open && open !== "new" && (
        <Modal title="Personal item" onClose={() => setOpen(undefined)}>
          <EditForm fields={fields} initial={{ ...open }} submitLabel="Save"
            onSubmit={async (v) => { await api(`/personal/${open.id}`, "PATCH", v); done(); }} />
          <button onClick={() => archive(open)}>Remove from list</button>
          <h3>History</h3>
          <History url={`/personal/${open.id}`} item={open} canRestore onRestored={done} />
        </Modal>
      )}
    </>
  );
}
