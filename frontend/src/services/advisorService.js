import { backendClient } from "./apiClient";

// A few seconds above the backend's own single-attempt Gemini timeout
// (advisor/services.py::CHAT_TIMEOUT_SECONDS = 20s) — this is a safety net for
// a genuinely hung connection, not the primary timeout; the backend already
// fails fast and returns a friendly error well before this fires in the
// normal "Gemini is just slow" case.
const ADVISOR_CHAT_TIMEOUT_MS = 30000;

/**
 * Request strategic advice from the Gemini-backed advisor API. Backed by the
 * Django backend's /api/advisor/chat/ endpoint (ai_courses' Gemini provider),
 * not the browser or a Next.js route — the GEMINI_API_KEY only ever lives
 * server-side.
 */
export async function requestAdvisorAdvice({ scenario, systemPrompt, advisorName }) {
  const response = await backendClient.post(
    "/advisor/chat/",
    { scenario, systemPrompt, advisorName },
    { timeoutMs: ADVISOR_CHAT_TIMEOUT_MS },
  );
  return response.data;
}

/**
 * Send a question from the public homepage to one named advisor.
 *
 * Deliberately **not** `requestAdvisorAdvice`: nothing is generated and
 * nothing comes back but a receipt. The question is stored against the
 * advisor and they answer it themselves from their portal, by email to the
 * address given here — which is why this takes an address and the chat
 * endpoint does not.
 *
 * The advisor is named by slug, the same slug `data/advisoryCouncil.js` and
 * `backend/advisor/council.py` both hold, so the static homepage never has to
 * fetch the roster before it can draw its form.
 *
 * `kind` is "QUESTION" or "MEETING". A meeting request carries `preferredAt`
 * — an **ISO instant**, which is why the caller must convert the picker's
 * value with `dateTimeInputValueToIso` and never `new Date(...)`: the picker
 * speaks the programme's clock, not the browser's.
 */
export async function sendAdvisorInquiry({
  advisorSlug,
  name,
  email,
  question,
  topic,
  advisorName,
  kind = "QUESTION",
  preferredAt = null,
}) {
  const response = await backendClient.post("/advisor/inquiries/", {
    advisorSlug,
    name,
    email,
    question,
    topic,
    advisorName,
    kind,
    preferredAt,
  });
  return response.data;
}

/** The advisor's own inbox of homepage questions. */
export async function getAdvisorInquiries() {
  return backendClient.get("/advisor/inquiries/mine/");
}

/** Mark one of them read or answered — the only thing an advisor may write. */
export async function setAdvisorInquiryStatus(inquiryId, status) {
  return backendClient.patch(`/advisor/inquiries/mine/${inquiryId}/`, { status });
}

// ---------------------------------------------------------------------------
// Human advisors: the roster, their calendar, and meetings with them.
//
// The AI advisors are deliberately absent from all of this. They are frontend
// personas with no server state (`data/advisors.js`), answered by the chat
// endpoint above — there is nothing to book and nobody to notify.
// ---------------------------------------------------------------------------

/** Every bookable human advisor — a flagged, active teacher. */
export async function getAdvisors() {
  return backendClient.get("/advisor/advisors/");
}

/** Bookable slots for one advisor, as ISO instants plus their length. */
export async function getAdvisorSlots(advisorId, { days } = {}) {
  const query = days ? `?days=${encodeURIComponent(days)}` : "";
  return backendClient.get(`/advisor/advisors/${advisorId}/slots/${query}`);
}

/** Every meeting the caller is a party to — one endpoint, both portals. */
export async function getAdvisorMeetings() {
  return backendClient.get("/advisor/meetings/");
}

export async function requestAdvisorMeeting({ advisorId, topic, details, scheduledAt }) {
  return backendClient.post("/advisor/meetings/", {
    advisor_id: advisorId,
    topic,
    details,
    scheduled_at: scheduledAt,
  });
}

/** The advisor confirms or declines. A decline needs a reason — the server
 *  refuses one without, because silence reads to a student as being ignored. */
