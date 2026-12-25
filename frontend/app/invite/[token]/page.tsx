"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Problem } from "@/lib/ui";

export default function InvitePage() {
  const { token } = useParams<{ token: string }>();
  const [error, setError] = useState("");
  const router = useRouter();
  async function accept() {
    try {
      const joined = await api<{ project_id: number }>(`/invites/${token}/accept`, "POST");
      router.replace(`/projects/${joined.project_id}`);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <section className="card">
      <h1>Project invitation</h1>
      <p>You have been sent a link to join a project.</p>
      <Problem text={error} />
      <button className="primary" onClick={accept}>Join project</button>
    </section>
  );
}
