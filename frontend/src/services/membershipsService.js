import { backendClient } from "./apiClient";

export async function getMembershipPlans() {
  return backendClient.get("/memberships/plans/");
}

export async function getMyMembership() {
  return backendClient.get("/memberships/me/");
}

export async function checkoutMembership({ plan, interval, sponsorCode }) {
  return backendClient.post("/memberships/checkout/", {
    plan,
    interval,
    ...(sponsorCode ? { sponsor_code: sponsorCode } : {}),
  });
}

export async function cancelMembership() {
  return backendClient.post("/memberships/cancel/");
}

export async function pauseMembership() {
  return backendClient.post("/memberships/pause/");
}

export async function resumeMembership() {
  return backendClient.post("/memberships/resume/");
}
