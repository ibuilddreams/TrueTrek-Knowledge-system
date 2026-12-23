import { backendClient } from "./apiClient";

// A War Room is identified by a *pair* — which kind of subject it hangs off
// and which row — because a course and a pathway can share a primary key.
// The room objects the list endpoint returns carry both (`scope`, `id`) plus
// the `key` that is their identity anywhere the two kinds are held together.
const ROOM_SEGMENTS = {
  COURSE: "courses",
  PATHWAY: "pathways",
};

function roomPath(room) {
  const segment = ROOM_SEGMENTS[room?.scope] || ROOM_SEGMENTS.COURSE;
  return `/warroom/rooms/${segment}/${room?.id}`;
}

function pageQuery({ page, pageSize } = {}) {
  const params = new URLSearchParams();
  if (page) params.set("page", page);
  if (pageSize) params.set("page_size", pageSize);
  const query = params.toString();
  return query ? `?${query}` : "";
}

export async function getMyWarRoomRooms({ page, pageSize } = {}) {
  return backendClient.get(`/warroom/rooms/${pageQuery({ page, pageSize })}`);
}

export async function getAllMyWarRoomRooms() {
  const pageSize = 100;
  const rooms = [];
  let page = 1;
  for (;;) {
    const response = await getMyWarRoomRooms({ page, pageSize });
    const payload = response?.data || {};
    rooms.push(...(payload.results || []));
    if (!payload.next) break;
    page += 1;
  }
  return rooms;
}

export async function getRoomMessages(room, { page, pageSize } = {}) {
  return backendClient.get(`${roomPath(room)}/messages/${pageQuery({ page, pageSize })}`);
}

export async function sendRoomMessage(room, { body, attachment } = {}) {
  if (attachment) {
    const formData = new FormData();
    if (body) formData.append("body", body);
    formData.append("attachment", attachment);
    return backendClient.post(`${roomPath(room)}/messages/`, formData);
  }
  return backendClient.post(`${roomPath(room)}/messages/`, { body });
}

export async function deleteRoomMessage(room, messageId) {
  return backendClient.delete(`${roomPath(room)}/messages/${messageId}/`);
}
