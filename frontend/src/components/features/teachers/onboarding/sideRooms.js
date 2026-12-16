/**
 * The two portal screens an applicant may open while their application is
 * still theirs to finish.
 *
 * Neither is a learning, teaching or advising surface: one is how somebody
 * still drafting reaches the admin who will read it, the other is their own
 * account details. Both used to be let *past* the onboarding gate entirely,
 * which meant opening either one handed a half-finished applicant the portal's
 * own frame — a rail listing every screen, a top bar, and a dashboard tab that
 * was not locked. The gate now catches them and the application screen renders
 * them as side rooms with a way back (`OnboardingSideRoom`), so there is still
 * a door out of the application and it no longer leads into the portal.
 *
 * Shared by all three applications, and read in two places that must agree:
 * the portal route, which turns a slug into a side room, and the gates, which
 * hand it to their screen.
 */
export const SIDE_ROOM_SLUGS = ["profile", "messages"];

/** The side room this slug asks for, or null for the application itself. */
export function sideRoomForSlug(slug) {
  return SIDE_ROOM_SLUGS.includes(slug) ? slug : null;
}
