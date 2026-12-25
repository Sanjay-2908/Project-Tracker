"use client";

import Link from "next/link";
import { useParams, usePathname } from "next/navigation";
import { ReactNode } from "react";
import { FullProject, ProjectContext } from "@/components/ProjectContext";
import { Badge, Problem, Progress, useLoad } from "@/lib/ui";

export default function ProjectLayout({ children }: { children: ReactNode }) {
  const { id } = useParams<{ id: string }>();
  const path = usePathname();
  const { data: project, error, reload } = useLoad<FullProject>(`/projects/${id}`);
  if (!project || String(project.id) !== id) return <Problem text={error} />;
  const base = `/projects/${project.id}`;
  return (
    <ProjectContext.Provider value={{ project, reload }}>
      <div className="row">
        <h1>{project.code} · {project.name}</h1>
        <Badge value={project.status} />
      </div>
      <Progress value={project.progress} />
      <div className="tabs">
        {[["", "Overview"], ["/activities", "Activities"], ["/team", "Team"], ["/links", "Links"]].map(([tab, label]) => (
          <Link key={label} href={base + tab} className={path === base + tab ? "active" : ""}>{label}</Link>
        ))}
      </div>
      {children}
    </ProjectContext.Provider>
  );
}
