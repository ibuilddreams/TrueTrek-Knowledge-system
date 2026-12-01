import { BookOpen, Route } from "lucide-react";

/**
 * The two kinds of War Room, and the single source of what each is called on
 * screen — the convention `lib/courseDeliveryMode.js` set for a type held in
 * the client rather than fetched, because the wording has no server-side
 * counterpart.
 *
 * A pathway room is the cohort who bought a pathway (plus the instructors of
 * the courses inside it); a course room is one course's roster. The scope
 * strings are the backend's (`warroom/rooms.py`).
 */
export const ROOM_SCOPE = {
  PATHWAY: "PATHWAY",
  COURSE: "COURSE",
};

const SCOPES = {
  [ROOM_SCOPE.PATHWAY]: {
    label: "Pathway",
    heading: "Pathway rooms",
    icon: Route,
  },
  [ROOM_SCOPE.COURSE]: {
    label: "Course",
    heading: "Course rooms",
    icon: BookOpen,
  },
};

// Pathway rooms lead, matching the order the API returns: a pathway purchase
// is what puts a student in several course rooms at once, so its own room is
// the wider cohort and the one they are most likely looking for.
export const ROOM_SCOPE_ORDER = [ROOM_SCOPE.PATHWAY, ROOM_SCOPE.COURSE];

export function roomScopeInfo(scope) {
  return SCOPES[scope] || SCOPES[ROOM_SCOPE.COURSE];
}

/**
 * A room's identity. Two rooms of different kinds can share an `id`, so
 * nothing holding a mixed list may compare `id` alone — the server sends
 * `key` for exactly this and the fallback only covers an older payload.
 */
export function roomKey(room) {
  if (!room) return null;
  return room.key || `${(room.scope || ROOM_SCOPE.COURSE).toLowerCase()}-${room.id}`;
}

/** Rooms split into their scopes, in display order, empty groups dropped. */
export function groupRoomsByScope(rooms) {
  return ROOM_SCOPE_ORDER.map((scope) => ({
    scope,
    rooms: rooms.filter((room) => (room.scope || ROOM_SCOPE.COURSE) === scope),
  })).filter((group) => group.rooms.length > 0);
}
