"use client";

import { useEffect, useRef } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Loader2,
  Receipt,
  XCircle,
} from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { confirmPayment, getPayment } from "@/services/paymentsService";
import { useStripeCheckout } from "@/hooks/useStripeCheckout";
import { formatCoursePrice } from "@/lib/store";
import { formatPaymentMethod } from "@/lib/payments";
import { CN_BTN_PRIMARY, CN_BTN_SECONDARY } from "@/components/ui/cobaltStyles";
import { destinationFor } from "./checkoutDestinations";

/**
 * Where Stripe sends a buyer back to, whichever way the payment went.
 *
 * **One page for both outcomes, and it believes the server rather than the
 * URL.** A success URL is just a URL: a browser lands on it whether or not
 * anything was paid, and anybody can type one. So this asks the server what
 * actually happened, and the server asks Stripe.
 *
 * That ask is `confirmPayment`, and it is the settlement path as much as it
 * is a status check — on a deployment with no public webhook endpoint (a
 * laptop, a preview build) it is the *only* thing that turns a paid session
 * into an enrolment, and where a webhook does exist but is slow, it is what
 * stops the buyer watching a spinner for it. Both run through one lock
 * server-side, so whichever gets there first does the work.
 *
 * **Settling and watching are two different jobs, and this screen keeps them
 * apart.** It used to do both with the same request: poll `confirmPayment`,
 * and show whatever it returned. That made the slowest thing the server does
 * the only thing this page could learn anything from — a confirm that takes
 * thirty seconds is thirty seconds of bare spinner, and one that takes longer
 * than the client's abort is a spinner that never resolves at all, because
 * every answer arrives too late to be believed.
 *
 * So `confirmPayment` is fired **once, in the background**, purely to settle,
 * and the display polls `getPayment` — a plain read, measured at well under a
 * second. Whichever path actually settles the row (this confirm, or Stripe's
 * webhook arriving from the other side) the next read picks it up within one
 * poll, so the buyer sees "You're all set" the moment the grant commits
 * rather than when the slowest request happens to return. It also means the
 * summary — what they bought, what they paid — is on screen immediately
 * instead of behind the settle.
 *
 * Polling stops the moment the server says the payment is no longer
 * `is_working` — the one flag this screen branches on, true while the money
 * has yet to settle *or* has settled and what was bought is still being
 * handed over.
 */

/** Between polls. Short enough not to feel stuck, long enough not to hammer. */
const POLL_MS = 2500;
/** ~100 seconds. Past this the buyer is told to check back rather than wait. */
const MAX_POLLS = 40;
/** Tries at settling before leaving it to the webhook. */
const SETTLE_ATTEMPTS = 3;
/** Between those tries. */
const SETTLE_RETRY_MS = 4000;

/**
 * Whether a failed request is the server's settled answer or just a bad moment.
 *
 * A 404 is settled: there is no such payment, or it is not this account's, and
 * asking again for a hundred seconds changes neither. Everything else — a 502
 * from a worker that ran out of time, a gateway timeout, a dropped connection,
 * a throttle — says nothing about the payment itself, which by this point has
 * already been taken at Stripe. Those are worth asking again, because the
 * webhook settles the same row from the other side and the next poll simply
 * reads the answer.
 */
function isFinalError(error) {
  return error?.status === 404;
}

function Shell({ children }) {
  return (
    <section className="py-16">
      <div className="cn-container max-w-[640px]">
        <div className="grid gap-6 rounded-cn-lg border border-cn-rule bg-white p-10 shadow-cn-2">
          {children}
        </div>
      </div>
    </section>
  );
}

function Badge({ tone, icon: Icon, spin = false }) {
  const tones = {
    success: "bg-cn-ok/10 text-cn-ok",
    working: "bg-cn-accent/10 text-cn-accent",
    warn: "bg-cn-warn/10 text-cn-warn",
    error: "bg-cn-live/10 text-cn-live",
  };
  return (
    <span
      aria-hidden="true"
      className={`grid h-14 w-14 place-items-center rounded-full ${tones[tone]}`}
    >
      <Icon className={`h-7 w-7 ${spin ? "animate-spin" : ""}`} />
    </span>
  );
}

