"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { createContext, FormEvent, ReactNode, useContext, useEffect, useState } from "react";
import { companySignIn } from "@/app/actions";
import { api, User } from "@/lib/api";
import { EditForm, Modal, Problem } from "@/lib/ui";

const UserContext = createContext<User | null>(null);
export const useUser = () => useContext(UserContext)!;

function SignIn({ onSignedIn }: { onSignedIn: (u: User) => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [sso, setSso] = useState(false);
  useEffect(() => {
    api<{ sso: boolean }>("/auth/options").then((o) => setSso(o.sso)).catch(() => {});
    if (new URLSearchParams(location.search).has("sso_error")) setError("Company sign-in did not complete.");
  }, []);
  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      onSignedIn(await api<User>("/auth/login", "POST", { email, password }));
    } catch (err) {
      setError((err as Error).message);
    }
  }
  return (
    <main className="signin">
      <form className="card" onSubmit={submit}>
        <h1>Project Tracker</h1>
        {sso && <button type="button" className="primary" onClick={() => companySignIn(location.pathname)}>Sign in with company account</button>}
        <label htmlFor="email">Email<input id="email" type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label htmlFor="password">Password<input id="password" type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        <Problem text={error} />
        <button className="primary">Sign in</button>
        <p className="muted">No account? Ask your administrator.</p>
      </form>
    </main>
  );
}

export default function Shell({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>();
  const [changing, setChanging] = useState(false);
  const path = usePathname();
  useEffect(() => { api<User>("/auth/me").then(setUser).catch(() => setUser(null)); }, []);
  if (user === undefined) return null;
  if (!user) return <SignIn onSignedIn={setUser} />;

  async function signOut() {
    await api("/auth/logout", "POST");
    setUser(null);
  }
  const item = (href: string, label: string, on: boolean) =>
    <Link href={href} className={on ? "active" : ""}>{label}</Link>;

  return (
    <UserContext.Provider value={user}>
      <div className="shell">
        <nav>
          <div className="brand">Project Tracker</div>
          {item("/", "My portal", path === "/")}
          {item("/projects", "Projects", path.startsWith("/projects"))}
          {user.account_type === "admin" && item("/users", "Users", path === "/users")}
          <div className="me">
            <span>{user.name}</span>
            <button onClick={() => setChanging(true)}>Change password</button>
            <button onClick={signOut}>Sign out</button>
          </div>
        </nav>
        <main>{children}</main>
        {changing && (
          <Modal title="Change password" onClose={() => setChanging(false)}>
            <EditForm submitLabel="Change password" initial={{ current: "", new: "" }}
              fields={[{ name: "current", label: "Current password", type: "password", required: true },
                       { name: "new", label: "New password (10+ characters)", type: "password", required: true }]}
              onSubmit={async (v) => { await api("/auth/password", "POST", v); setChanging(false); }} />
          </Modal>
        )}
      </div>
    </UserContext.Provider>
  );
}
