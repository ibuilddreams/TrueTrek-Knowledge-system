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
