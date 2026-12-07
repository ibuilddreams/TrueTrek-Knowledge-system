import { apiClient, backendClient } from "./apiClient";
import { AUTH_COOKIE, AUTH_ROLES, BACKEND_ROLE_MAP } from "@/constants/auth";
import {
  getClientCookie,
  removeClientCookie,
  setClientCookie,
} from "@/utils/cookies";

/**
 * Auth service — all session persistence goes through httpOnly cookies
 * via these endpoints. Redux only mirrors public user state.
 */
export async function login({ email, password, role, name }) {
  return apiClient.post("/api/auth/login", {
    email,
    password,
    role: role || AUTH_ROLES.STUDENT,
    name,
  });
}

export async function loginAsStudent({ email, password, name }) {
  return login({
    email,
    password,
    role: AUTH_ROLES.STUDENT,
    name,
  });
}

export async function loginAsFaculty({ email, password, name }) {
  return login({
    email,
    password,
    role: AUTH_ROLES.FACULTY,
    name,
  });
}

export async function logout() {
  return apiClient.post("/api/auth/logout", {});
}

export async function fetchCurrentUser() {
  return apiClient.get("/api/auth/me", { skipAuth: true });
}

function toPublicBackendUser(rawUser) {
  return {
    id: rawUser.id,
    email: rawUser.email,
    name: rawUser.full_name || `${rawUser.first_name} ${rawUser.last_name}`.trim(),
    role: BACKEND_ROLE_MAP[rawUser.role] || AUTH_ROLES.GUEST,
    isAdvisor: Boolean(rawUser.is_advisor),
  };
}

// `remember` is the sign-in dialog's "Keep me signed in on this device".
// Ticked (the default, and what every other entry point passes) the session
// cookies carry the usual year; unticked they become session cookies and the
// browser drops them when it closes.
function persistBackendSession(responseData, { remember = true } = {}) {
  const { access_token, refresh_token, user } = responseData || {};
  const publicUser = toPublicBackendUser(user);
  const days = remember ? 365 : null;

  setClientCookie(AUTH_COOKIE.ACCESS_TOKEN, access_token, days);
  setClientCookie(AUTH_COOKIE.REFRESH_TOKEN, refresh_token, days);
  setClientCookie(AUTH_COOKIE.USER, JSON.stringify(publicUser), days);
  setClientCookie(AUTH_COOKIE.PERSIST, remember ? "1" : "0", days);

  return { user: publicUser };
}

export async function loginWithCredentials({ email, password, remember = true }) {
  const response = await backendClient.post("/auth/login/", {
    email,
    password,
  });
  return persistBackendSession(response?.data, { remember });
}

// `role` is the backend role the visitor picked on the signup form — "STUDENT"
// or "TEACHER" (users.CustomUser.Roles). The endpoint accepts those two only
// and defaults to STUDENT when it is omitted, so it stays optional here.
export async function signup({ username, firstName, lastName, email, password, role }) {
  const response = await backendClient.post("/auth/signup/", {
    username,
    first_name: firstName,
    last_name: lastName,
    email,
    password,
    ...(role ? { role } : {}),
  });
  return {
    ...persistBackendSession(response?.data),
    // Whether the confirmation link actually left the server: true sent,
    // false the mailer refused it, null not attempted yet. The screen has to
    // tell those apart — promising "check your inbox" over a send that failed
    // is what sends somebody to an empty mailbox wondering what they did
    // wrong.
    emailVerificationSent: response?.data?.email_verification_sent ?? null,
  };
}

// `credential` is the ID token JWT Google's Identity Services callback hands
// back (see GoogleSignInButton.jsx) — the backend verifies it against
// GOOGLE_CLIENT_ID and either logs in the matching account or creates a new
// STUDENT one.
export async function loginWithGoogle(credential) {
  const response = await backendClient.post("/auth/google/", { credential });
  return persistBackendSession(response?.data);
}

