import { backendClient } from "./apiClient";

/**
 * Advisor onboarding — the application somebody who signed up as an advisor
 * completes, and an admin reviews.
 *
 * Shaped exactly like `teacherOnboardingService.js`, because the two
 * applications answer the same questions in the same order and one portal gate
 * pattern serves both. What differs is what is asked for: a speciality taken
 * from the live council roster, places they *practise* rather than places they
 * teach, a professional licence or a resume rather than a degree or a resume,
 * and a safeguarding commitment on top of the identity declaration.
 *
 * `getAdvisorOnboardingStatus` is the only call any signed-in user may make:
 * it answers "does this account need an approved advisor application, has it
 * got one, and may it start one". Everything under `/me/` is the applicant's
 * own, and everything under `/admin/` is the review queue.
 */

export async function getAdvisorOnboardingStatus() {
  return backendClient.get("/advisor-onboarding/status/");
}

/**
 * The advisory specialities an application may be submitted under.
 *
 * Fetched rather than held in `constants/advisorOnboarding.js` because the
 * list is derived server-side from the live council roster
 * (`advisor_onboarding/categories.py`): a seat the client adds has to become
 * applicable without a frontend release.
 */
export async function getAdvisoryCategories() {
  return backendClient.get("/advisor-onboarding/categories/");
}

// --- The applicant's own application ---

/**
 * Opens an advisor application for a teacher who is already on the platform.
 *
 * The portal's own door into this app, and the counterpart of the public
 * signup form — which creates the row server-side as part of registering, so
 * it has no call of its own here. Those are the only two ways an application
 * begins; nothing creates one lazily on a read.
 *
 * It answers with the application either way: an account that already holds
 * one is handed that one back rather than refused, so a double-tapped button
 * or a second tab lands on the same draft.
 */
export async function startMyAdvisorApplication() {
  return backendClient.post("/advisor-onboarding/me/start/", {});
}

export async function getMyAdvisorApplication() {
  return backendClient.get("/advisor-onboarding/me/");
}

export async function updateMyAdvisorApplication(payload) {
  return backendClient.patch("/advisor-onboarding/me/", payload);
}

/**
 * Saves the verification step, which may carry a video file and therefore has
 * to go as multipart.
 *
 * `fields` takes scalars only — a multipart part is a string, so a list field
 * such as `expertise` would arrive at DRF as one, which is why every other
 * step saves as JSON through `updateMyAdvisorApplication` above. A boolean
 * goes as "true"/"false", which DRF's BooleanField reads back correctly.
 */
export async function updateMyAdvisorApplicationVerification({
  file,
  remove,
  fields = {},
} = {}) {
  const formData = new FormData();
  Object.entries(fields).forEach(([key, value]) => {
    formData.append(key, typeof value === "boolean" ? String(value) : (value ?? ""));
  });
  if (file) formData.append("verification_video", file);
  if (remove) formData.append("remove_verification_video", "true");
  return backendClient.patch("/advisor-onboarding/me/", formData);
}

export async function submitMyAdvisorApplication() {
  return backendClient.post("/advisor-onboarding/me/submit/", {});
}

// --- Where they practise now ---

/**
 * One place the applicant practises. Its own endpoints rather than a field on
 * the application, for the same reason the documents have their own: each
 * entry is a row with its own validation, added one at a time.
 *
 * The server refuses an entry carrying neither a profile link nor a
 * registration number, because an entry a reviewer cannot open or look up is
 * worth no more than the bio.
 */
export async function addAdvisorPractice({
  practiceType,
  organization,
  role,
  profileUrl,
  registrationNumber,
  regulator,
  startedYear,
  isCurrent = true,
}) {
  return backendClient.post("/advisor-onboarding/me/practice/", {
    practice_type: practiceType,
    organization: organization || "",
    role: role || "",
    profile_url: profileUrl || "",
    registration_number: registrationNumber || "",
    regulator: regulator || "",
    started_year:
      startedYear === "" || startedYear == null ? null : Number(startedYear),
    is_current: isCurrent,
  });
}

export async function updateAdvisorPractice(id, payload) {
  return backendClient.patch(`/advisor-onboarding/me/practice/${id}/`, payload);
}

export async function deleteAdvisorPractice(id) {
  return backendClient.delete(`/advisor-onboarding/me/practice/${id}/`);
}

// --- Documents ---

export async function uploadAdvisorCredential({
  file,
  credentialType,
  title,
  institution,
  yearAwarded,
}) {
  const formData = new FormData();
  formData.append("document", file);
  formData.append("credential_type", credentialType);
  formData.append("title", title);
  if (institution) formData.append("institution", institution);
  if (yearAwarded) formData.append("year_awarded", yearAwarded);
  return backendClient.post("/advisor-onboarding/me/credentials/", formData);
}

export async function updateAdvisorCredential(
  id,
  { file, credentialType, title, institution, yearAwarded },
) {
  const formData = new FormData();
  formData.append("credential_type", credentialType);
  formData.append("title", title);
  formData.append("institution", institution || "");
  formData.append("year_awarded", yearAwarded || "");
  // File is optional on edit — keep the existing upload when nothing new is chosen.
  if (file) formData.append("document", file);
  return backendClient.patch(`/advisor-onboarding/me/credentials/${id}/`, formData);
}

export async function deleteAdvisorCredential(id) {
  return backendClient.delete(`/advisor-onboarding/me/credentials/${id}/`);
}

// --- Admin review queue ---

export async function getAdminAdvisorApplications({
  page = 1,
  pageSize = 10,
  status,
  search,
} = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  if (status) params.set("status", status);
  if (search) params.set("search", search);
  return backendClient.get(`/advisor-onboarding/admin/?${params.toString()}`);
}

export async function getAdminAdvisorApplicationSummary() {
  return backendClient.get("/advisor-onboarding/admin/summary/");
}

export async function getAdminAdvisorApplication(id) {
  return backendClient.get(`/advisor-onboarding/admin/${id}/`);
}

export async function reviewAdvisorApplication(id, { status, reviewNotes }) {
  return backendClient.patch(`/advisor-onboarding/admin/${id}/`, {
    status,
    review_notes: reviewNotes || "",
  });
}
