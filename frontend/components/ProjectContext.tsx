"use client";

import { createContext, useContext } from "react";
import type { Member, Project } from "@/lib/api";

export type FullProject = Project & { members: Member[] };
export const ProjectContext = createContext<{ project: FullProject; reload: () => void } | null>(null);
export const useProject = () => useContext(ProjectContext)!;
