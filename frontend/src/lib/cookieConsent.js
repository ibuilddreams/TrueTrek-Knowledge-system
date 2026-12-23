import { COOKIE_CONSENT } from "@/constants/cookies";
import { getClientCookie, setClientCookie } from "@/utils/cookies";

export function readCookieConsent() {
  const value = getClientCookie(COOKIE_CONSENT);
  return value === "accepted" || value === "rejected" ? value : null;
}

export function saveCookieConsent(choice) {
  setClientCookie(COOKIE_CONSENT, choice, 365);
}
