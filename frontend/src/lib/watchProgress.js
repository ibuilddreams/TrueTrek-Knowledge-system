// Which parts of a lesson's video this browser has already played, kept
// between visits.
//
// Coverage lives in the player while it is open, and that is enough for
// somebody who watches a lesson in one sitting. It is not enough for the
// ordinary thing students actually do: watch half a lesson, close the tab,
// come back the next evening and watch the rest. Held only in memory, the
// second half starts from nothing, the lesson never reaches the threshold
// and it never completes — the same complaint that "I watched the whole
// video and it did not unlock", arriving by a different road.
//
// **It is a convenience, never the authority.** What counts as watched is
// decided by the server (`LessonProgress.video_watched_at`, written by the
// player's report); this only saves somebody rewatching from the start.
// Clearing it costs a student nothing they have already been credited for,
// which is why a failed read is swallowed and why there is no attempt to
// keep it in step across devices.

import { WATCH_BUCKET_SECONDS } from "@/constants/lessons";

const KEY_PREFIX = "cn.lesson-watch.";

//: Longest video this bothers to remember, in buckets. At one bucket a
//: second that is about an hour — far longer than anything in the catalog —
//: and the cap is what stops a pathological duration writing megabytes into
//: localStorage.
const MAX_STORED_BUCKETS = 4000;

function storage() {
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    // Safari in private mode, and any browser with storage switched off.
    return null;
  }
}

/** The buckets already played for this lesson, as a Set. Never throws. */
export function loadWatchedBuckets(lessonId) {
  const store = storage();
  if (!store || !lessonId) return new Set();
  try {
    const raw = store.getItem(`${KEY_PREFIX}${lessonId}`);
    if (!raw) return new Set();
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? new Set(parsed.filter(Number.isInteger)) : new Set();
  } catch {
    return new Set();
  }
}

/** Remember them. Never throws, and quietly does nothing when there is no
 * storage to write to or the video is longer than `MAX_STORED_BUCKETS`. */
export function saveWatchedBuckets(lessonId, buckets) {
  const store = storage();
  if (!store || !lessonId || !buckets || buckets.size > MAX_STORED_BUCKETS) return;
  try {
    store.setItem(`${KEY_PREFIX}${lessonId}`, JSON.stringify([...buckets]));
  } catch {
    // A full quota is not worth telling anybody about: the lesson still
    // completes, it just starts its coverage again next time.
  }
}

/** Forget them — called once the lesson has been reported watched, because
 * from then on the server knows and the list is dead weight. */
export function clearWatchedBuckets(lessonId) {
  const store = storage();
  if (!store || !lessonId) return;
  try {
    store.removeItem(`${KEY_PREFIX}${lessonId}`);
  } catch {
    /* nothing to do */
  }
}

/** How much of a video these buckets cover, in seconds. */
export function watchedSeconds(buckets) {
  return (buckets?.size || 0) * WATCH_BUCKET_SECONDS;
}
