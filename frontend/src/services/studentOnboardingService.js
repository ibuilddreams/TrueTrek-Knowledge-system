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
 * requirement neither sibling has), one identity document, and a community
 * commitment.
 *
 * **Which identity document depends on the applicant's age, and the two are
 * mutually exclusive** (Dec 2026): an applicant over eighteen attaches their
 * own government ID through `uploadStudentDocument`, while a minor attaches
 * nothing and the adult behind them carries that half — their confirmation,
 * their photo ID and their note all travel on `addStudentGuardian`.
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
 *
 * **Sent as multipart**, because for a minor applicant this row now carries
 * the adult's own photo ID as well as their contact details (Dec 2026). One
 * body shape rather than two, so a request with a file and one without cannot
 * drift apart — the cost is that a boolean travels as "true"/"false", which
 * DRF's BooleanField reads back correctly, exactly as
 * `updateMyStudentApplicationVerification` has it.
 */
export async function addStudentGuardian({
  fullName,
  relationship,
  email,
  phoneNumber,
  livesWithStudent = true,
  isPrimary = false,
  identityConfirmed = false,
  verificationComment = "",
  idDocument = null,
  idDocumentBack = null,
  faceVideo = null,
}) {
  const formData = new FormData();
  formData.append("full_name", fullName || "");
  formData.append("relationship", relationship);
  formData.append("email", email || "");
  formData.append("phone_number", phoneNumber || "");
  formData.append("lives_with_student", String(livesWithStudent));
  formData.append("is_primary", String(isPrimary));
  formData.append("identity_confirmed", String(identityConfirmed));
  formData.append("verification_comment", verificationComment || "");
  if (idDocument) formData.append("id_document", idDocument);
  if (idDocumentBack) formData.append("id_document_back", idDocumentBack);
  if (faceVideo) formData.append("face_video", faceVideo);
  return backendClient.post("/student-onboarding/me/guardians/", formData);
}

/**
 * Phase 1 — Gemini check that front + back are the same physical ID.
 * Camera must stay locked until this passes. Does not unlock Continue / Add.
 */
export async function verifyStudentIdSides({
  idDocument = null,
  idDocumentBack = null,
} = {}) {
  const formData = new FormData();
  formData.append("check", "same_card");
  if (idDocument) formData.append("id_document", idDocument);
  if (idDocumentBack) formData.append("id_document_back", idDocumentBack);
  return backendClient.post("/student-onboarding/me/verify-identity/", formData);
}

/**
 * Phase 2 — Gemini gate: front+back same card, and face matches the ID portrait.
 * Prefer `faceImage` (camera still); `faceVideo` is accepted as fallback.
 */
export async function verifyStudentIdentity({
  idDocument = null,
  idDocumentBack = null,
  faceImage = null,
  faceVideo = null,
} = {}) {
  const formData = new FormData();
  if (idDocument) formData.append("id_document", idDocument);
  if (idDocumentBack) formData.append("id_document_back", idDocumentBack);
  if (faceImage) formData.append("face_image", faceImage);
  if (faceVideo) formData.append("face_video", faceVideo);
  return backendClient.post("/student-onboarding/me/verify-identity/", formData);
}

export async function startDiditVerification(guardianId = null) {
  return backendClient.post("/student-onboarding/me/didit/session/", {
    ...(guardianId ? { guardian_id: guardianId } : {}),
  });
}

export async function refreshDiditVerification(guardianId = null) {
  return backendClient.post("/student-onboarding/me/didit/status/", {
    ...(guardianId ? { guardian_id: guardianId } : {}),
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
  fileBack = null,
  credentialType,
  title,
  institution,
  yearAwarded,
}) {
  // `credentialType` is `CredentialUploadForm`'s name for it; this app's
  // field is `document_type`, and the mapping lives here rather than in the
  // component — the API says what the model says. `fileBack` is the back of
  // a government ID / passport (required for adult applicants).
  const formData = new FormData();
  formData.append("document", file);
  if (fileBack) formData.append("document_back", fileBack);
  formData.append("document_type", credentialType);
  formData.append("title", title);
  if (institution) formData.append("institution", institution);
  if (yearAwarded) formData.append("year_awarded", yearAwarded);
  return backendClient.post("/student-onboarding/me/documents/", formData);
}

export async function updateStudentDocument(
  id,
  { file, fileBack = null, credentialType, title, institution, yearAwarded },
) {
  const formData = new FormData();
  formData.append("document_type", credentialType);
  formData.append("title", title);
  formData.append("institution", institution || "");
  formData.append("year_awarded", yearAwarded || "");
  // File is optional on edit — keep the existing upload when nothing new is chosen.
  if (file) formData.append("document", file);
  if (fileBack) formData.append("document_back", fileBack);
  return backendClient.patch(`/student-onboarding/me/documents/${id}/`, formData);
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
