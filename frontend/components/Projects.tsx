"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, Project, User } from "@/lib/api";
import { Badge, EditForm, LABELS, Modal, Problem, Progress, useLoad } from "@/lib/ui";

export default function Projects({ user }: { user: User }) {
  const { data, error } = useLoad<Project[]>("/projects");
  const [adding, setAdding] = useState(false);
  const router = useRouter();
  return (
    <>
      <div className="row">
        <h1>Projects</h1>
        {user.account_type !== "engineer" && <button className="primary" onClick={() => setAdding(true)}>New project</button>}
      </div>
      <Problem text={error} />
      {data && !data.length && <p className="muted">No projects yet.</p>}
      <div className="grid">
        {data?.map((p) => (
          <Link className="card tile" key={p.id} href={`/projects/${p.id}`}>
            <div className="row"><strong>{p.code}</strong><Badge value={p.status} /></div>
            <h2>{p.name}</h2>
            <Progress value={p.progress} />
            <div className="meta">
              <span>{p.activities} activities</span>
              <span className={p.overdue ? "late" : ""}>{p.overdue} overdue</span>
              <span>{LABELS[p.role]}</span>
            </div>
          </Link>
        ))}
      </div>
      {adding && (
        <Modal title="New project" onClose={() => setAdding(false)}>
          <EditForm submitLabel="Create project" initial={{ code: "", name: "", description: "" }}
            fields={[{ name: "code", label: "Project code", required: true }, { name: "name", required: true },
                     { name: "description", label: "Scope, goals and current status", type: "textarea" }]}
            onSubmit={async (v) => { const p = await api<Project>("/projects", "POST", v); router.push(`/projects/${p.id}`); }} />
        </Modal>
      )}
    </>
  );
}
