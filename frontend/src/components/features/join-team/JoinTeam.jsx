"use client";

import { useRef, useState } from "react";
import useScrollReveal from "@/hooks/useScrollReveal";
import { DEFAULT_TRACK_ID } from "@/data/joinTeam";
import JoinHero from "./JoinHero";
import JoinTracks from "./JoinTracks";
import JoinBenefits from "./JoinBenefits";
import JoinProcess from "./JoinProcess";
import JoinFaq from "./JoinFaq";
import JoinForm from "./JoinForm";

/**
 * `/join-our-team` — the recruiting page for the Cool Nerd Teachers: the
 * teachers who build the courses and the advisors who sit with students
 * one-to-one.
 *
 * **It is separate from `/signup` on purpose.** That page creates an account
 * and drops somebody into an application that wants documents, a
 * verification video and a signed declaration. This one is what a person
 * reads *before* deciding they want any of that: what the two jobs are, what
 * each is asked to produce, what the platform gives them to teach with, and
 * a short form they can send with no account at all.
 *
 * **The selected track lives here**, not in the form, because two sections
 * share it: the cards set it ("Enquire as an advisor") and the form's radio
 * shows it. Held in one place, the two halves of one page cannot disagree
 * about what the reader just chose — the same reason `Partnerships` owns its
 * estimator's state rather than letting the estimator own it.
 */
export default function JoinTeam() {
  const pageRef = useRef(null);
  const tracksRef = useRef(null);
  const formRef = useRef(null);

  const [track, setTrack] = useState(DEFAULT_TRACK_ID);

  useScrollReveal(pageRef, []);

  function scrollTo(ref) {
    ref.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function handleChooseTrack(nextTrack) {
    setTrack(nextTrack);
    scrollTo(formRef);
  }

  return (
    <div
      id="join-team-container"
      ref={pageRef}
      className="min-h-screen bg-cn-paper text-cn-ink"
    >
      <JoinHero
        onApply={() => scrollTo(formRef)}
        onSeeRoles={() => scrollTo(tracksRef)}
      />
      <JoinTracks
        sectionRef={tracksRef}
        selectedTrack={track}
        onChooseTrack={handleChooseTrack}
      />
      <JoinBenefits />
      <JoinProcess />
      <JoinFaq />
      <JoinForm sectionRef={formRef} track={track} onTrackChange={setTrack} />
    </div>
  );
}
