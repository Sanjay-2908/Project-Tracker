"use client";

import Projects from "@/components/Projects";
import { useUser } from "@/components/Shell";

export default function Page() {
  return <Projects user={useUser()} />;
}
