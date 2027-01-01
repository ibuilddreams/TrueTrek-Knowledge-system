"use client";

import { useMemo, useRef, useState } from "react";
import useScrollReveal from "@/hooks/useScrollReveal";
import {
  DEFAULT_COUNSELOR_RATIO,
  DEFAULT_LEVEL_ID,
  DEFAULT_SEATS,
  LICENCE_LEVELS,
  annualFee,
  effectiveRate,
  listFee,
  volumeDiscountFor,
} from "@/data/schoolLicensing";
import SchoolsHero from "./SchoolsHero";
import SchoolsWhy from "./SchoolsWhy";
import SchoolsLicence from "./SchoolsLicence";
import SchoolsAssurance from "./SchoolsAssurance";
import SchoolsTimeline from "./SchoolsTimeline";
import SchoolsCompare from "./SchoolsCompare";
import SchoolsEstimator from "./SchoolsEstimator";
import SchoolsFaq from "./SchoolsFaq";
import SchoolsBriefing from "./SchoolsBriefing";

// The For schools page: why a school licenses it, what a licence includes,
// how a rollout runs, what the levels cost, an estimator, how student data and
// exam results are protected, the licensing questions, and the briefing form.
//
// The estimator's state lives here rather than inside it, because three
// sections share one answer: the comparison table sets the level ("Estimate
// Platinum"), the estimator shows the figure, and the briefing form carries it
// into the enquiry so a reply can start from the same numbers.
//
// The figure itself comes from `data/schoolLicensing.js`, which owns the rates
// *and* the volume discount — a larger student body buys a lower per-student
// rate, so the fee is not `seats × rate` and no component may compute it that
// way.
export default function Partnerships() {
  const pageRef = useRef(null);
  const estimatorRef = useRef(null);
  const briefingRef = useRef(null);

  const [seats, setSeats] = useState(DEFAULT_SEATS);
  const [levelId, setLevelId] = useState(DEFAULT_LEVEL_ID);
  const [ratio, setRatio] = useState(DEFAULT_COUNSELOR_RATIO);

  // One place the figure is worked out, because three sections read it: the
  // estimator shows it, the comparison table sets the level that feeds it,
  // and the briefing form carries the sentence it produces into the enquiry.
  const estimate = useMemo(() => {
    const level = LICENCE_LEVELS.find((item) => item.id === levelId);
    const rate = level?.rate || 0;
    const discount = volumeDiscountFor(seats);
    const perStudent = effectiveRate(rate, seats);
    const fee = annualFee(rate, seats);
    return {
      // The list rate, which is what the comparison table prints, and what
      // the discount is a discount off.
      listRate: rate,
      perStudent,
      discount,
      fee,
      // What the same roster would cost without the discount, so the saving
      // can be stated rather than left to be inferred from two numbers.
      saving: Math.round(listFee(rate, seats) - fee),
      // Rounded up: a part-time counselor is still a counselor, and rounding
      // down would understate what the school has to staff.
      counselors: Math.max(1, Math.ceil(seats / ratio)),
    };
  }, [seats, levelId, ratio]);

  useScrollReveal(pageRef, []);

  function scrollTo(ref) {
    ref.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function handleEstimateLevel(nextLevelId) {
    setLevelId(nextLevelId);
    scrollTo(estimatorRef);
  }

  return (
    <div
      id="partnerships-container"
      ref={pageRef}
      className="min-h-screen bg-cn-paper text-cn-ink"
    >
      <SchoolsHero
        onRequestBriefing={() => scrollTo(briefingRef)}
        onJumpToEstimator={() => scrollTo(estimatorRef)}
      />
      {/* Why before what: somebody arriving here is deciding whether this is
          worth a meeting, not yet which level to buy. */}
      <SchoolsWhy />
      <SchoolsLicence />
      <SchoolsTimeline />
      <SchoolsCompare onEstimate={handleEstimateLevel} />
      <SchoolsEstimator
        sectionRef={estimatorRef}
        seats={seats}
        onSeatsChange={setSeats}
        levelId={levelId}
        onLevelChange={setLevelId}
        ratio={ratio}
        onRatioChange={setRatio}
        estimate={estimate}
        onRequestBriefing={() => scrollTo(briefingRef)}
      />
      {/* Directly before the questions and the form: privacy and exam
          integrity are the two objections a school raises last, and they are
          what the briefing request is usually waiting on. */}
      <SchoolsAssurance />
      <SchoolsFaq />
      <SchoolsBriefing
        sectionRef={briefingRef}
        estimate={{ seats, levelId, ...estimate }}
      />
    </div>
  );
}