function Title({ children }) {
  return (
    <h1 className="text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-ink">
      {children}
    </h1>
  );
}

function Body({ children }) {
  return <p className="text-cn-base leading-relaxed text-cn-ink-2">{children}</p>;
}

function Summary({ payment }) {
  if (!payment) return null;
  return (
    <div className="grid gap-2 rounded-cn border border-cn-rule bg-cn-paper-2 p-4">
      {(payment.items || []).map((item) => (
        <div key={item.id} className="flex items-start justify-between gap-4 text-cn-sm">
          <span className="min-w-0 text-cn-ink-2">
            {item.label}
            {item.quantity > 1 ? ` x${item.quantity}` : ""}
          </span>
          <span className="flex-none font-semibold tabular-nums text-cn-ink">
            {formatCoursePrice(item.line_total)}
          </span>
        </div>
      ))}
      <div className="flex items-center justify-between gap-4 border-t border-cn-rule pt-2 text-cn-sm">
        <b className="text-cn-ink">Paid</b>
        <b className="tabular-nums text-cn-ink">{formatCoursePrice(payment.amount)}</b>
      </div>
      <div className="flex items-center justify-between gap-4 text-cn-sm text-cn-muted">
        <span>Reference</span>
        <span className="font-mono">{payment.reference}</span>
      </div>
      {/* The order number, for a merch purchase. It is the number the shop's
          own emails and its admin screen are about, so a buyer who has to ask
          us anything quotes this rather than the payment's reference. */}
      {payment.fulfillment_result?.order_reference && (
        <div className="flex items-center justify-between gap-4 text-cn-sm text-cn-muted">
          <span>Order</span>
          <span className="font-mono">{payment.fulfillment_result.order_reference}</span>
        </div>
      )}
      {formatPaymentMethod(payment) && (
        <div className="flex items-center justify-between gap-4 text-cn-sm text-cn-muted">
          <span>Paid with</span>
          <span>{formatPaymentMethod(payment)}</span>
        </div>
      )}
    </div>
  );
}

/**
 * The first action on a payment that did not complete.
 *
 * A buyer who pressed Back on Stripe's page, or whose card was declined, has
 * decided nothing except that they are not on the card form any more — so the
 * button they reach for says "Try again" and has to mean it. It used to link
 * to the portal, which is the right door *after* a purchase and a dead end
 * before one: somebody who wanted to pay was handed a dashboard instead.
 *
 * So it reopens the checkout. `payment.retry` is the server's own answer to
 * "what would start this over" (`payments/serializers.retry_checkout_body`),
 * and it goes through the same hook every Buy button in the product uses —
 * which prices the basket again against the live catalog and sends the
 * browser to a **fresh** Stripe session. Nothing is reused from the dead one.
 *
 * `destination` is the fallback, for the payments that cannot be retried: one
 * already paid, one refunded, or a row whose payload predates the retry
 * field list. A link somewhere is better than a button that cannot work.
 */
function TryAgainButton({ payment, destination }) {
  const checkout = useStripeCheckout({
    fallbackMessage: "We could not reopen the payment page. Please try again.",
  });

  if (!payment.retry) {
    return (
      <Link href={destination.href} className={CN_BTN_PRIMARY}>
        {destination.label}
        <ArrowRight className="h-4 w-4" />
      </Link>
    );
  }

  return (
    <button
      type="button"
      onClick={() => checkout.start(payment.retry)}
      disabled={checkout.isSubmitting}
      className={CN_BTN_PRIMARY}
    >
      {checkout.isSubmitting ? (
        <>
          <Loader2 className="h-4 w-4 animate-spin" />
          Opening checkout…
        </>
      ) : (
        <>
          Try again
          <ArrowRight className="h-4 w-4" />
        </>
      )}
    </button>
  );
}

