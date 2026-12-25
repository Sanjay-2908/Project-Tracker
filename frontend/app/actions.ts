"use server";

import { signIn } from "@/auth";
import { safePath } from "@/lib/safe-path";

export async function companySignIn(next: string) {
  await signIn("pingid", { redirectTo: `/sso-complete?next=${encodeURIComponent(safePath(next))}` });
}
