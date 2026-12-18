import { backendClient } from "./apiClient";

export async function getMembershipPlans() {
  return backendClient.get("/memberships/plans/");
}

export async function getMyMembership() {
  return backendClient.get("/memberships/me/");
}

export async function checkoutMembership({ plan, interval }) {
  return backendClient.post("/memberships/checkout/", { plan, interval });
}

export async function cancelMembership() {
  return backendClient.post("/memberships/cancel/");
}
