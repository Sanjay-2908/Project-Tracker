"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import Activities from "@/components/Activities";
import { useProject } from "@/components/ProjectContext";
import { useUser } from "@/components/Shell";

function Content() {
  const { project, reload } = useProject();
  const openId = Number(useSearchParams().get("open"));
  return <Activities project={project} user={useUser()} openId={openId} onChange={reload} />;
}

export default function Page() {
  return <Suspense><Content /></Suspense>;
}
