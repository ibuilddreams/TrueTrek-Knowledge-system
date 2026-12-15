import { getCouncilAdvisor } from "@/data/advisoryCouncil";
import { ROOM_SCOPE } from "@/lib/warRoom";

// Short Oumar ↔ Matt reference thread for the teacher War Room — kept brief
// so the example fits without scrolling.
const oumar = getCouncilAdvisor("legacy");
const matt = getCouncilAdvisor("marketing");

export const WAR_ROOM_EXAMPLE_KEY = "example-oumar-matt";

export const WAR_ROOM_EXAMPLE_ROOM = {
  key: WAR_ROOM_EXAMPLE_KEY,
  id: "example-oumar-matt",
  scope: ROOM_SCOPE.COURSE,
  title: "Example · Oumar & Matt",
  participant_count: 2,
  is_example: true,
  last_message: {
    body: "One clear answer for the whole class.",
    created_at: "2026-12-15T14:11:00.000Z",
    is_deleted: false,
  },
};

export const WAR_ROOM_EXAMPLE_MESSAGES = [
  {
    id: "ex-1",
    body: "What should a teen do with a first NIL payment?",
    created_at: "2026-12-15T14:08:00.000Z",
    sender: {
      id: "example-oumar",
      name: oumar.firstName,
      role: oumar.role,
      photo: oumar.photo,
    },
  },
  {
    id: "ex-2",
    body: "Habits first — set some aside, and loop in a parent if they're under 18.",
    created_at: "2026-12-15T14:09:00.000Z",
    sender: {
      id: "example-matt",
      name: "Matt",
      role: matt.topic,
      photo: matt.photo,
    },
  },
  {
    id: "ex-3",
    body: "And keep brand talk privacy-first before any growth push?",
    created_at: "2026-12-15T14:10:00.000Z",
    sender: {
      id: "example-oumar",
      name: oumar.firstName,
      role: oumar.role,
      photo: oumar.photo,
    },
  },
  {
    id: "ex-4",
    body: "Yes — War Room is for that: one clear answer the class can see.",
    created_at: "2026-12-15T14:11:00.000Z",
    sender: {
      id: "example-matt",
      name: "Matt",
      role: matt.topic,
      photo: matt.photo,
    },
  },
];

