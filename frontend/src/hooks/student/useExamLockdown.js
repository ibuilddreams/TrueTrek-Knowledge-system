"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { reportExamEvent } from "@/services/examIntegrityService";
import { toastWarning } from "@/lib/toast";

/**
 * Locks a supervised exam down inside the browser, and reports what it sees.
 *
 * **Read this before changing anything here: what a web page can and cannot
 * do is the shape of the whole feature.**
 *
 * Copy, cut, paste, the right-click menu and printing can genuinely be
 * refused — `preventDefault` on those events is the end of it, and that is
 * real enforcement rather than a deterrent.
 *
 * **Screenshots cannot be blocked.** No browser exposes a way to stop one,
 * and a phone pointed at the screen defeats anything that could. Three
 * things are done instead, and none of them is a block: the shortcuts the
 * page *can* see are caught and logged (⌘⇧3/4/5 on macOS, PrintScreen on
 * Windows and Linux), the paper is **hidden whenever the tab is not in
 * front** — which is what actually frustrates the commonest capture, since
 * what gets photographed is a blank panel — and the attempt is written down
 * for the teacher. The copy a student reads says exactly this. Do not
 * rename any of it to "block": a teacher who believes the product stops
 * screenshots will set an exam on that belief.
 *
 * **Developer tools are not detected, only their shortcuts are.** The
 * popular trick — watching `outerWidth - innerWidth` for a jump — fires on
 * a docked sidebar, a zoom change, a translate bar and a narrow window, and
 * a false accusation on a child's exam record costs far more than a missed
 * real one. So F12 and ⌘⌥I are caught as keystrokes and nothing is inferred
 * from the window's shape.
 *
 * Two things about the reporting matter.
 *
 * **It coalesces.** A held-down ⌘C fires the copy event dozens of times a
 * second, and a log that records each one is both a bad record and a small
 * denial-of-service against our own API. One report per kind per
 * `COALESCE_MS` goes up, with the repeats counted into it.
 *
 * **The server owns the warning text.** What the student is told comes back
 * in the reply to the report rather than being written here, so the wording
 * a student reads, the wording a reviewer reads and the threshold that
 * decides whether anybody is told are one thing in one place.
 */

/** One report per kind in this window; repeats inside it are counted, not sent. */
const COALESCE_MS = 1200;

/**
 * A blur this short is almost always the browser itself — a permission
 * prompt, the screen-share picker, an autofill dropdown — rather than the
 * student going somewhere. Reporting those would fill a log with noise on
 * exactly the papers that are most careful.
 */
const BLUR_GRACE_MS = 900;

export const EXAM_EVENTS = {
  COPY: "COPY_BLOCKED",
  CUT: "CUT_BLOCKED",
  PASTE: "PASTE_BLOCKED",
  CONTEXT_MENU: "CONTEXT_MENU_BLOCKED",
  SCREENSHOT: "SCREENSHOT_SUSPECTED",
  TAB_HIDDEN: "TAB_HIDDEN",
  WINDOW_BLURRED: "WINDOW_BLURRED",
  DEVTOOLS: "DEVTOOLS_SUSPECTED",
  PRINT: "PRINT_BLOCKED",
};

/** Is this keystroke one of the screenshot chords a page can actually see? */
function screenshotCombo(event) {
  const key = (event.key || "").toLowerCase();
  // Windows and Linux. Several browsers deliver this on keyup only, which is
  // why both are listened for.
  if (key === "printscreen") return "PrintScreen";
  // macOS: ⌘⇧3 (whole screen), ⌘⇧4 (selection), ⌘⇧5 (the capture palette).
  if (event.metaKey && event.shiftKey && ["3", "4", "5"].includes(key)) {
    return `Cmd+Shift+${key}`;
  }
  // Windows' own snipping tool. Chrome does not always deliver it, so this
  // catches what it can rather than claiming to catch everything.
  if (event.shiftKey && (event.metaKey || key === "meta") && key === "s") {
    return "Win+Shift+S";
  }
  return null;
}

function devtoolsCombo(event) {
  const key = (event.key || "").toLowerCase();
  if (key === "f12") return "F12";
  const modifier = event.ctrlKey || event.metaKey;
  if (modifier && (event.shiftKey || event.altKey) && ["i", "j", "c"].includes(key)) {
    return "Inspect";
  }
  if (modifier && key === "u") return "View source";
  return null;
}

