"use client";

import { useState } from "react";
import { api, Member, User } from "@/lib/api";
import { Badge, EditForm, LABELS, Problem, useLoad } from "@/lib/ui";
import type { FullProject } from "./ProjectContext";

interface Pending { id: number; email: string; role: string; expires_at: string }
const roles: [string, string][] = ["engineer", "lead", "manager"].map((r) => [r, LABELS[r]]);

function Invites({ project }: { project: FullProject }) {
  const url = `/projects/${project.id}/invites`;
  const { data, reload } = useLoad<Pending[]>(url);
  const [link, setLink] = useState<{ url: string; email: string; hasAccount: boolean }>();
  const [copied, setCopied] = useState(false);
  const [round, setRound] = useState(0);
  return (
    <section className="card">
      <h2>Add a person</h2>
      <p className="muted">The link works once, only for the email you enter, and expires in 7 days.</p>
      <EditForm key={round} submitLabel="Create invite link" initial={{ email: "", role: "engineer" }}
        fields={[{ name: "email", label: "Engineer's email", type: "email", required: true },
                 { name: "role", label: "Project role", type: "select", options: roles }]}
        onSubmit={async (v) => {
          const made = await api<{ token: string; email: string; has_account: boolean }>(url, "POST", v);
          setLink({ url: `${location.origin}/invite/${made.token}`, email: made.email, hasAccount: made.has_account });
          setCopied(false); setRound(round + 1); reload();
        }} />
      {link && (
        <div className="invite">
          <p>Send this link to {link.email}. It is shown only now.</p>
          {!link.hasAccount && <p className="late">They have no account yet. Ask your administrator to create one with this email.</p>}
          <div className="row">
            <input readOnly aria-label="Invite link" value={link.url} onFocus={(e) => e.target.select()} />
            {/* The clipboard is unavailable over plain HTTP, so selecting the text above also works. */}
            <button onClick={() => navigator.clipboard?.writeText(link.url).then(() => setCopied(true))}>{copied ? "Copied" : "Copy"}</button>
          </div>
        </div>
      )}
      {!!data?.length && <h3>Waiting to be accepted</h3>}
      {data?.map((i) => (
        <div className="line" key={i.id}>
          <span>{i.email}</span><Badge value={i.role} />
          <button onClick={() => api(`${url}/${i.id}`, "DELETE").then(reload)}>Revoke</button>
        </div>
      ))}
    </section>
  );
}

export default function Team({ project, user, reload }: { project: FullProject; user: User; reload: () => void }) {
  const [error, setError] = useState("");
  const manager = project.role === "manager";
  const run = (p: Promise<unknown>) => p.then(() => { setError(""); reload(); }).catch((e) => setError(e.message));
  const remove = (m: Member) => {
    if (confirm(`Remove ${m.name} from this project? Their activities become unassigned.`))
      run(api(`/projects/${project.id}/members/${m.user_id}`, "DELETE"));
  };
  return (
    <>
      <section className="card">
        <h2>Team</h2>
        <Problem text={error} />
        {project.members.map((m) => (
          <div className="line" key={m.user_id}>
            <span>{m.name}{m.user_id === user.id ? " (you)" : ""}<br /><span className="muted">{m.email}</span></span>
            {manager ? (
              <>
                <select aria-label={`Role of ${m.name}`} value={m.role}
                  onChange={(e) => run(api(`/projects/${project.id}/members/${m.user_id}`, "PATCH", { role: e.target.value }))}>
                  {roles.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
                </select>
                <button onClick={() => remove(m)}>Remove</button>
              </>
            ) : <Badge value={m.role} />}
          </div>
        ))}
      </section>
      {manager && <Invites project={project} />}
    </>
  );
}
