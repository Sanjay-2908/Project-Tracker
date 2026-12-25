"use client";

import Users from "@/components/Users";
import { useUser } from "@/components/Shell";

export default function Page() {
  return <Users me={useUser()} />;
}
