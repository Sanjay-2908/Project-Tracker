"use client";

import { useProject } from "@/components/ProjectContext";
import { useUser } from "@/components/Shell";
import Team from "@/components/Team";

export default function Page() {
  const { project, reload } = useProject();
  return <Team project={project} user={useUser()} reload={reload} />;
}