export async function respondToAdvisorMeeting(meetingId, { accept, note }) {
  return backendClient.post(`/advisor/meetings/${meetingId}/respond/`, { accept, note });
}

export async function cancelAdvisorMeeting(meetingId, { reason } = {}) {
  return backendClient.post(`/advisor/meetings/${meetingId}/cancel/`, { reason });
}

/**
 * Opens the video room: mints an Agora token for this person, on this
 * meeting, at this moment. Shaped to match `joinClassSession` so it can be
 * handed straight to `useAgoraCall` as its `joinRequest`.
 */
export async function joinAdvisorMeeting(meetingId) {
  return backendClient.post(`/advisor/meetings/${meetingId}/room/`);
}

/**
 * The leave half of `useAgoraCall`'s contract.
 *
 * An advisor meeting records arrival only, and has no recording or write-up
 * to finish, so there is nothing for the server to be told on the way out —
 * unlike a class, where the leave decides whether the notes are written. The
 * hook always calls a leave request, so this is the honest no-op rather than
 * an endpoint that exists only to be called.
 */
export async function leaveAdvisorMeeting() {
  return { data: null };
}

/** The advisor's own weekly availability pattern. */
export async function getMyAdvisorAvailability() {
  return backendClient.get("/advisor/availability/");
}

export async function saveMyAdvisorAvailability(windows) {
  return backendClient.put("/advisor/availability/", { windows });
}

// ---------------------------------------------------------------------------
// Admin → Advisors.
//
// Read-only, all four. An admin's one write against an advisor is the
// `is_advisor` flag on the account itself, which lives in Admin → Teachers
// (`updateTeacher`) — nothing here edits a question somebody really sent or a
// meeting somebody is expecting to attend.
//
// Deliberately **not** `getAdvisors()` above: that is the student's picker and
// drops anybody suspended or deactivated, which is exactly the advisor an
// admin most needs to be able to open.
// ---------------------------------------------------------------------------

/** Every teacher flagged as an advisor, with what is waiting on each of them. */
export async function getAdminAdvisors() {
  return backendClient.get("/advisor/admin/advisors/");
}

/** One advisor's account plus the weekly pattern they take meetings in. */
export async function getAdminAdvisor(advisorId) {
  return backendClient.get(`/advisor/admin/advisors/${advisorId}/`);
}

/** The questions and meeting requests that advisor received from the website. */
export async function getAdminAdvisorInquiries(advisorId) {
  return backendClient.get(`/advisor/admin/advisors/${advisorId}/inquiries/`);
}

/** Everything on that advisor's calendar, newest first. */
export async function getAdminAdvisorMeetings(advisorId) {
  return backendClient.get(`/advisor/admin/advisors/${advisorId}/meetings/`);
}

/**
 * The Q&A threads signed-in students opened with that advisor.
 *
 * Deliberately not `messagingService`'s conversation endpoints: those are
 * scoped to the caller's own threads, and an admin is not a participant in
 * any of these. Reading one changes nothing — marking a conversation read is
 * its own endpoint over in `messaging`, so opening a thread here cannot clear
 * the advisor's unread badge out from under them.
 */
export async function getAdminAdvisorConversations(advisorId) {
  return backendClient.get(`/advisor/admin/advisors/${advisorId}/conversations/`);
}

/** One of those threads: the conversation and its messages, oldest first. */
export async function getAdminAdvisorConversationMessages(advisorId, conversationId) {
  return backendClient.get(
    `/advisor/admin/advisors/${advisorId}/conversations/${conversationId}/messages/`,
  );
}

/**
 * Reply in an advisor–student thread as admin.
 * `asRole` is `"admin"` or `"advisor"` — what the student should read the
 * line as. The server always stores the advisor as sender so both seats keep
 * their left/right layout.
 */
export async function sendAdminAdvisorConversationMessage(
  advisorId,
  conversationId,
  { body, asRole },
) {
  return backendClient.post(
    `/advisor/admin/advisors/${advisorId}/conversations/${conversationId}/messages/`,
    { body, as_role: asRole },
  );
}
