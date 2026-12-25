"use client";

import Portal from "@/components/Portal";
import { useUser } from "@/components/Shell";

export default function Page() {
  return <Portal user={useUser()} />;
}
