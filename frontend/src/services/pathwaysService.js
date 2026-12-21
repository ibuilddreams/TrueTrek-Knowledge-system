import { backendClient } from "./apiClient";

export async function getPublicPathways({ page = 1, pageSize = 100, search, audience } = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  if (search) params.set("search", search);
  if (audience) params.set("audience", audience);
  return backendClient.get(`/pathways/public/?${params.toString()}`);
}

// The fixed audience list, used by the admin pathway form to offer the
// audience cards a pathway can belong to.
export async function getPathwayAudiences() {
  return backendClient.get("/pathways/audiences/");
}

export async function getPublicPathwayById(id) {
  return backendClient.get(`/pathways/public/${id}/`);
}

// Slug form of the above, used by the public pathway page (/pathways/<slug>).
// The id form stays for callers that already hold one (home teaser, onboarding).
export async function getPublicPathwayBySlug(slug) {
  return backendClient.get(`/pathways/public/${slug}/`);
}

export async function getAdminPathways({ pageSize = 100, search, status } = {}) {
  const params = new URLSearchParams();
  params.set("page_size", pageSize);
  if (search) params.set("search", search);
  if (status) params.set("status", status);
  return backendClient.get(`/pathways/?${params.toString()}`);
}

export async function getPathwayById(id) {
  return backendClient.get(`/pathways/${id}/`);
}

export async function createPathway(payload) {
  return backendClient.post("/pathways/", payload);
}

export async function updatePathway(id, payload) {
  return backendClient.patch(`/pathways/${id}/`, payload);
}

export async function deletePathway(id) {
  return backendClient.delete(`/pathways/${id}/`);
}

export async function attachCourseToPathway(pathwayId, courseId, tierId = null) {
  // `tier` is optional: left out, the course lands in the pathway unfiled,
  // which is what every attachment did before pathway tiers existed.
  const payload = { course: courseId };
  if (tierId) payload.tier = tierId;
  return backendClient.post(`/pathways/${pathwayId}/courses/`, payload);
}

export async function detachCourseFromPathway(pathwayId, courseId) {
  return backendClient.delete(`/pathways/${pathwayId}/courses/${courseId}/`);
}

export async function reorderPathwayCourses(pathwayId, entries) {
  return backendClient.patch(`/pathways/${pathwayId}/courses/order/`, entries);
}

// --- Pathway tiers -----------------------------------------------------------
// The bands *inside* one pathway (Pathway > Tier > Course). Not the `tiers`
// app's ladder, which groups whole pathways and lives in `tiersService.js`.

export async function getPathwayTiers(pathwayId) {
  return backendClient.get(`/pathways/${pathwayId}/tiers/`);
}

export async function createPathwayTier(pathwayId, payload) {
  return backendClient.post(`/pathways/${pathwayId}/tiers/`, payload);
}

export async function updatePathwayTier(pathwayId, tierId, payload) {
  return backendClient.patch(`/pathways/${pathwayId}/tiers/${tierId}/`, payload);
}

// Deletes the band only — its courses stay attached to the pathway, unfiled.
export async function deletePathwayTier(pathwayId, tierId) {
  return backendClient.delete(`/pathways/${pathwayId}/tiers/${tierId}/`);
}

export async function reorderPathwayTiers(pathwayId, entries) {
  return backendClient.patch(`/pathways/${pathwayId}/tiers/order/`, entries);
}

// Moves one attached course into a band, or out of every band (`tierId: null`).
export async function setPathwayCourseTier(pathwayId, pathwayCourseId, tierId) {
  return backendClient.patch(
    `/pathways/${pathwayId}/courses/${pathwayCourseId}/tier/`,
    { tier: tierId ?? null }
  );
}

export async function getBundleRules() {
  return backendClient.get("/pathways/bundle-rules/");
}

export async function createBundleRule(payload) {
  return backendClient.post("/pathways/bundle-rules/", payload);
}

export async function updateBundleRule(id, payload) {
  return backendClient.patch(`/pathways/bundle-rules/${id}/`, payload);
}

export async function deleteBundleRule(id) {
  return backendClient.delete(`/pathways/bundle-rules/${id}/`);
}

export async function checkoutPathways(pathwayIds, voucherCode) {
  return backendClient.post("/pathways/checkout/", {
    pathway_ids: pathwayIds,
    ...(voucherCode ? { voucher_code: voucherCode } : {}),
  });
}

export async function getMyPathways() {
  return backendClient.get("/pathways/mine/");
}

// --- Custom ("build your own") pathways -------------------------------------
// Student-owned bundles. Every endpoint is owner-scoped server-side; buying one
// goes through the shared `checkoutPathways` above.

export async function getMyCustomPathways() {
  return backendClient.get("/pathways/custom/");
}

export async function createCustomPathway(payload) {
  return backendClient.post("/pathways/custom/", payload);
}

export async function updateCustomPathway(id, payload) {
  return backendClient.patch(`/pathways/custom/${id}/`, payload);
}

export async function deleteCustomPathway(id) {
  return backendClient.delete(`/pathways/custom/${id}/`);
}
