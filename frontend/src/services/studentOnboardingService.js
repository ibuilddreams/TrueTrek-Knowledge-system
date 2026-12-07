import { backendClient } from "./apiClient";

/**
 * Student onboarding — the application somebody who signed up as a student
 * completes, and an admin reviews.
 *
 * Shaped exactly like `teacherOnboardingService.js` and
 * `advisorOnboardingService.js`, because the three applications answer the
 * same questions in the same order and one portal gate pattern serves all
 * three. What differs is what is asked for: a date of birth, the school and
 * grade they are at, why they are applying, **a parent or guardian** (the
 * requirement neither sibling has), proof of enrollment or a transcript, and
 * a community commitment.
 *
 * **Not to be confused with `onboardingService.js`**, which is the pathway
 * questionnaire — a signed-in student answering questions so the product can
 * recommend a bundle. That runs *after* this one, because it ends in a
 * purchase.
 *
 * `getStudentOnboardingStatus` is the only call any signed-in user may make:
 * it answers "does this account need an approved student application, and has
 * it got one". Everything under `/me/` is the applicant's own, and everything
 * under `/admin/` is the review queue.
 */

export async function getStudentOnboardingStatus() {
  return backendClient.get("/student-onboarding/status/");
}

/**
 * The two lists the application's form is built from: the pathways an
 * applicant may say they are here for, and the grade levels they may be at.
 *
 * Fetched rather than held in `constants/studentOnboarding.js` because both
 * are derived server-side from live data (`student_onboarding/options.py`):
 * the pathways are the published catalog's own names, and the grades are
 * `courses/grades.py`' axis, so a student's answer and a course's range are
 * the same integers. One request because they are read by one page load.
 */
export async function getStudentOnboardingOptions() {
  return backendClient.get("/student-onboarding/options/");
}

// --- The applicant's own application ---

export async function getMyStudentApplication() {
  return backendClient.get("/student-onboarding/me/");
}

export async function updateMyStudentApplication(payload) {
  return backendClient.patch("/student-onboarding/me/", payload);
}

/**
 * Saves the verification step, which may carry a video file and therefore has
 * to go as multipart.
 *
 * `fields` takes scalars only — a multipart part is a string, so a list field
 * such as `goals` would arrive at DRF as one, which is why every other step
 * saves as JSON through `updateMyStudentApplication` above. A boolean goes as
 * "true"/"false", which DRF's BooleanField reads back correctly.
 */
export async function updateMyStudentApplicationVerification({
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
  return backendClient.patch("/student-onboarding/me/", formData);
}

export async function submitMyStudentApplication() {
  return backendClient.post("/student-onboarding/me/submit/", {});
}

// --- Parents and guardians ---

/**
 * One parent or guardian. Its own endpoints rather than a field on the
 * application, for the same reason the documents have their own: each entry
 * is a row with its own validation, added one at a time.
 *
 * The server refuses an entry whose email is the applicant's own — a
 * guardian's inbox is the only thing on a student's application the applicant
 * does not control, which is the whole reason this section is evidence rather
 * than a note.
 */
export async function addStudentGuardian({
  fullName,
  relationship,
  email,
  phoneNumber,
  livesWithStudent = true,
  isPrimary = false,
}) {
  return backendClient.post("/student-onboarding/me/guardians/", {
    full_name: fullName || "",
    relationship,
    email: email || "",
    phone_number: phoneNumber || "",
    lives_with_student: livesWithStudent,
    is_primary: isPrimary,
  });
}

export async function updateStudentGuardian(id, payload) {
  return backendClient.patch(`/student-onboarding/me/guardians/${id}/`, payload);
}

export async function deleteStudentGuardian(id) {
  return backendClient.delete(`/student-onboarding/me/guardians/${id}/`);
}

// --- Documents ---

/**
 * One uploaded document.
 *
 * The argument names are `CredentialUploadForm`'s, which this step reuses
 * rather than reimplementing — a school ID and a degree certificate are the
 * same rendering and uploading problem. The mapping onto this app's own
 * `document_type` happens here, in the one place that talks to the endpoint.
 */
export async function uploadStudentDocument({
  file,
  credentialType,
  title,
  institution,
  yearAwarded,
}) {
  const formData = new FormData();
  formData.append("document", file);
  formData.append("document_type", credentialType);
  formData.append("title", title);
  if (institution) formData.append("institution", institution);
  if (yearAwarded) formData.append("year_awarded", yearAwarded);
  return backendClient.post("/student-onboarding/me/documents/", formData);
}

export async function deleteStudentDocument(id) {
  return backendClient.delete(`/student-onboarding/me/documents/${id}/`);
}

// --- Admin review queue ---

export async function getAdminStudentApplications({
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
  return backendClient.get(`/student-onboarding/admin/?${params.toString()}`);
}

export async function getAdminStudentApplicationSummary() {
  return backendClient.get("/student-onboarding/admin/summary/");
}

export async function getAdminStudentApplication(id) {
  return backendClient.get(`/student-onboarding/admin/${id}/`);
}

export async function reviewStudentApplication(id, { status, reviewNotes }) {
  return backendClient.patch(`/student-onboarding/admin/${id}/`, {
    status,
    review_notes: reviewNotes || "",
  });
}
