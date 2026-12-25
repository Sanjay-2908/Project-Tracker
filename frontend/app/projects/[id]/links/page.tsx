"use client";

import Links from "@/components/Links";
import { useProject } from "@/components/ProjectContext";

export default function Page() {
  return <Links project={useProject().project} />;
}
