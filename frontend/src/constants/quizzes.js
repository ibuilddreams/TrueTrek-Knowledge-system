/**
 * Limits for quizzes.
 * These mirror the server-side rules in `quizzes/constants.py` (shared there by
 * the quiz API and `ai_courses`' generation form) — the backend is still the
 * authority; these only stop a form offering a number the API would reject.
 */
export const MIN_QUESTIONS_PER_QUIZ = 10;
export const DEFAULT_QUESTIONS_PER_QUIZ = 10;
export const MAX_QUESTIONS_PER_QUIZ = 70;

/**
 * A final exam's paper is a *sample* of its course's module quizzes
 * (`quizzes/final_exam.py`), so it has its own bounds rather than the
 * per-quiz ones above. Same rule as the rest of this file: the backend is
 * the authority, these only stop a form offering a number it would reject.
 */
export const FINAL_EXAM_MIN_QUESTIONS = 15;
export const FINAL_EXAM_MAX_QUESTIONS = 20;
export const FINAL_EXAM_DEFAULT_QUESTIONS = 20;
