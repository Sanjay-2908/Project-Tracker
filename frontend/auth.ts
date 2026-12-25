import NextAuth from "next-auth";

/**
 * Company sign-in (OpenID Connect with PKCE). IT supplies the issuer, client ID
 * and secret; the redirect URI to register is <app address>/sso/callback/pingid.
 */
export const { handlers, signIn, auth } = NextAuth({
  basePath: "/sso",
  secret: process.env.AUTH_SECRET || undefined,
  pages: { signIn: "/", error: "/sso-complete" },
  providers: process.env.OIDC_ISSUER
    ? [{
        id: "pingid",
        name: "Company account",
        type: "oidc",
        issuer: process.env.OIDC_ISSUER,
        clientId: process.env.OIDC_CLIENT_ID,
        clientSecret: process.env.OIDC_CLIENT_SECRET,
        checks: ["pkce", "state", "nonce"],
        authorization: { params: { scope: "openid email profile" } },
      }]
    : [],
});
