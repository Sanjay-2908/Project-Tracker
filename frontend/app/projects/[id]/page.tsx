"use client";

import Overview from "@/components/Overview";
import { useProject } from "@/components/ProjectContext";

export default function Page() {
  return <Overview {...useProject()} />;
}
