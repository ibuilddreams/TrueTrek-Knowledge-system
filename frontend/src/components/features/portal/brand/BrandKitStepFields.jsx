"use client";

import BrandKitField from "./BrandKitField";
import SocialAccountsField from "./SocialAccountsField";

const SOCIAL_ACCOUNTS_KEY = "social_accounts";

/** One step's worth of questions, routed to the right field component. */
export default function BrandKitStepFields({
  step,
  answers,
  errors = {},
  platforms,
  maxSocialAccounts,
  onChange,
  disabled,
}) {
  return (
    <div className="space-y-5">
      {step.fields.map((field) =>
        field.type === SOCIAL_ACCOUNTS_KEY || field.key === SOCIAL_ACCOUNTS_KEY ? (
          <SocialAccountsField
            key={field.key}
            field={field}
            rows={Array.isArray(answers[field.key]) ? answers[field.key] : []}
            platforms={platforms}
            max={maxSocialAccounts}
            error={errors[field.key]}
            onChange={onChange}
            disabled={disabled}
          />
        ) : (
          <BrandKitField
            key={field.key}
            field={field}
            value={answers[field.key]}
            error={errors[field.key]}
            onChange={onChange}
            disabled={disabled}
          />
        ),
      )}
    </div>
  );
}