export async function forgotPassword({ email }) {
  const response = await backendClient.post("/auth/forgot-password/", {
    email,
  });
  return response?.message;
}

export async function resetPassword({ uid, token, newPassword, confirmPassword }) {
  const response = await backendClient.post("/auth/reset-password/", {
    uid,
    token,
    new_password: newPassword,
    confirm_password: confirmPassword,
  });
  return response?.message;
}

/**
 * Confirms an email address from the link that was sent to it.
 *
 * Deliberately **not** sent with the caller's credentials — `backendClient`
 * attaches a bearer token when there is one, and the server ignores it here:
 * the uid/token pair out of the link is the whole credential, so the link
 * works in whatever browser the person reads their mail in, signed in or not.
 *
 * Resolves to `{ message, alreadyVerified }` — following the same link twice
 * is an ordinary thing somebody does, and a mail client prefetching it does
 * it without being asked, so the second time is a success that says so rather
 * than a failure.
 */
export async function verifyEmail({ uid, token }) {
  const response = await backendClient.post("/auth/verify-email/", { uid, token });
  return {
    message: response?.message,
    alreadyVerified: Boolean(response?.data?.already_verified),
  };
}

/**
 * Sends a fresh confirmation link to the signed-in user's own address.
 *
 * There is no email parameter on purpose: the endpoint only ever mails the
 * caller's own address, which is what keeps it from being an account
 * enumeration oracle or a way to mail a stranger on demand.
 */
export async function resendVerificationEmail() {
  const response = await backendClient.post("/auth/resend-verification/", {});
  return {
    message: response?.message,
    sent: Boolean(response?.data?.sent),
  };
}

export function getStoredBackendUser() {
  const accessToken = getClientCookie(AUTH_COOKIE.ACCESS_TOKEN);
  const rawUser = getClientCookie(AUTH_COOKIE.USER);
  if (!accessToken || !rawUser) return null;
  try {
    return JSON.parse(rawUser);
  } catch {
    return null;
  }
}

/**
 * Records that this session's account is now an advisor.
 *
 * `is_advisor` is read off the account when a session is created and mirrored
 * into the user cookie, so a flag granted *after* sign-in — which is exactly
 * what approving an advisor application does, and what an admin ticking the
 * box in Admin → Teachers has always done — is invisible to this browser
 * until the next sign-in. That would leave a freshly approved advisor
 * watching their application banner clear while the advisor tab it unlocks
 * stays missing.
 *
 * It is only ever called when the **server** has said so
 * (`/advisor-onboarding/status/` reporting the application approved), never
 * optimistically, and it only ever turns the flag on: withdrawing an advisor
 * is an admin clearing the flag or suspending the account, and the server is
 * what refuses anything real either way.
 *
 * Returns the updated public user, or null when there is no session to
 * update or it already says so — so the caller can tell "nothing to do" from
 * "changed", and re-running it is a no-op.
 */
export function markSessionAsAdvisor() {
  const user = getStoredBackendUser();
  if (!user || user.isAdvisor) return null;

  const updated = { ...user, isAdvisor: true };
  // The same lifetime the session was created with, so this never silently
  // promotes a "don't keep me signed in" session to a year-long cookie.
  const days = getClientCookie(AUTH_COOKIE.PERSIST) === "0" ? null : 365;
  setClientCookie(AUTH_COOKIE.USER, JSON.stringify(updated), days);
  return updated;
}

export function clearBackendSession() {
  removeClientCookie(AUTH_COOKIE.ACCESS_TOKEN);
  removeClientCookie(AUTH_COOKIE.REFRESH_TOKEN);
  removeClientCookie(AUTH_COOKIE.USER);
  // The "keep me signed in" choice belongs to the session that set it, so it
  // goes out with the rest of them rather than being inherited by whoever
  // signs in next on this browser.
  removeClientCookie(AUTH_COOKIE.PERSIST);
}
