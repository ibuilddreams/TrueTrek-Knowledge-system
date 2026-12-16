import { backendClient } from "./apiClient";

/**
 * Teacher onboarding — the application a self-signed-up teacher completes and
 * an admin reviews.
 *
 * `getTeacherOnboardingStatus` is the only call any signed-in user may make:
 * it answers "does this account need an approved application, and has it got
 * one", and is what the teacher portal gates on. Everything under `/me/` is
 * the applicant's own, and everything under `/admin/` is the review queue.
 */

export async function getTeacherOnboardingStatus() {
  return backendClient.get("/teacher-onboarding/status/");
}

// --- The teacher's own application ---

export async function getMyTeacherApplication() {
  return backendClient.get("/teacher-onboarding/me/");
}

export async function updateMyTeacherApplication(payload) {
  return backendClient.patch("/teacher-onboarding/me/", payload);
}

/**
 * Saves the identity step, which may carry a video file and therefore has to
 * go as multipart.
 *
 * `fields` takes scalars only — a multipart part is a string, so a list field
 * such as `expertise` would arrive at DRF as one, which is why every other
 * step saves as JSON through `updateMyTeacherApplication` above. A boolean
 * goes as "true"/"false", which DRF's BooleanField reads back correctly.
 */
export async function updateMyTeacherApplicationVerification({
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
  return backendClient.patch("/teacher-onboarding/me/", formData);
}

// --- Where they teach now ---

/**
 * One place the applicant teaches. Its own endpoints rather than a field on
 * the application, for the same reason the documents have their own: each
 * entry is a row with its own validation, added one at a time.
 */
export async function addTeachingPlatform({
  platform,
  organization,
  profileUrl,
  role,
  learnersTaught,
  isCurrent = true,
}) {
  return backendClient.post("/teacher-onboarding/me/teaching/", {
    platform,
    organization: organization || "",
    profile_url: profileUrl || "",
    role: role || "",
    learners_taught: learnersTaught === "" || learnersTaught == null ? null : Number(learnersTaught),
    is_current: isCurrent,
  });
}

export async function updateTeachingPlatform(id, payload) {
  return backendClient.patch(`/teacher-onboarding/me/teaching/${id}/`, payload);
}

export async function deleteTeachingPlatform(id) {
  return backendClient.delete(`/teacher-onboarding/me/teaching/${id}/`);
}

export async function submitMyTeacherApplication() {
  return backendClient.post("/teacher-onboarding/me/submit/", {});
}

// --- Documents ---

export async function uploadTeacherCredential({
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
  return backendClient.post("/teacher-onboarding/me/credentials/", formData);
}

export async function updateTeacherCredential(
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
  return backendClient.patch(`/teacher-onboarding/me/credentials/${id}/`, formData);
}

export async function deleteTeacherCredential(id) {
  return backendClient.delete(`/teacher-onboarding/me/credentials/${id}/`);
}

// --- Admin review queue ---

export async function getAdminTeacherApplications({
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
  return backendClient.get(`/teacher-onboarding/admin/?${params.toString()}`);
}

export async function getAdminTeacherApplicationSummary() {
  return backendClient.get("/teacher-onboarding/admin/summary/");
}

export async function getAdminTeacherApplication(id) {
  return backendClient.get(`/teacher-onboarding/admin/${id}/`);
}

export async function reviewTeacherApplication(id, { status, reviewNotes }) {
  return backendClient.patch(`/teacher-onboarding/admin/${id}/`, {
    status,
    review_notes: reviewNotes || "",
  });
}
