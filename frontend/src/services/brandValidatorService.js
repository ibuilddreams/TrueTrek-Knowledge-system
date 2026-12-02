import { backendClient } from "./apiClient";

export async function uploadMediaKit({ file, athleteContext } = {}) {
  const formData = new FormData();
  formData.append("file", file);
  if (athleteContext) formData.append("athlete_context", athleteContext);
  return backendClient.post("/brand-validator/reviews/", formData);
}

export async function getMediaKitReview(id) {
  return backendClient.get(`/brand-validator/reviews/${id}/`);
}

export async function getLatestMediaKitReview() {
  return backendClient.get("/brand-validator/reviews/latest/");
}

export async function getMediaKitReviews({ page = 1, pageSize = 10 } = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  return backendClient.get(`/brand-validator/reviews/?${params.toString()}`);
}

export async function deleteMediaKitReview(id) {
  return backendClient.delete(`/brand-validator/reviews/${id}/`);
}

// --- The Brand Kit builder -------------------------------------------------
// The questionnaire lives on the server (see `brand_validator/questionnaire.py`)
// so the form, its validation and the prompt it feeds cannot drift apart. The
// wizard renders whatever this returns.

export async function getBrandKitQuestions() {
  return backendClient.get("/brand-validator/brand-kits/questions/");
}

export async function createBrandKit(answers) {
  return backendClient.post("/brand-validator/brand-kits/", { answers });
}

export async function getBrandKit(id) {
  return backendClient.get(`/brand-validator/brand-kits/${id}/`);
}

export async function getLatestBrandKit() {
  return backendClient.get("/brand-validator/brand-kits/latest/");
}

export async function getBrandKits({ page = 1, pageSize = 10 } = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  return backendClient.get(`/brand-validator/brand-kits/?${params.toString()}`);
}

export async function deleteBrandKit(id) {
  return backendClient.delete(`/brand-validator/brand-kits/${id}/`);
}

/**
 * The kit as a PDF.
 *
 * Streamed through the API behind an owner check rather than served from a
 * MEDIA path, so there is never a URL to the document that outlives the
 * check — the rule `class_sessions` applies to a class's notes, and it
 * matters more here: this file carries a possibly-underage athlete's name,
 * city, email and sometimes a phone number.
 */
export async function downloadBrandKitDocument(id) {
  return backendClient.get(`/brand-validator/brand-kits/${id}/document/`, {
    responseType: "blob",
  });
}

/** Runs the brand review on a kit by hand — only needed when the automatic
 *  one could not start, which `validation_note` on the kit explains. */
export async function validateBrandKit(id) {
  return backendClient.post(`/brand-validator/brand-kits/${id}/validate/`, {});
}

export async function startSponsorMatches(id) {
  return backendClient.post(`/brand-validator/brand-kits/${id}/matches/`, {});
}

export async function getSponsorMatches(id) {
  return backendClient.get(`/brand-validator/brand-kits/${id}/matches/`);
}

export async function shareBrandKit(id, message = "") {
  return backendClient.post(`/brand-validator/brand-kits/${id}/share/`, { message });
}

// --- Admin: the introductions queue ---------------------------------------

export async function getSharedBrandKits({
  page = 1,
  pageSize = 10,
  introStatus = "",
  search = "",
} = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  if (introStatus) params.set("intro_status", introStatus);
  if (search) params.set("search", search);
  return backendClient.get(`/brand-validator/admin/brand-kits/?${params.toString()}`);
}

export async function getSharedBrandKit(id) {
  return backendClient.get(`/brand-validator/admin/brand-kits/${id}/`);
}

export async function updateBrandKitIntro(id, { introStatus, teamNotes }) {
  return backendClient.patch(`/brand-validator/admin/brand-kits/${id}/`, {
    intro_status: introStatus,
    ...(teamNotes === undefined ? {} : { team_notes: teamNotes }),
  });
}
