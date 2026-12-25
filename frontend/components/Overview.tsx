"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { Badge, EditForm, History, Modal } from "@/lib/ui";
import type { FullProject } from "./ProjectContext";

export default function Overview({ project, reload }: { project: FullProject; reload: () => void }) {
  const [editing, setEditing] = useState(false);
  const done = () => { setEditing(false); reload(); };
  const url = `/projects/${project.id}`;
  return (
    <>
      <section className="card">
        <div className="row">
          <h2>Scope, goals and status</h2>
          {project.role === "manager" && <button onClick={() => setEditing(true)}>Edit</button>}
        </div>
        <p className="prose">{project.description || "Nothing written yet."}</p>
      </section>
      <section className="card">
        <h2>Key people</h2>
        {project.members.filter((m) => m.role !== "engineer").map((m) => (
          <div className="line" key={m.user_id}><span>{m.name}</span><Badge value={m.role} /></div>
        ))}
      </section>
      <section className="card">
        <h2>Version history</h2>
        <History key={project.version} url={url} item={project} canRestore={project.role === "manager"} onRestored={reload} />
      </section>
      {editing && (
        <Modal title="Edit project" onClose={() => setEditing(false)}>
          <EditForm submitLabel="Save" initial={{ ...project }}
            fields={[{ name: "name", required: true }, { name: "description", type: "textarea" },
                     { name: "status", type: "select", options: [["active", "Active"], ["on_hold", "On hold"], ["completed", "Completed"]] }]}
            onSubmit={async (v) => { await api(url, "PATCH", v); done(); }} />
        </Modal>
      )}
    </>
  );
}
