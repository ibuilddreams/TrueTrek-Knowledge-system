import { ROUTES } from "@/constants/routes";

/**
 * Where a finished purchase sends somebody next, by what they bought.
 *
 * Held here rather than on the server for the reason `lib/courseDeliveryMode`
 * and `lib/warRoom` are: these are frontend routes, and `payments` has no
 * business knowing the shape of the portal's URLs. The server names the
 * `kind`; this file turns that into a door.
 */
export const CHECKOUT_DESTINATIONS = {
  COURSE: {
    label: "Go to my courses",
    href: `${ROUTES.STUDENT_PORTAL}/courses`,
    done: "The course is in My courses, ready to start.",
  },
  PATHWAY: {
    label: "Start learning",
    href: `${ROUTES.STUDENT_PORTAL}/courses`,
    done: "Every course in the pathway is now in My courses.",
  },
  MEMBERSHIP: {
    label: "Open my portal",
    href: ROUTES.STUDENT_PORTAL,
    done: "Your membership is live and the pathways it covers are open.",
  },
  PRODUCT_ORDER: {
    label: "Back to the store",
    href: ROUTES.STORE,
    done: "We've emailed your receipt. You'll hear from us again when it ships.",
  },
};

export function destinationFor(kind) {
  return (
    CHECKOUT_DESTINATIONS[kind] || {
      label: "Back to Cool Nerdz",
      href: ROUTES.HOME,
      done: "Your purchase is complete.",
    }
  );
}
