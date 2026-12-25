import { createHmac } from "node:crypto";
import { NextRequest } from "next/server";
import { auth } from "@/auth";
import { safePath } from "@/lib/safe-path";

/** Turns a finished company sign-in into an application session on the backend. */
export async function GET(request: NextRequest) {
  const session = await auth().catch(() => null);
  const email = session?.user?.email?.toLowerCase();
  const secret = process.env.SSO_SHARED_SECRET;
  const headers = new Headers();
  let target = "/?sso_error=1";

  if (email && secret) {
    const name = session!.user!.name || email.split("@")[0];
    const expires = Math.floor(Date.now() / 1000) + 30;
    const signature = createHmac("sha256", secret).update(`${email}\n${name}\n${expires}`).digest("hex");
    const response = await fetch(`${process.env.BACKEND_URL || "http://127.0.0.1:8000"}/api/auth/sso`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Requested-With": "tracker" },
      body: JSON.stringify({ email, name, expires, signature }),
    });
    if (response.ok) {
      for (const cookie of response.headers.getSetCookie()) headers.append("Set-Cookie", cookie);
      target = safePath(request.nextUrl.searchParams.get("next"));
    }
  }
  // The backend session is the only one kept: drop the temporary sign-in cookies.
  for (const { name } of request.cookies.getAll()) {
    if (name.includes("authjs.session-token")) {
      headers.append("Set-Cookie", `${name}=; Path=/; Max-Age=0; HttpOnly${name.startsWith("__Secure-") ? "; Secure" : ""}`);
    }
  }
  headers.set("Location", target); // relative, so it works behind any host name
  return new Response(null, { status: 303, headers });
}
