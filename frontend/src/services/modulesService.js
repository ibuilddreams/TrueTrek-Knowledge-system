import { backendClient } from "./apiClient";

export async function getModules({ courseId, pageSize = 100 } = {}) {
  const params = new URLSearchParams();
  params.set("page_size", pageSize);
  if (courseId) params.set("course", courseId);
  return backendClient.get(`/modules/?${params.toString()}`);
}

export async function createModule(payload) {
  return backendClient.post("/modules/", payload);
}

export async function updateModule(id, payload) {
  return backendClient.patch(`/modules/${id}/`, payload);
}

export async function deleteModule(id) {
  return backendClient.delete(`/modules/${id}/`);
}

export async function reorderModules(courseId, entries) {
  return backendClient.patch(`/modules/order/${courseId}/`, entries);
}

/** The module recap: every lesson summarised, plus the cheat sheet drawn from
 * them, and whether this student has read it since their last quiz attempt
 * (`modules/recap.py`, `progress.services.get_quiz_retake_gate`). */
export async function getModuleRecap(moduleId) {
  return backendClient.get(`/modules/${moduleId}/recap/`);
}

/** "I've read it" — what re-opens a spent quiz cycle. */
export async function markModuleRecapReviewed(moduleId) {
  return backendClient.post(`/modules/${moduleId}/recap/reviewed/`);
}
