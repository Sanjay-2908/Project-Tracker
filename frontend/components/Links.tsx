"use client";

import { useState } from "react";
import { api, Link } from "@/lib/api";
import { EditForm, Field, History, Modal, Problem, useLoad } from "@/lib/ui";
import type { FullProject } from "./ProjectContext";

const fields: Field[] = [
  { name: "title", required: true },
  { name: "url", type: "url", required: true },
  { name: "note", label: "What is this?", type: "textarea" },
];

export default function Links({ project }: { project: FullProject }) {
  const { data, error, reload } = useLoad<Link[]>(`/projects/${project.id}/links`);
  const [open, setOpen] = useState<Link | "new">();
  const planner = project.role !== "engineer";
  const done = () => { setOpen(undefined); reload(); };
  return (
    <section className="card">
      <div className="row"><h2>Project links</h2><button className="primary" onClick={() => setOpen("new")}>Add link</button></div>
      <p className="muted">Repositories, drawings, shared folders and documents.</p>
      <Problem text={error} />
      {data?.map((l) => (
        <div className="line" key={l.id}>
          <span><a href={l.url} target="_blank" rel="noreferrer noopener">{l.title}</a><br /><span className="muted">{l.note || l.url}</span></span>
          <button onClick={() => setOpen(l)}>Edit and history</button>
        </div>
      ))}
      {open === "new" && (
        <Modal title="New link" onClose={() => setOpen(undefined)}>
          <EditForm fields={fields} initial={{ title: "", url: "", note: "" }} submitLabel="Add link"
            onSubmit={async (v) => { await api(`/projects/${project.id}/links`, "POST", v); done(); }} />
        </Modal>
      )}
      {open && open !== "new" && (
        <Modal title={open.title} onClose={() => setOpen(undefined)}>
          <EditForm fields={fields} initial={{ ...open }} submitLabel="Save"
            onSubmit={async (v) => { await api(`/links/${open.id}`, "PATCH", v); done(); }} />
          {planner && <button onClick={() => api(`/links/${open.id}`, "PATCH", { base_version: open.version, archived: true, change_note: "Removed" }).then(done)}>Remove link</button>}
          <h3>History</h3>
          <History url={`/links/${open.id}`} item={open} canRestore={planner} onRestored={done} />
        </Modal>
      )}
    </section>
  );
}
