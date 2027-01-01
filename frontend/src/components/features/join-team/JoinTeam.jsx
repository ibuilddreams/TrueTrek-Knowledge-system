"use client";

import { useRef, useState } from "react";
import useScrollReveal from "@/hooks/useScrollReveal";
import ExpertShowcase from "@/components/features/home/ExpertShowcase";
import { DEFAULT_TRACK_ID, IS_TEAM_ENQUIRY_FORM_ENABLED } from "@/data/joinTeam";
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
 * **The faculty grid above the two tracks is the homepage's own**
 * (`ExpertShowcase`), rendered with the wording this page needs rather than
 * copied: the people already teaching here are the most concrete thing a
 * candidate can be shown before being asked what the two jobs involve, and
 * every card links to a real public profile. It removes itself when no
 * teacher has published a course yet, so an environment with an empty
 * catalog gets the page it had before rather than a heading over nothing.
 *
 * **The selected track lives here**, not in the form, because two sections
 * share it: the cards set it ("Enquire as an advisor") and the form's radio
 * shows it. Held in one place, the two halves of one page cannot disagree
 * about what the reader just chose — the same reason `Partnerships` owns its
 * estimator's state rather than letting the estimator own it.
 *
 * **The form is currently switched off** (`IS_TEAM_ENQUIRY_FORM_ENABLED`),
 * and with it every control that scrolled to it: a button that scrolls to a
 * section which is not on the page does nothing, which reads as broken. The
 * track still travels, because Apply carries it.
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

  // Passed only while the form is on the page. Each control reads its own
  // handler being absent as "do not offer this", so nothing scrolls to a
  // section that is not rendered.
  const onEnquire = IS_TEAM_ENQUIRY_FORM_ENABLED ? () => scrollTo(formRef) : undefined;
  const onChooseTrack = IS_TEAM_ENQUIRY_FORM_ENABLED ? handleChooseTrack : undefined;

  return (
    <div
      id="join-team-container"
      ref={pageRef}
      className="min-h-screen bg-cn-paper text-cn-ink"
    >
      <JoinHero onEnquire={onEnquire} onSeeRoles={() => scrollTo(tracksRef)} />
      <ExpertShowcase
        sectionId="join-faculty"
        headingId="join-faculty-heading"
        heading="Meet the Cool Nerdz."
        lead="The faculty you would be joining — every one of them a named instructor with a public profile, the courses they teach and the reviews their students left."
      />
      <JoinTracks
        sectionRef={tracksRef}
        selectedTrack={track}
        onChooseTrack={onChooseTrack}
      />
      <JoinBenefits />
      <JoinProcess />
      <JoinFaq />
      {IS_TEAM_ENQUIRY_FORM_ENABLED && (
        <JoinForm sectionRef={formRef} track={track} onTrackChange={setTrack} />
      )}
    </div>
  );
}