export default function CheckoutResultScreen() {
  const searchParams = useSearchParams();
  const reference = searchParams.get("ref");
  // Stripe's own cancel URL carries this. It is a hint about which button the
  // buyer pressed, never the verdict — the server still has the last word,
  // because a session can be paid and the browser still land here.
  const wasCancelled = searchParams.get("cancelled") === "1";
  const polls = useRef(0);
  const settling = useRef(false);
  const queryClient = useQueryClient();

  // Settle once, off to one side. Nothing on screen waits for this: the poll
  // below is what notices it worked, and Stripe's webhook settles the same
  // row from the other side, so a confirm that is slow, aborted or outright
  // refused costs the buyer nothing but a few more seconds of "Finishing up".
  // A 404 is the one answer worth stopping on — there is nothing here to
  // settle, and asking again cannot change that.
  useEffect(() => {
    if (!reference || settling.current) return undefined;
    settling.current = true;
    let abandoned = false;

    (async () => {
      for (let attempt = 0; attempt < SETTLE_ATTEMPTS; attempt += 1) {
        try {
          await confirmPayment(reference);
          break;
        } catch (settleError) {
          if (abandoned || isFinalError(settleError)) return;
          await new Promise((resolve) => setTimeout(resolve, SETTLE_RETRY_MS));
          if (abandoned) return;
        }
      }
      // Don't make the buyer wait out the poll interval for news we have.
      queryClient.invalidateQueries({ queryKey: ["payment", reference] });
    })();

    return () => {
      abandoned = true;
    };
  }, [reference, queryClient]);

  const { data: payment, isLoading, isError, error } = useQuery({
    queryKey: ["payment", reference],
    queryFn: async () => {
      polls.current += 1;
      return (await getPayment(reference))?.data || null;
    },
    enabled: Boolean(reference),
    // One attempt is enough: the query itself retries on a schedule below,
    // and reading a payment never changes it.
    retry: 1,
    refetchInterval: (query) => {
      if (polls.current >= MAX_POLLS) return false;
      const current = query.state.data;
      // No answer at all yet. A request that *failed* is not a payment that
      // failed — the money has already moved at Stripe and the webhook may be
      // settling it underneath us — so this keeps asking rather than giving
      // up on the first bad reply, which is what used to put "We couldn't
      // check that payment" in front of somebody who had just been charged.
      // `isFinalError` below is the one answer worth believing first time.
      if (!current) return isFinalError(query.state.error) ? false : POLL_MS;
      if (!current.is_working) return false;
      // Stripe's cancel URL means the buyer pressed Back on its page, and a
      // session they walked away from stays `open` at Stripe until it expires
      // — hours later. Polling that is a hundred seconds of spinner in front
      // of somebody who has already decided. One check still runs, because
      // this is only ever a hint about which button was pressed and the
      // server has the last word; it just isn't repeated.
      if (wasCancelled && current.status === "PENDING") return false;
      return POLL_MS;
    },
    refetchOnWindowFocus: false,
  });

  if (!reference) {
    return (
      <Shell>
        <Badge tone="warn" icon={AlertCircle} />
        <Title>We couldn&apos;t find that payment</Title>
        <Body>
          This page needs a payment reference, and there isn&apos;t one in the
          address. If you were part-way through a purchase, start it again from
          the Buy button — nothing will be charged twice.
        </Body>
        <Link href={ROUTES.HOME} className={CN_BTN_SECONDARY}>
          Back to Cool Nerdz
        </Link>
      </Shell>
    );
  }

  // Still asking, or asking again after a reply we had no reason to believe.
  //
  // The poll cap bounds *every* way of having no payment yet, not just the
  // failures. Written as "no payment and no error" alone it could never end:
  // a 200 carrying an empty body is neither, so the page would sit on this
  // spinner for the rest of the session with nothing left to change its mind.
  // Past the cap the buyer gets the screen below, which at least names the
  // reference and tells them what to do with it.
  if (polls.current < MAX_POLLS && (isLoading || (!payment && !isFinalError(error)))) {
    return (
      <Shell>
        <Badge tone="working" icon={Loader2} spin />
        <Title>Checking your payment…</Title>
        <Body>This takes a moment. Please don&apos;t close this page.</Body>
      </Shell>
    );
  }

  if (isError || !payment) {
    return (
      <Shell>
        <Badge tone="warn" icon={AlertCircle} />
        <Title>We couldn&apos;t check that payment</Title>
        <Body>
          Your payment may still have gone through. Quote reference{" "}
          <b className="font-mono text-cn-ink">{reference}</b> if you need to
          ask us about it, and check your email for a receipt before trying
          again.
        </Body>
        <Link href={ROUTES.HOME} className={CN_BTN_SECONDARY}>
          Back to Cool Nerdz
        </Link>
      </Shell>
    );
  }

  const destination = destinationFor(payment.kind);

  // Still settling. Includes "paid, and what you bought is being handed over",
  // which is why the wording promises the purchase rather than the payment.
  // A payment the buyer backed out of falls through to the last block below,
  // which is the one that says nothing was charged.
  if (payment.is_working && !(wasCancelled && payment.status === "PENDING")) {
    const stalled = polls.current >= MAX_POLLS;
    return (
      <Shell>
        <Badge tone="working" icon={stalled ? AlertCircle : Loader2} spin={!stalled} />
        <Title>{stalled ? "This is taking longer than usual" : "Finishing up…"}</Title>
        <Body>
          {stalled ? (
            <>
              Your payment is still being confirmed. You can safely close this
              page — we&apos;ll email you, and your purchase will appear in your
              account as soon as it lands. Reference{" "}
              <b className="font-mono text-cn-ink">{payment.reference}</b>.
            </>
          ) : (
            "We're confirming your payment and setting up your purchase. Please don't close this page."
          )}
        </Body>
        <Summary payment={payment} />
        {stalled && (
          <Link href={destination.href} className={CN_BTN_SECONDARY}>
            {destination.label}
          </Link>
        )}
      </Shell>
    );
  }

  if (payment.status === "PAID" && payment.is_fulfilled) {
    return (
      <Shell>
        <Badge tone="success" icon={CheckCircle2} />
        <Title>You&apos;re all set</Title>
        <Body>{destination.done}</Body>
        <Summary payment={payment} />
        {/* The purchase does not depend on the email, and this says so.
            Mail goes out on a background queue after the grant has committed
            (`common.mail.send_branded_mail_in_background`), so it can arrive
            minutes later or — if our mail server is having a bad day — not at
            all, while the access itself is already open. Without this line a
            buyer whose confirmation never lands reads that silence as a
            failed purchase and pays twice. The receipt button beside it is
            Stripe's own and does not go through our mailbox. */}
        <p className="text-cn-sm leading-relaxed text-cn-muted">
          Your access is open now — it doesn&apos;t depend on email. A
          confirmation can take a few minutes to arrive, and everything you
          bought is already in your account.
        </p>
        <div className="grid gap-3 sm:grid-cols-2">
          <Link href={destination.href} className={CN_BTN_PRIMARY}>
            {destination.label}
            <ArrowRight className="h-4 w-4" />
          </Link>
          {payment.receipt_url && (
            <a
              href={payment.receipt_url}
              target="_blank"
              rel="noopener noreferrer"
              className={CN_BTN_SECONDARY}
            >
              <Receipt className="h-4 w-4" />
              View receipt
            </a>
          )}
        </div>
      </Shell>
    );
  }

  // Paid, and we could not hand it over. The money is ours and the thing is
  // not theirs — the one state on this screen somebody at Cool Nerdz has
  // already been told about (`payments.services._notify_admins_of_failure`).
  if (payment.status === "PAID") {
    return (
      <Shell>
        <Badge tone="warn" icon={AlertCircle} />
        <Title>Your payment went through</Title>
        <Body>{payment.buyer_message}</Body>
        <Summary payment={payment} />
        <Link href={ROUTES.STUDENT_PORTAL} className={CN_BTN_SECONDARY}>
          Open my portal
        </Link>
      </Shell>
    );
  }

  const cancelled = payment.status === "CANCELLED" || wasCancelled;
  return (
    <Shell>
      <Badge tone={cancelled ? "warn" : "error"} icon={XCircle} />
      <Title>{cancelled ? "Payment cancelled" : "Payment didn't go through"}</Title>
      <Body>
        {payment.buyer_message ||
          "Nothing has been charged. You can try again whenever you're ready."}
      </Body>
      <div className="grid gap-3 sm:grid-cols-2">
        <TryAgainButton payment={payment} destination={destination} />
        <Link href={ROUTES.HOME} className={CN_BTN_SECONDARY}>
          Back to Cool Nerdz
        </Link>
      </div>
    </Shell>
  );
}
