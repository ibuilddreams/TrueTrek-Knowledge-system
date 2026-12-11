"use client";

import { useEffect, useState } from "react";
import { MessageCircleQuestion } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import AdvisorSignInModal from "./AdvisorSignInModal";
import AskAdvisorModal from "./AskAdvisorModal";

// Entry point for the real "Contact Administrator" live chat feature —
// distinct from the "Talk to an advisor" sidebar link elsewhere on this page,
// which goes to the unrelated Future Clients marketing intake form.
//
// The label says administrator rather than advisor because that is who a
// visitor on the FAQ page thinks they are writing to: the question is about
// the programme rather than about their own coaching. The message still goes
// through `messaging`'s advisor conversation underneath, which is the one
// inbox a student's question has ever landed in.
export default function ContactAdvisorEntry({ id, className, icon: Icon = MessageCircleQuestion }) {
  const { isAuthenticated, isStudent } = useAuth();
  const [isMounted, setIsMounted] = useState(false);
  const [isSignInOpen, setIsSignInOpen] = useState(false);
  const [isAskOpen, setIsAskOpen] = useState(false);

  // `isAuthenticated`/`isStudent` come from client-only Redux state, absent
  // during the server/prerendered pass — rendering the same button on the
  // first client paint regardless of auth state avoids a hydration mismatch,
  // same pattern as MessagesScreen.
  useEffect(() => {
    setIsMounted(true);
  }, []);

  if (isMounted && isAuthenticated && !isStudent) {
    // Advisor contact is a student-facing feature only.
    return null;
  }

  const handleClick = () => {
    if (!isAuthenticated) {
      setIsSignInOpen(true);
    } else {
      setIsAskOpen(true);
    }
  };

  return (
    <>
      <button type="button" id={id} onClick={handleClick} className={className}>
        Contact Administrator
        <Icon className="w-4 h-4" />
      </button>

      {/* Signing in finishes the action they asked for: the question box opens
          straight away instead of leaving them to find the button again. An
          account that is not a student never sees it — this whole component
          returns null for one on the very next render. */}
      <AdvisorSignInModal
        isOpen={isSignInOpen}
        onClose={() => setIsSignInOpen(false)}
        onSignedIn={() => {
          setIsSignInOpen(false);
          setIsAskOpen(true);
        }}
      />
      <AskAdvisorModal isOpen={isAskOpen} onClose={() => setIsAskOpen(false)} />
    </>
  );
}
