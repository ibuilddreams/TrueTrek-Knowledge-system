import { backendClient } from "./apiClient";

/**
 * "Join our team" — the enquiry sent from `/join-our-team` by somebody who
 * would like to teach or advise here.
 *
 * Anonymous by design, the rule `partnershipsService` follows: a signup in
 * front of "I might like to teach for you" loses the people who were only
 * asking, so the endpoint is `AllowAny` and guarded by a throttle rather than
 * by a sign-in. It answers with nothing but a message — there is no page for
 * the sender to open, and an id would be a handle on somebody else's enquiry.
 *
 * **This is not the application.** A teacher's is `teacher_onboarding` and an
 * advisor's is `advisor_onboarding`; both need an account and both are read
 * by an admin. This is the step in front of those.
 */

/**
 * The two tracks and the social platforms the form may offer.
 *
 * Served rather than held in the browser so the picker and the validation
 * cannot disagree — `data/joinTeam.js` carries a fallback list for the case
 * where this request fails, and the page says nothing is lost if it does.
 */
export async function getJoinTeamOptions() {
  return backendClient.get("/join-team/options/");
}

export async function submitTeamEnquiry({
  track,
  name,
  email,
  focus,
  location,
  yearsOfExperience,
  linkedinUrl,
  socialLinks,
  feedback,
}) {
  return backendClient.post("/join-team/enquiries/", {
    track,
    name: name || "",
    email: email || "",
    focus: focus || "",
    location: location || "",
    // Omitted rather than sent as null when it was left blank: the column is
    // nullable and the serializer reads an absent value as no answer, which
    // is what an empty field means here.
    ...(yearsOfExperience ? { years_of_experience: Number(yearsOfExperience) } : {}),
    linkedin_url: linkedinUrl || "",
    // Only rows somebody actually filled in. A blank repeater row is an empty
    // control on screen, not an answer, and sending it would fail the URL
    // validator on something the sender never typed.
    social_links: (socialLinks || [])
      .filter((link) => link.url?.trim())
      .map((link) => ({ platform: link.platform, url: link.url.trim() })),
    feedback: feedback || "",
  });
}

/** The enquiries, for an admin. Read-only — see the view's docstring. */
export async function getTeamEnquiries({
  page = 1,
  pageSize = 10,
  status,
  track,
} = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  if (status) params.set("status", status);
  if (track) params.set("track", track);
  return backendClient.get(`/join-team/admin/enquiries/?${params.toString()}`);
}
