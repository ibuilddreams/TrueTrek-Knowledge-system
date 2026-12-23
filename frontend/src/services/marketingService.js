import { backendClient } from "./apiClient";

export async function getMyMarketing() {
  return backendClient.get("/marketing/me/");
}

export async function checkReferralCode(payload) {
  return backendClient.post("/marketing/referral/check/", payload);
}

export async function savePathwayCart(pathwayIds) {
  return backendClient.post("/marketing/cart/", { pathway_ids: pathwayIds });
}

export async function getTrialLesson() {
  return backendClient.get("/marketing/trial/");
}

export async function getActivationCalendar() {
  return backendClient.get("/marketing/calendar/");
}

export async function getActiveSprint() {
  return backendClient.get("/marketing/sprint/");
}

export async function getSponsorCodes() {
  return backendClient.get("/marketing/sponsor-codes/");
}

export async function createSponsorCode(payload) {
  return backendClient.post("/marketing/sponsor-codes/", payload);
}

export async function getSeasonalSprints() {
  return backendClient.get("/marketing/sprints/");
}

export async function createSeasonalSprint(payload) {
  return backendClient.post("/marketing/sprints/", payload);
}

export async function getImpactSnapshot() {
  return backendClient.get("/marketing/impact/");
}

export async function sendAllAccessInvites() {
  return backendClient.post("/marketing/all-access-invites/", {});
}

export async function saveCoachContact(payload) {
  return backendClient.post("/marketing/coach/", payload);
}

export async function saveWeeklyTarget(weeklyHours) {
  return backendClient.post("/marketing/weekly-target/", {
    weekly_hours: weeklyHours,
  });
}

export async function getDiagnostic() {
  return backendClient.get("/marketing/diagnostic/");
}

export async function submitDiagnostic(optionId) {
  return backendClient.post("/marketing/diagnostic/", { option_id: optionId });
}

export async function getRefresher() {
  return backendClient.get("/marketing/refresher/");
}

export async function submitRefresher(optionId) {
  return backendClient.post("/marketing/refresher/", { option_id: optionId });
}

export async function getReferrerCredit() {
  return backendClient.get("/marketing/referrer-credit/");
}

export async function saveReferrerCredit(amount) {
  return backendClient.post("/marketing/referrer-credit/", {
    referrer_credit_amount: amount,
  });
}
