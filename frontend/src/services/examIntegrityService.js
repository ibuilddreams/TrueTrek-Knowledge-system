import { backendClient } from "./apiClient";

/**
 * Supervised exams: the conditions, the consent, the violation log and the
 * screen recording.
 *
 * Everything here is scoped by the server to the caller — a student reaches
 * only their own sitting, a reviewer only the courses they teach — so there
 * is no id to be careful with on this side. The one exception is
 * `getGuardianConsentRequest` / `grantGuardianConsent`, which carry a signed
 * token instead of a session because the person answering them has no
 * account at all.
 */

const BASE = "/exam-integrity";

/** What this quiz asks of the room, and what the student still has to do. */
export async function getExamConditions(quizId) {
  return backendClient.get(`${BASE}/quizzes/${quizId}/conditions/`);
}

export async function acceptStudentExamConsent() {
  return backendClient.post(`${BASE}/consent/student/`);
}

/** Asks us to email the adult on this student's application. */
export async function requestGuardianExamConsent(quizId) {
  return backendClient.post(`${BASE}/consent/guardian/request/`, { quiz: quizId });
}

export async function getExamSession(sessionId) {
  return backendClient.get(`${BASE}/sessions/${sessionId}/`);
}

export async function acknowledgeExamSession(sessionId) {
  return backendClient.post(`${BASE}/sessions/${sessionId}/acknowledge/`);
}

/**
 * Reports one thing the browser saw.
 *
 * The reply carries the warning *and* whether the paper now has to end, so
 * the student is told in the same round trip that reported it — a second
 * call would put the warning seconds after the moment it is about.
 */
export async function reportExamEvent(sessionId, { eventType, detail, metadata } = {}) {
  return backendClient.post(`${BASE}/sessions/${sessionId}/events/`, {
    event_type: eventType,
    detail: detail || "",
    client_timestamp: new Date().toISOString(),
    metadata: metadata || {},
  });
}

export async function setExamRecordingStatus(sessionId, { status, detail } = {}) {
  return backendClient.post(`${BASE}/sessions/${sessionId}/recording/status/`, {
    status,
    detail: detail || "",
  });
}

/**
 * One slice of the screen recording.
 *
 * `clientKey` is what makes a retry after a timeout one row on the server
 * rather than two copies of the same minute, and `end` is the browser saying
 * the paper is finished — which is what closes the sitting, because at the
 * moment the student presses Submit the last slice is still on its way up.
 */
export async function uploadExamRecording(
  sessionId,
  { blob, clientKey, durationSeconds, end = false } = {},
) {
  const form = new FormData();
  form.append("recording", blob, `exam-${sessionId}-${clientKey}.webm`);
  form.append("client_key", clientKey);
  if (durationSeconds != null) form.append("duration_seconds", String(durationSeconds));
  form.append("end", end ? "true" : "false");
  return backendClient.post(`${BASE}/sessions/${sessionId}/recording/`, form);
}

export async function endExamSession(sessionId) {
  return backendClient.post(`${BASE}/sessions/${sessionId}/end/`);
}

// --- The adult, answering the link we mailed them ------------------------

export async function getGuardianConsentRequest({ uid, token }) {
  const params = new URLSearchParams({ uid, token });
  return backendClient.get(`${BASE}/consent/guardian/?${params.toString()}`, {
    skipAuth: true,
  });
}

export async function grantGuardianConsent({ uid, token }) {
  return backendClient.post(
    `${BASE}/consent/guardian/`,
    { uid, token },
    { skipAuth: true },
  );
}

// --- The reviewer ---------------------------------------------------------

export async function getExamSessions({
  page = 1,
  pageSize = 10,
  quiz,
  course,
  student,
  attempt,
  flagged,
} = {}) {
  const params = new URLSearchParams();
  params.set("page", String(page));
  params.set("page_size", String(pageSize));
  if (quiz) params.set("quiz", quiz);
  if (course) params.set("course", course);
  if (student) params.set("student", student);
  if (attempt) params.set("attempt", attempt);
  if (flagged) params.set("flagged", "true");
  return backendClient.get(`${BASE}/review/sessions/?${params.toString()}`);
}

export async function getExamSessionReview(sessionId) {
  return backendClient.get(`${BASE}/review/sessions/${sessionId}/`);
}

/**
 * One slice of a recording, as a blob.
 *
 * Downloaded rather than linked for the reason `ClassSessionCard` downloads
 * a class's notes: the file is behind a permission check on the API and has
 * no URL of its own, which is the point — this is video of a named child's
 * desktop.
 */
export async function getExamRecordingSegment(segmentId) {
  return backendClient.get(`${BASE}/review/segments/${segmentId}/`, {
    responseType: "blob",
  });
}

// --- The policy, for whoever owns the paper -------------------------------

export async function getExamIntegrityPolicy(quizId) {
  return backendClient.get(`${BASE}/policies/${quizId}/`);
}

export async function saveExamIntegrityPolicy(quizId, payload) {
  return backendClient.put(`${BASE}/policies/${quizId}/`, payload);
}
