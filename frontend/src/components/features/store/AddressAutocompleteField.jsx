"use client";

import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Loader2, MapPin } from "lucide-react";
import {
  MIN_QUERY_LENGTH,
  newLookupSession,
  resolveAddress,
  searchAddresses,
} from "@/services/addressLookupService";

// The street-address field, with the rest of the address behind it.
//
// It is an ordinary text input first and a combobox second, and that order is
// the whole design: the buyer may type every character of an address no
// geocoder has ever heard of and the form will take it. A suggestion is an
// offer, never a gate — nothing here can refuse what was typed, and picking
// one only fills the city, region, postal code and country fields the buyer
// would otherwise fill by hand.
//
// It lives in `features/store/` rather than `components/ui/` because it is
// painted in the public site's `cn-*` skin and the checkout hands it that
// skin's own class strings, so there is no second palette table here to drift
// out of step with the form around it. If a second address form ever appears,
// this moves up to `ui/` with a `tone` prop, the way `DateTimePicker` has one.

const DROPDOWN_ESTIMATED_HEIGHT = 280;
const DEBOUNCE_MS = 300;

export default function AddressAutocompleteField({
  label,
  name,
  value,
  onChange,
  onResolved,
  error,
  disabled = false,
  placeholder,
  autoComplete = "address-line1",
  fieldClassName = "",
  labelClassName = "",
  errorClassName = "",
}) {
  const inputId = `checkout-${name}`;
  const listboxId = useId();

  const [suggestions, setSuggestions] = useState([]);
  const [isOpen, setIsOpen] = useState(false);
  const [isSearching, setIsSearching] = useState(false);
  const [isResolving, setIsResolving] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [popupStyle, setPopupStyle] = useState(null);

  const containerRef = useRef(null);
  const inputRef = useRef(null);
  const popupRef = useRef(null);
  const searchAbortRef = useRef(null);
  const resolveAbortRef = useRef(null);
  // One Places session spans the keystrokes of a single address and is spent
  // by the lookup that ends it; a new one is minted after each selection.
  const sessionRef = useRef(newLookupSession());
  // Set when the input's value was written by a selection rather than typed,
  // so filling the field does not immediately search for what it just filled.
  const skipNextSearchRef = useRef(false);

  const close = useCallback(() => {
    setIsOpen(false);
    setActiveIndex(-1);
  }, []);

  // Dismissing the dropdown with an outside click must not also hand that
  // click to the modal backdrop underneath, which closes the whole checkout —
  // one click, two actions. Closing happens on mousedown and the click that
  // follows is swallowed in the capture phase, before React's root listener
  // can route it anywhere. Both listeners are bound for the component's
  // lifetime: scoping them to `isOpen` would tear the swallower down in the
  // same render that closed the dropdown, before the click arrives.
  // (`SearchableSelect` documents the same pair.)
  const isOpenRef = useRef(false);
  const swallowNextClickRef = useRef(false);

  useEffect(() => {
    isOpenRef.current = isOpen;
  }, [isOpen]);

  useEffect(() => {
    const handleMouseDown = (event) => {
      swallowNextClickRef.current = false;
      if (!isOpenRef.current) return;
      if (containerRef.current?.contains(event.target)) return;
      if (popupRef.current?.contains(event.target)) return;
      close();
      swallowNextClickRef.current = true;
    };
    const handleClickCapture = (event) => {
      if (!swallowNextClickRef.current) return;
      swallowNextClickRef.current = false;
      event.stopPropagation();
    };

    document.addEventListener("mousedown", handleMouseDown);
    document.addEventListener("click", handleClickCapture, true);
    return () => {
      document.removeEventListener("mousedown", handleMouseDown);
      document.removeEventListener("click", handleClickCapture, true);
    };
  }, [close]);

  // Abandon anything in flight when the field goes away with the modal.
  useEffect(
    () => () => {
      searchAbortRef.current?.abort();
      resolveAbortRef.current?.abort();
    },
    [],
  );

  // The search itself: debounced, and with the previous request aborted rather
  // than left running, so a slow answer to "700 P" can never land on top of
  // the answer to "700 Peachtree".
  useEffect(() => {
    if (skipNextSearchRef.current) {
      skipNextSearchRef.current = false;
      return undefined;
    }

    const query = (value || "").trim();
    if (disabled || query.length < MIN_QUERY_LENGTH) {
      searchAbortRef.current?.abort();
      setSuggestions([]);
      setIsSearching(false);
      close();
      return undefined;
    }

    const timer = setTimeout(async () => {
      searchAbortRef.current?.abort();
      const controller = new AbortController();
      searchAbortRef.current = controller;
      setIsSearching(true);
      try {
        const results = await searchAddresses(query, {
          signal: controller.signal,
          sessionToken: sessionRef.current,
        });
        if (controller.signal.aborted) return;
        setSuggestions(results);
        setActiveIndex(-1);
        setIsOpen(results.length > 0);
      } catch (lookupError) {
        if (lookupError?.name === "AbortError") return;
        // A geocoder that is down, rate-limiting us or misconfigured costs the
        // buyer nothing: the field is still a field. Logged rather than
        // toasted, because nobody asked for a lookup.
        console.warn("Address lookup failed", lookupError);
        setSuggestions([]);
        close();
      } finally {
        if (!controller.signal.aborted) setIsSearching(false);
      }
    }, DEBOUNCE_MS);

    return () => clearTimeout(timer);
  }, [value, disabled, close]);

  useLayoutEffect(() => {
    if (!isOpen || !containerRef.current) return undefined;

    const updatePosition = () => {
      const rect = containerRef.current.getBoundingClientRect();
      const spaceBelow = window.innerHeight - rect.bottom;
      const spaceAbove = rect.top;
      const openUpward = spaceBelow < DROPDOWN_ESTIMATED_HEIGHT && spaceAbove > spaceBelow;
      setPopupStyle({
        position: "fixed",
        left: rect.left,
        width: rect.width,
        ...(openUpward
          ? { bottom: window.innerHeight - rect.top + 8, maxHeight: spaceAbove - 16 }
          : { top: rect.bottom + 8, maxHeight: spaceBelow - 16 }),
      });
    };

    updatePosition();
    // `true` catches the modal panel's own scroll, not just the window's.
    window.addEventListener("scroll", updatePosition, true);
    window.addEventListener("resize", updatePosition);
    return () => {
      window.removeEventListener("scroll", updatePosition, true);
      window.removeEventListener("resize", updatePosition);
    };
  }, [isOpen, suggestions.length]);

  const handleSelect = async (suggestion) => {
    if (!suggestion) return;
    close();
    setSuggestions([]);
    skipNextSearchRef.current = true;
    onChange({ target: { name, value: suggestion.primary } });

    resolveAbortRef.current?.abort();
    const controller = new AbortController();
    resolveAbortRef.current = controller;
    setIsResolving(true);
    try {
      const fields = await resolveAddress(suggestion, {
        signal: controller.signal,
        sessionToken: sessionRef.current,
      });
      if (controller.signal.aborted) return;
      onResolved?.(fields);
    } catch (lookupError) {
      if (lookupError?.name === "AbortError") return;
      // The street line is already in the field; the rest is typed by hand,
      // which is what happens for every address no geocoder knows anyway.
      console.warn("Address details lookup failed", lookupError);
    } finally {
      if (!controller.signal.aborted) setIsResolving(false);
      // The session this lookup closed is spent either way.
      sessionRef.current = newLookupSession();
    }
  };

  const handleKeyDown = (event) => {
    if (event.key === "Escape") {
      if (isOpen) {
        event.stopPropagation();
        close();
      }
      return;
    }
    if (event.key === "Tab") {
      close();
      return;
    }
    if (!isOpen || suggestions.length === 0) return;

    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((index) => (index + 1) % suggestions.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((index) => (index <= 0 ? suggestions.length - 1 : index - 1));
    } else if (event.key === "Enter" && activeIndex >= 0) {
      // Only swallowed when a suggestion is actually highlighted, so Enter
      // still submits the form the rest of the time.
      event.preventDefault();
      handleSelect(suggestions[activeIndex]);
    }
  };

  const isBusy = isSearching || isResolving;

  const dropdown =
    isOpen && suggestions.length > 0 && popupStyle
      ? createPortal(
          <ul
            ref={popupRef}
            id={listboxId}
            role="listbox"
            aria-label="Address suggestions"
            style={popupStyle}
            // Above the modal's own z-[100]; portalled to the body so the
            // backdrop's blur, which makes it the containing block for fixed
            // children, cannot capture it and the panel's overflow cannot
            // clip it.
            className="z-[110] m-0 list-none overflow-y-auto rounded-cn border border-cn-rule-strong bg-white p-1 shadow-cn-3"
          >
            {suggestions.map((suggestion, index) => (
              <li key={suggestion.id} role="presentation">
                <button
                  type="button"
                  role="option"
                  aria-selected={index === activeIndex}
                  onMouseEnter={() => setActiveIndex(index)}
                  onClick={() => handleSelect(suggestion)}
                  className={`flex w-full items-start gap-2.5 rounded-cn-sm px-3 py-2.5 text-left transition-colors duration-100 ${
                    index === activeIndex ? "bg-cn-paper-2" : "bg-transparent"
                  }`}
                >
                  <MapPin
                    aria-hidden="true"
                    className="mt-0.5 h-4 w-4 flex-none text-cn-accent"
                  />
                  <span className="min-w-0">
                    <span className="block truncate text-cn-sm font-semibold text-cn-ink">
                      {suggestion.primary}
                    </span>
                    {suggestion.secondary && (
                      <span className="block truncate text-cn-sm text-cn-muted">
                        {suggestion.secondary}
                      </span>
                    )}
                  </span>
                </button>
              </li>
            ))}
          </ul>,
          document.body,
        )
      : null;

  return (
    <div ref={containerRef} className="relative">
      <label className={labelClassName} htmlFor={inputId}>
        {label}
      </label>
      <div className="relative">
        <input
          ref={inputRef}
          id={inputId}
          name={name}
          value={value}
          onChange={onChange}
          onKeyDown={handleKeyDown}
          onFocus={() => {
            if (suggestions.length > 0) setIsOpen(true);
          }}
          disabled={disabled}
          className={`${fieldClassName} ${isBusy ? "pr-11" : ""}`}
          placeholder={placeholder}
          autoComplete={autoComplete}
          role="combobox"
          aria-expanded={isOpen}
          aria-controls={isOpen ? listboxId : undefined}
          aria-autocomplete="list"
        />
        {isBusy && (
          <Loader2
            aria-hidden="true"
            className="pointer-events-none absolute right-4 top-1/2 h-4 w-4 -translate-y-1/2 animate-spin text-cn-muted"
          />
        )}
      </div>
      {error && <p className={errorClassName}>{error}</p>}
      <p className="sr-only" aria-live="polite">
        {isOpen && suggestions.length > 0
          ? `${suggestions.length} address suggestions available.`
          : ""}
      </p>
      {dropdown}
    </div>
  );
}