export function useExamLockdown({ sessionId, policy, enabled = true, onMustEnd }) {
  const [isObscured, setIsObscured] = useState(false);
  const [violationCount, setViolationCount] = useState(0);

  // Everything the listeners read lives in refs: they are attached once, and
  // re-attaching them on every state change would drop keystrokes between
  // the teardown and the next bind.
  const sessionRef = useRef(sessionId);
  const policyRef = useRef(policy);
  const enabledRef = useRef(enabled);
  const onMustEndRef = useRef(onMustEnd);
  const lastSentRef = useRef({});
  const blurTimerRef = useRef(null);

  sessionRef.current = sessionId;
  policyRef.current = policy;
  enabledRef.current = enabled;
  onMustEndRef.current = onMustEnd;

  const report = useCallback((eventType, { detail = "", metadata } = {}) => {
    const session = sessionRef.current;
    if (!session || !enabledRef.current) return;

    const now = Date.now();
    const last = lastSentRef.current[eventType] || 0;
    if (now - last < COALESCE_MS) return;
    lastSentRef.current[eventType] = now;

    reportExamEvent(session, { eventType, detail, metadata })
      .then((response) => {
        const data = response?.data;
        if (!data || data.accepted === false) return;
        if (typeof data.violation_count === "number") {
          setViolationCount(data.violation_count);
        }
        if (data.message) toastWarning(data.message);
        if (data.must_end) onMustEndRef.current?.();
      })
      .catch(() => {
        // Deliberately silent. A proctoring report that could not be sent
        // must never be the thing that interrupts somebody's exam — the
        // student is mid-paper with a clock running, and a red toast about
        // our own API would be our problem shown to them as theirs.
      });
  }, []);

  useEffect(() => {
    if (!enabled || !sessionId || typeof window === "undefined") return undefined;
    const rules = policy || {};

    const blockEditing = (event, eventType) => {
      if (!rules.block_copy_paste) return;
      event.preventDefault();
      report(eventType);
    };

    const handleCopy = (event) => blockEditing(event, EXAM_EVENTS.COPY);
    const handleCut = (event) => blockEditing(event, EXAM_EVENTS.CUT);
    const handlePaste = (event) => blockEditing(event, EXAM_EVENTS.PASTE);

    const handleContextMenu = (event) => {
      if (!rules.block_copy_paste) return;
      event.preventDefault();
      report(EXAM_EVENTS.CONTEXT_MENU);
    };

    const handleKeyDown = (event) => {
      const shot = rules.detect_screenshots ? screenshotCombo(event) : null;
      if (shot) {
        // Deliberately **not** prevented: the operating system has already
        // taken the picture by the time this fires, and swallowing the
        // keystroke would only break the shortcut while changing nothing
        // about what was captured. What this does is notice and say so.
        report(EXAM_EVENTS.SCREENSHOT, { metadata: { combo: shot } });
        return;
      }

      const key = (event.key || "").toLowerCase();
      if ((event.ctrlKey || event.metaKey) && key === "p") {
        event.preventDefault();
        report(EXAM_EVENTS.PRINT);
        return;
      }

      if (rules.block_copy_paste && (event.ctrlKey || event.metaKey)) {
        // The clipboard events above catch these in every browser that
        // fires them; this is the backstop for the ones that do not deliver
        // a `copy` event when the selection is empty.
        if (["c", "x", "v"].includes(key)) {
          const map = {
            c: EXAM_EVENTS.COPY,
            x: EXAM_EVENTS.CUT,
            v: EXAM_EVENTS.PASTE,
          };
          event.preventDefault();
          report(map[key], { metadata: { key } });
          return;
        }
      }

      const devtools = devtoolsCombo(event);
      if (devtools) {
        // Not prevented either: the browser owns these and `preventDefault`
        // does not stop them. Noticed and logged, which is all a page can
        // honestly do.
        report(EXAM_EVENTS.DEVTOOLS, { metadata: { combo: devtools } });
      }
    };

    const handleKeyUp = (event) => {
      // Windows and Linux deliver PrintScreen here rather than on keydown.
      if (!rules.detect_screenshots) return;
      if ((event.key || "").toLowerCase() === "printscreen") {
        report(EXAM_EVENTS.SCREENSHOT, { metadata: { combo: "PrintScreen" } });
      }
    };

    const handleVisibility = () => {
      if (document.visibilityState === "hidden") {
        if (rules.blur_on_focus_loss) setIsObscured(true);
        report(EXAM_EVENTS.TAB_HIDDEN);
      } else if (rules.blur_on_focus_loss) {
        setIsObscured(false);
      }
    };

    const handleBlur = () => {
      if (!rules.blur_on_focus_loss) return;
      setIsObscured(true);
      // Only a blur that *lasts* is reported — see BLUR_GRACE_MS. The panel
      // is hidden immediately either way, because hiding late is the same
      // as not hiding.
      window.clearTimeout(blurTimerRef.current);
      blurTimerRef.current = window.setTimeout(() => {
        if (document.hasFocus()) return;
        report(EXAM_EVENTS.WINDOW_BLURRED);
      }, BLUR_GRACE_MS);
    };

    const handleFocus = () => {
      window.clearTimeout(blurTimerRef.current);
      setIsObscured(false);
    };

    const handleBeforePrint = () => report(EXAM_EVENTS.PRINT);
    const handleDragStart = (event) => {
      if (rules.block_copy_paste) event.preventDefault();
    };

    document.addEventListener("copy", handleCopy);
    document.addEventListener("cut", handleCut);
    document.addEventListener("paste", handlePaste);
    document.addEventListener("contextmenu", handleContextMenu);
    document.addEventListener("keydown", handleKeyDown, true);
    document.addEventListener("keyup", handleKeyUp, true);
    document.addEventListener("visibilitychange", handleVisibility);
    document.addEventListener("dragstart", handleDragStart);
    window.addEventListener("blur", handleBlur);
    window.addEventListener("focus", handleFocus);
    window.addEventListener("beforeprint", handleBeforePrint);

    return () => {
      document.removeEventListener("copy", handleCopy);
      document.removeEventListener("cut", handleCut);
      document.removeEventListener("paste", handlePaste);
      document.removeEventListener("contextmenu", handleContextMenu);
      document.removeEventListener("keydown", handleKeyDown, true);
      document.removeEventListener("keyup", handleKeyUp, true);
      document.removeEventListener("visibilitychange", handleVisibility);
      document.removeEventListener("dragstart", handleDragStart);
      window.removeEventListener("blur", handleBlur);
      window.removeEventListener("focus", handleFocus);
      window.removeEventListener("beforeprint", handleBeforePrint);
      window.clearTimeout(blurTimerRef.current);
      setIsObscured(false);
    };
    // `policy` is a plain object rebuilt by the server on each start; its
    // identity is stable for the life of one sitting, which is exactly the
    // life of these listeners.
  }, [enabled, sessionId, policy, report]);

  return { isObscured, violationCount, report };
}
