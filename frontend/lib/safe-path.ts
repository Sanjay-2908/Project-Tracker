/** Only same-site paths, so sign-in can never redirect elsewhere. */
export const safePath = (value: string | null) =>
  value && /^\/(?![\/\\])[\w\-./]*$/.test(value) ? value : "/";
