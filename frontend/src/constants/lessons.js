/**
 * A lesson's video completes — and opens the next lesson — on **either** of
 * two things happening. Both are deliberate, and the second is why this is a
 * pacing device rather than a proctor.
 *
 *   1. **Nine tenths of it has been played.** This is the ordinary route: a
 *      student watching the lesson through gets the next one a little before
 *      the end, so there is never a wait at the finish. The end of a lesson
 *      is a sign-off, and holding the next one back over a few unplayed
 *      seconds is how somebody ends up staring at a padlock having done
 *      everything asked of them.
 *
 *   2. **The playhead has reached the end**, however it got there. Skipping
 *      forward in ten- and thirty-second jumps is a normal way to move
 *      through a video — somebody already knows a section, or is coming back
 *      to a lesson they have seen — and a gate that refused those students
 *      forever would be a worse problem than the one it solves. Reaching the
 *      end of the lesson is the bar.
 *
 * **So this does not try to prove attention**, and nothing here should be
 * read as if it did: somebody determined to move on can drag the scrubber
 * and do so. What it does is keep the lessons in order and stop the next one
 * opening before this one has been opened at all — which is what sequential
 * playback is for.
 *
 * The server half is `progress.services.LESSON_WATCHED_RATIO`, which writes
 * the percentage into the lock's own message — keep the two in step, the way
 * `constants/quizzes.js` is kept in step with `quizzes/constants.py`.
 */
export const LESSON_WATCHED_RATIO = 0.9;

/**
 * How close to the end counts as the end, in seconds — the second route
 * above, and the floor under the ratio on a short clip where nine tenths
 * lands later than this. The client's original wording was "two or three
 * seconds before the current one ends".
 */
export const VIDEO_UNLOCK_SECONDS_BEFORE_END = 3;

/**
 * How watched time is measured: the video is divided into buckets this many
 * seconds long, and a bucket is marked as the playhead passes through it.
 *
 * **Coverage, not a running total.** Counting the distance the playhead moves
 * between `timeupdate` events loses credit for anything the browser skipped
 * over — a stutter, a buffering pause, a throttled background tab — and a
 * student who genuinely watched a whole video can come up short and find the
 * next lesson still locked, which is exactly what was reported. Buckets
 * survive all of that: what matters is *which* parts of the video the
 * playhead has been through, and each is counted once however many times it
 * is replayed.
 *
 * A skipped video therefore has the coverage of the few seconds actually
 * played, which is why skipping to the end unlocks the next lesson through
 * the *reached the end* route above rather than through this one.
 */
export const WATCH_BUCKET_SECONDS = 1;

/**
 * The largest forward jump that is treated as playback rather than a skip,
 * in seconds — and therefore the largest gap whose buckets are filled in.
 *
 * `timeupdate` fires about four times a second, so ordinary playback moves
 * the playhead a quarter of a second at a time and every bucket is marked as
 * it passes. A coarser tick — a stutter, a slow device, double or quadruple
 * speed — lands a second or more further on and would step *over* whole
 * buckets, so coverage would fall behind the playhead and a student who
 * watched the lesson straight through could still come up short. Filling the
 * span between two ticks closes that gap.
 *
 * Four seconds is wide enough for any of those and too narrow for a skip:
 * the player's own skip buttons move ten seconds, and a drag of the scrubber
 * moves further still. Those mark where they land and nothing on the way, so
 * a student who skips through reaches the end without the coverage — and
 * gets the next lesson from the other route.
 */
export const MAX_PLAYBACK_STEP_SECONDS = 4;
