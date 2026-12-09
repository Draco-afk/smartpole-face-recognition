// Who gets the phone site, and where it opens.
export const PHONE_MAX_WIDTH = 760;

/** Guards and executives carry the phone site; admins open it by hand. */
export const isMobileRole = (role) => role === "security" || role === "executive";

/** Where to land right after login. */
export const homeFor = (user, width) => (isMobileRole(user?.role) && width <= PHONE_MAX_WIDTH ? "/m" : "/");

/** The first page of /m: a guard's job is alerts, everyone else wants the overview. */
export const mobileHome = (role) => (role === "security" ? "/m/alerts" : "/m/overview");
