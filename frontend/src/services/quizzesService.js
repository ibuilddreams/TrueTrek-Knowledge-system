import { backendClient } from "./apiClient";

export async function getQuizzes({ moduleId, courseId, status, search, ordering, pageSize = 100 } = {}) {
  const params = new URLSearchParams();
  params.set("page_size", pageSize);
  if (moduleId) params.set("module", moduleId);
  if (courseId) params.set("course", courseId);
  if (status) params.set("status", status);
  if (search) params.set("search", search);
  if (ordering) params.set("ordering", ordering);
  return backendClient.get(`/quizzes/?${params.toString()}`);
}

/**
 * The course's final exam, or null when it has none.
 *
 * A course holds at most one (`unique_final_exam_per_course`), so this asks
 * for one row rather than paging the course's module quizzes looking for it.
 */
export async function getCourseFinalExam(courseId) {
  const params = new URLSearchParams();
  params.set("course", courseId);
  params.set("final_exam", "true");
  params.set("page_size", "1");
  const response = await backendClient.get(`/quizzes/?${params.toString()}`);
  return response?.data?.results?.[0] || null;
}

export async function getQuiz(id) {
  return backendClient.get(`/quizzes/${id}/`);
}

export async function createQuiz(payload) {
  return backendClient.post("/quizzes/", payload);
}

// A few seconds above the backend's own single-attempt Gemini timeout
// (settings.AI_CONTENT_SUGGESTION_TIMEOUT_SECONDS = 15s) — safety net for a
// genuinely hung connection, not the primary timeout.
const SUGGESTION_TIMEOUT_MS = 20000;

export async function getQuizTitleSuggestions({ module, draftTitle = "" }) {
  return backendClient.post(
    "/quizzes/suggestions/title/",
    { module, draft_title: draftTitle },
    { timeoutMs: SUGGESTION_TIMEOUT_MS },
  );
}

export async function getQuizDescriptionSuggestions({ module, title = "", draftDescription = "" }) {
  return backendClient.post(
    "/quizzes/suggestions/description/",
    { module, title, draft_description: draftDescription },
    { timeoutMs: SUGGESTION_TIMEOUT_MS },
  );
}

export async function updateQuiz(id, payload) {
  return backendClient.patch(`/quizzes/${id}/`, payload);
}

export async function deleteQuiz(id) {
  return backendClient.delete(`/quizzes/${id}/`);
}

export async function publishQuiz(id) {
  return backendClient.post(`/quizzes/${id}/publish/`);
}

export async function reorderQuizzes(moduleId, entries) {
  return backendClient.patch(`/quizzes/order/${moduleId}/`, entries);
}

export async function getQuestions(quizId) {
  return backendClient.get(`/quizzes/${quizId}/questions/`);
}

export async function createQuestion(quizId, payload) {
  return backendClient.post(`/quizzes/${quizId}/questions/`, payload);
}

export async function updateQuestion(id, payload) {
  return backendClient.patch(`/quizzes/questions/${id}/`, payload);
}

export async function deleteQuestion(id) {
  return backendClient.delete(`/quizzes/questions/${id}/`);
}

export async function reorderQuestions(quizId, entries) {
  return backendClient.patch(`/quizzes/${quizId}/questions/order/`, entries);
}

export async function getChoices(questionId) {
  return backendClient.get(`/quizzes/questions/${questionId}/choices/`);
}

export async function createChoice(questionId, payload) {
  return backendClient.post(`/quizzes/questions/${questionId}/choices/`, payload);
}

export async function updateChoice(id, payload) {
  return backendClient.patch(`/quizzes/choices/${id}/`, payload);
}

export async function deleteChoice(id) {
  return backendClient.delete(`/quizzes/choices/${id}/`);
}

export async function getQuizCourseProgress(
  courseId,
  { quiz, student, status, page, pageSize = 10 } = {},
) {
  const params = new URLSearchParams();
  params.set("page_size", pageSize);
  if (page) params.set("page", page);
  if (quiz) params.set("quiz", quiz);
  if (student) params.set("student", student);
  if (status) params.set("status", status);
  return backendClient.get(`/quizzes/course/${courseId}/progress/?${params.toString()}`);
}

export async function getQuizStudentAttempts(quizId, studentId) {
  return backendClient.get(`/quizzes/${quizId}/students/${studentId}/attempts/`);
}

export async function getQuizAttemptDetail(attemptId) {
  return backendClient.get(`/quizzes/attempts/${attemptId}/detail/`);
}

export async function gradeQuizAnswer(answerId, payload) {
  return backendClient.post(`/quizzes/answers/${answerId}/grade/`, payload);
}

export async function retryQuizAnswerAiGrading(answerId) {
  return backendClient.post(`/quizzes/answers/${answerId}/ai-retry/`);
}

export async function startQuizAttempt(quizId) {
  return backendClient.post(`/quizzes/${quizId}/attempts/`);
}

export async function submitQuizAttempt(attemptId, payload) {
  return backendClient.post(`/quizzes/attempts/${attemptId}/submit/`, payload);
}

export async function autosaveQuizAttempt(attemptId, payload, options) {
  return backendClient.post(`/quizzes/attempts/${attemptId}/autosave/`, payload, options);
}

export async function getQuizAttemptResult(attemptId) {
  return backendClient.get(`/quizzes/attempts/${attemptId}/result/`);
}

export async function getQuizAttemptMyDetail(attemptId) {
  return backendClient.get(`/quizzes/attempts/${attemptId}/my-detail/`);
}
