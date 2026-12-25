"use client";

import { useState } from "react";
import { api, User } from "@/lib/api";
import { Badge, EditForm, Field, LABELS, Modal, Problem, useLoad } from "@/lib/ui";

const type: Field = { name: "account_type", label: "Account type", type: "select",
  options: [["engineer", "Engineer"], ["manager", "Project manager (can create projects)"], ["admin", "Administrator"]] };

export default function Users({ me }: { me: User }) {
  const { data, error, reload } = useLoad<User[]>("/users");
  const [open, setOpen] = useState<User | "new">();
  const [problem, setProblem] = useState("");
  const done = () => { setOpen(undefined); reload(); };
  return (
    <>
      <div className="row"><h1>Users</h1><button className="primary" onClick={() => setOpen("new")}>Add user</button></div>
      <section className="card">
        <Problem text={error || problem} />
        {data?.map((u) => (
          <div className="line" key={u.id}>
            <span>{u.name}<br /><span className="muted">{u.email}</span></span>
            <span><Badge value={u.account_type} />{!u.active && <span className="late"> Disabled</span>}</span>
            <button onClick={() => setOpen(u)}>Edit</button>
            {u.id !== me.id && (
              <button onClick={() => api(`/users/${u.id}`, "PATCH", { active: !u.active }).then(reload).catch((e) => setProblem(e.message))}>
                {u.active ? "Disable" : "Enable"}
              </button>
            )}
          </div>
        ))}
      </section>
      {open === "new" && (
        <Modal title="Add user" onClose={() => setOpen(undefined)}>
          <EditForm submitLabel="Create account" initial={{ name: "", email: "", password: "", account_type: "engineer" }}
            fields={[{ name: "name", required: true }, { name: "email", label: "Email", type: "email", required: true },
                     { name: "password", label: "Temporary password (10+ characters)", type: "password", required: true }, type]}
            onSubmit={async (v) => { await api("/users", "POST", v); done(); }} />
        </Modal>
      )}
      {open && open !== "new" && (
        <Modal title={`Edit ${open.name}`} onClose={() => setOpen(undefined)}>
          <EditForm submitLabel="Save" initial={{ name: open.name, account_type: open.account_type, password: "" }}
            fields={[{ name: "name", required: true }, { ...type, label: LABELS.account_type ?? "Account type", disabled: open.id === me.id },
                     { name: "password", label: "Reset password (leave empty to keep)", type: "password" }]}
            onSubmit={async (v) => { if (!v.password) delete v.password; await api(`/users/${open.id}`, "PATCH", v); done(); }} />
        </Modal>
      )}
    </>
  );
}
