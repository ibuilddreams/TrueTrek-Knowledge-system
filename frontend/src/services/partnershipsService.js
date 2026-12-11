import { backendClient } from "./apiClient";

/**
 * School partnerships — the licensing briefing request sent from the bottom
 * of `/partnerships` ("For schools").
 *
 * **This replaced a `mailto:` link.** There was no endpoint to send a school
 * enquiry to, and a form that silently discarded one would have been worse
 * than a form that did nothing — so opening the visitor's own mail client
 * with everything filled in was the honest option at the time. It is still
 * the wrong thing on a page an athletic director reaches from a phone or a
 * locked-down school laptop: a browser with no mail client configured opens
 * nothing at all, a webmail user is thrown out of the site into a compose
 * window, and in every case the person is handed the job of pressing send on
 * their own lead. Now the request is recorded and every admin is notified,
 * and the page says so.
 *
 * Anonymous by design: the people who send this have no account here and
 * never will, so the endpoint is `AllowAny` and guarded by a throttle rather
 * than by a sign-in. It answers with nothing but a message — there is no page
 * for the sender to open, and an id would be a handle on somebody else's
 * enquiry.
 */
export async function requestLicensingBriefing({
  name,
  role,
  school,
  email,
  studentCount,
  notes,
  estimateSummary,
}) {
  return backendClient.post("/partnerships/briefings/", {
    name: name || "",
    role: role || "",
    school: school || "",
    email: email || "",
    // Omitted rather than sent as null when they said "not sure yet": the
    // column is nullable and the serializer treats an absent value as no
    // answer, which is what that option means.
    ...(studentCount ? { student_count: studentCount } : {}),
    notes: notes || "",
    estimate_summary: estimateSummary || "",
  });
}

/** The enquiries, for an admin. Read-only — see the view's docstring. */
export async function getLicensingBriefings({ page = 1, pageSize = 10, status } = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  if (status) params.set("status", status);
  return backendClient.get(`/partnerships/admin/briefings/?${params.toString()}`);
}
