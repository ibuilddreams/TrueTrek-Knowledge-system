"use client";

import { useEffect, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { ExternalLink, Lock, ShoppingBag } from "lucide-react";
import AddressAutocompleteField from "@/components/features/store/AddressAutocompleteField";
import Modal from "@/components/ui/Modal";
import PhoneNumberField from "@/components/ui/PhoneNumberField";
import {
  CHECKOUT_REDIRECT_NOTE,
  CHECKOUT_SECURITY_HEADING,
  CHECKOUT_STORE_NOTE,
} from "@/constants/checkout";
import {
  US_COUNTRY_NAME,
  countryOptions,
  normalizeCountry,
  normalizeUsState,
  stateOptions,
} from "@/data/usStates";
import { useAuth } from "@/hooks/useAuth";
import { useProductCart } from "@/hooks/useProductCart";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { isPartialUsPhoneNumber } from "@/lib/phone";
import { formatProductPrice } from "@/lib/products";
import { toastError } from "@/lib/toast";
import { placeProductOrder } from "@/services/productsService";
import { PAYMENT_KINDS, startCheckout } from "@/services/paymentsService";

// Where a bag becomes an order, and then a payment.
//
// **Two steps, in that order, and the order matters.** The order is written
// down first (`products.services.create_order`, one transaction that resolves
// every line against the live catalog, refuses the order if any of them has
// gone, snapshots the prices and takes the stock), and only then is Stripe
// asked for the money. Paying first would mean charging a card and only then
// discovering the last tee had sold — the one sequence of those two steps
// that cannot be recovered from. An abandoned payment therefore leaves a
// PENDING order, which is exactly what this shop's orders screen has always
// shown and what an admin already knows how to cancel.
//
// There is no card field here. The card is typed on Stripe's own hosted page,
// which is also why the note at the foot names Stripe rather than making a
// promise about fields this screen no longer renders.

const INITIAL_FORM = {
  full_name: "",
  email: "",
  phone: "",
  address_line1: "",
  address_line2: "",
  city: "",
  state: "",
  postal_code: "",
  // The one country this shop ships from, filled in rather than asked for:
  // it is the only option the select offers, and an empty required field a
  // buyer can only answer one way is a step that exists to be stepped over.
  country: US_COUNTRY_NAME,
  notes: "",
};

const FIELD =
  "h-[50px] w-full rounded-cn-sm border border-cn-rule-strong bg-white px-4 text-cn-base text-cn-ink transition-colors duration-150 placeholder:text-cn-muted hover:border-cn-ink-2 focus:outline-none focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent disabled:opacity-60";
const LABEL = "mb-1.5 block text-cn-sm font-semibold text-cn-ink";
const ERROR = "mt-1 text-cn-sm text-cn-live";
const HINT = "mt-1 text-cn-sm text-cn-muted";

const REQUIRED_FIELDS = [
  ["full_name", "Please enter the name the order is for."],
  ["email", "Please enter an email we can send the confirmation to."],
  ["address_line1", "Please enter a street address."],
  ["city", "Please enter a city."],
  ["postal_code", "Please enter a postal or ZIP code."],
  ["state", "Please choose a state."],
  ["country", "Please choose a country."],
];

function Field({ label, name, form, errors, onChange, disabled, ...rest }) {
  return (
    <div>
      <label className={LABEL} htmlFor={`checkout-${name}`}>
        {label}
      </label>
      <input
        id={`checkout-${name}`}
        name={name}
        value={form[name]}
        onChange={onChange}
        disabled={disabled}
        className={FIELD}
        {...rest}
      />
      {errors[name] && <p className={ERROR}>{errors[name]}</p>}
    </div>
  );
}

// What a geocoder's answer becomes before it reaches one of the selects: a
// region as its two-letter code ("Georgia" and "GA" are the same option), a
// country under this app's one spelling of it ("USA" is "United States"). An
// answer neither select knows is kept exactly as it came rather than dropped —
// `stateOptions`/`countryOptions` show it, and the buyer can correct it.
function normalizeResolved(key, value) {
  const trimmed = String(value || "").trim();
  if (key === "country") return normalizeCountry(trimmed);
  if (key === "state") return normalizeUsState(trimmed) || trimmed;
  return trimmed;
}

// The same field, as a native select. `options` is `{value, label}` from
// `data/usStates`, which is also what carries a stored answer that is not on
// the list through as its own option — so a geocoder that resolved an address
// outside the US fills these two in rather than being thrown away.
function SelectField({
  label,
  name,
  form,
  errors,
  onChange,
  disabled,
  options,
  placeholder,
  autoComplete,
}) {
  return (
    <div>
      <label className={LABEL} htmlFor={`checkout-${name}`}>
        {label}
      </label>
      <select
        id={`checkout-${name}`}
        name={name}
        value={form[name]}
        onChange={onChange}
        disabled={disabled}
        autoComplete={autoComplete}
        className={`${FIELD} cn-select`}
      >
        <option value="">{placeholder}</option>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      {errors[name] && <p className={ERROR}>{errors[name]}</p>}
    </div>
  );
}

// `onPlaced` is gone with the order-placed screen it closed: a successful
// checkout now navigates to Stripe, so there is no moment at which this
// modal is still mounted and finished with.
export default function ProductCheckoutModal({ isOpen, onClose }) {
  const { user, isAuthenticated } = useAuth();
  const { items, subtotal, orderItems, clear } = useProductCart();

  const [form, setForm] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});

  // Prefilled from the signed-in account as a convenience only — the order
  // stores what was typed here, because the address a student ships to is not
  // necessarily the name on their account.
  useEffect(() => {
    if (!isOpen) return;
    setErrors({});
    setForm({
      ...INITIAL_FORM,
      full_name: (isAuthenticated && user?.name) || "",
      email: (isAuthenticated && user?.email) || "",
    });
  }, [isOpen, isAuthenticated, user?.name, user?.email]);

  // One mutation for both steps, so the button stays busy across them and a
  // buyer never sees "order placed" on a screen that is about to navigate.
  const orderMutation = useMutation({
    mutationFn: async (payload) => {
      const order = (await placeProductOrder(payload))?.data;
      if (!order?.id) throw new Error("The order could not be placed.");
      const checkout = (
        await startCheckout({
          kind: PAYMENT_KINDS.PRODUCT_ORDER,
          order_id: order.id,
        })
      )?.data;
      return { order, checkout };
    },
  });

  const isSubmitting = orderMutation.isPending;

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((previous) => ({ ...previous, [name]: value }));
    setErrors((previous) => ({ ...previous, [name]: null }));
  };

  // `PhoneNumberField` hands back the stored shape (`+1 404-555-0137`) rather
  // than a DOM event, because the value it keeps is not the string in the box:
  // the `+1` is rendered beside the input and put back here.
  const handlePhoneChange = (next) => {
    setForm((previous) => ({ ...previous, phone: next }));
    setErrors((previous) => ({ ...previous, phone: null }));
  };

  // What a picked suggestion fills in. Only the parts the geocoder actually
  // knew are written: a record missing a region must not wipe one the buyer
  // typed correctly, and an apartment number is theirs rather than the
  // geocoder's. The fields all stay editable afterwards.
  const handleAddressResolved = (fields) => {
    const filled = Object.entries(fields || {}).filter(
      ([key, resolved]) => key !== "address_line1" && String(resolved || "").trim(),
    );
    if (filled.length === 0) return;
    setForm((previous) => {
      const next = { ...previous };
      filled.forEach(([key, resolved]) => {
        next[key] = normalizeResolved(key, resolved);
      });
      return next;
    });
    setErrors((previous) => {
      const next = { ...previous };
      filled.forEach(([key]) => {
        next[key] = null;
      });
      return next;
    });
  };

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (items.length === 0) return;

    const nextErrors = {};
    REQUIRED_FIELDS.forEach(([name, message]) => {
      if (!form[name].trim()) nextErrors[name] = message;
    });
    if (form.email.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      nextErrors.email = "Please check that email address.";
    }
    // Blank is fine — the number is optional and only exists for a delivery
    // question. Half a number is the one state worth stopping on, since it is
    // a number nobody can ring and the buyer is the only person who can
    // finish it.
    if (isPartialUsPhoneNumber(form.phone)) {
      nextErrors.phone = "Please finish the phone number, or clear it.";
    }
    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    try {
      const { checkout } = await orderMutation.mutateAsync({
        items: orderItems,
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        phone: form.phone.trim(),
        address_line1: form.address_line1.trim(),
        address_line2: form.address_line2.trim(),
        city: form.city.trim(),
        state: form.state.trim(),
        postal_code: form.postal_code.trim(),
        country: form.country.trim(),
        notes: form.notes.trim(),
      });
      // The bag is only emptied once the server has the order — a failed
      // request has to leave the buyer exactly where they were. By this point
      // the order exists, so the bag has done its job even if the payment is
      // abandoned on Stripe's page.
      clear();
      if (!checkout?.redirect_url) {
        toastError("We couldn't open the payment page. Please try again.");
        return;
      }
      // Either Stripe's hosted page, or — when account credit covered the
      // whole order — our own receipt, since nobody owing nothing should be
      // shown a card form. Closed first so the page does not leave with a
      // modal animating over it.
      onClose();
      window.location.assign(checkout.redirect_url);
    } catch (error) {
      const fieldErrors = error?.data?.data;
      if (fieldErrors && typeof fieldErrors === "object" && !Array.isArray(fieldErrors)) {
        const mapped = {};
        Object.entries(fieldErrors).forEach(([key, value]) => {
          mapped[key] = Array.isArray(value) ? value[0] : String(value);
        });
        setErrors(mapped);
      }
      toastError(getApiErrorMessage(error, "We couldn't place that order."));
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={ShoppingBag}
      title="Checkout"
      subtitle="Where should we send it?"
      maxWidth="max-w-2xl"
    >
      <form onSubmit={handleSubmit} className="grid gap-4">
        <ul className="m-0 grid list-none gap-2 rounded-cn border border-cn-rule bg-cn-paper-2 p-4">
          {items.map((line) => (
            <li
              key={line.key}
              className="flex items-center justify-between gap-4 text-cn-sm"
            >
              <span className="min-w-0 truncate text-cn-ink-2">
                {line.name}
                {line.variantLabel ? ` — ${line.variantLabel}` : ""} × {line.quantity}
              </span>
              <b className="flex-none tabular-nums text-cn-ink">
                {formatProductPrice(line.unitPrice * line.quantity)}
              </b>
            </li>
          ))}
          <li className="flex items-center justify-between gap-4 border-t border-cn-rule pt-2">
            <b className="text-cn-ink">Subtotal</b>
            <b className="tabular-nums text-cn-ink">{formatProductPrice(subtotal)}</b>
          </li>
        </ul>

        <div className="grid gap-4 sm:grid-cols-2">
          <Field
            label="Full name"
            name="full_name"
            form={form}
            errors={errors}
            onChange={handleChange}
            disabled={isSubmitting}
            autoComplete="name"
            placeholder="Jordan Carter"
          />
          <Field
            label="Email"
            name="email"
            type="email"
            form={form}
            errors={errors}
            onChange={handleChange}
            disabled={isSubmitting}
            autoComplete="email"
            placeholder="you@example.com"
          />
        </div>

        <PhoneNumberField
          id="checkout-phone"
          label="Phone (optional)"
          value={form.phone}
          onChange={handlePhoneChange}
          disabled={isSubmitting}
          error={errors.phone}
          hint="For delivery questions only."
          fieldClassName={FIELD}
          prefixClassName="border-cn-rule-strong text-cn-ink-2"
          labelClassName={LABEL}
          errorClassName={ERROR}
          hintClassName={HINT}
        />

        <AddressAutocompleteField
          label="Street address"
          name="address_line1"
          value={form.address_line1}
          error={errors.address_line1}
          onChange={handleChange}
          onResolved={handleAddressResolved}
          disabled={isSubmitting}
          placeholder="Start typing — 14 Peachtree Street"
          fieldClassName={FIELD}
          labelClassName={LABEL}
          errorClassName={ERROR}
        />

        <Field
          label="Apartment, suite (optional)"
          name="address_line2"
          form={form}
          errors={errors}
          onChange={handleChange}
          disabled={isSubmitting}
          autoComplete="address-line2"
        />

        <div className="grid gap-4 sm:grid-cols-3">
          <Field
            label="City"
            name="city"
            form={form}
            errors={errors}
            onChange={handleChange}
            disabled={isSubmitting}
            autoComplete="address-level2"
          />
          <SelectField
            label="State"
            name="state"
            form={form}
            errors={errors}
            onChange={handleChange}
            disabled={isSubmitting}
            options={stateOptions(form.state)}
            placeholder="Choose a state"
            // The browser's own address autofill writes the USPS code here,
            // which is what these options are keyed by, so a saved address
            // lands on a real option rather than on nothing.
            autoComplete="address-level1"
          />
          <Field
            label="Postal code"
            name="postal_code"
            form={form}
            errors={errors}
            onChange={handleChange}
            disabled={isSubmitting}
            autoComplete="postal-code"
          />
        </div>

        <SelectField
          label="Country"
          name="country"
          form={form}
          errors={errors}
          onChange={handleChange}
          disabled={isSubmitting}
          options={countryOptions(form.country)}
          placeholder="Choose a country"
          autoComplete="country-name"
        />

        <div>
          <label className={LABEL} htmlFor="checkout-notes">
            Anything we should know? (optional)
          </label>
          <textarea
            id="checkout-notes"
            name="notes"
            value={form.notes}
            onChange={handleChange}
            disabled={isSubmitting}
            rows={3}
            className="w-full resize-none rounded-cn-sm border border-cn-rule-strong bg-white px-4 py-3 text-cn-base text-cn-ink transition-colors duration-150 placeholder:text-cn-muted hover:border-cn-ink-2 focus:outline-none focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent disabled:opacity-60"
            placeholder="A gate code, a delivery window…"
          />
        </div>

        <div className="flex items-start gap-3 rounded-cn border border-cn-rule bg-cn-paper-2 p-4">
          <Lock aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none text-cn-accent" />
          <div>
            <p className="text-cn-sm font-semibold text-cn-ink">
              {CHECKOUT_SECURITY_HEADING}
            </p>
            <p className="mt-1 text-cn-sm leading-relaxed text-cn-ink-2">
              {CHECKOUT_STORE_NOTE}
            </p>
          </div>
        </div>

        <div className="flex flex-col-reverse gap-3 border-t border-cn-rule pt-5 sm:flex-row sm:justify-end">
          <button
            type="button"
            onClick={handleClose}
            disabled={isSubmitting}
            className="inline-flex h-[50px] items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-6 text-sm font-semibold text-cn-ink shadow-cn-1 transition-colors duration-150 hover:border-cn-ink disabled:cursor-not-allowed disabled:opacity-60"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={isSubmitting || items.length === 0}
            className="inline-flex h-[50px] items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting ? (
              <>
                <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent" />
                Opening secure payment…
              </>
            ) : (
              <>
                <ExternalLink className="h-4 w-4" />
                {`Pay ${formatProductPrice(subtotal)}`}
              </>
            )}
          </button>
        </div>

        <p className="text-center text-cn-sm text-cn-muted">{CHECKOUT_REDIRECT_NOTE}</p>
      </form>
    </Modal>
  );
}
