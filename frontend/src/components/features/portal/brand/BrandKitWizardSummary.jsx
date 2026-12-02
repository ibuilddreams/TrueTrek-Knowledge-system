"use client";

/** The review step: every answer, grouped by the step it was given in. */
export default function BrandKitWizardSummary({ steps, answers, onJumpToStep }) {
  const render = (field) => {
    const value = answers[field.key];

    if (Array.isArray(value)) {
      if (value.length === 0) return <span className="text-cn-p-muted">Not answered</span>;
      return (
        <ul className="space-y-0.5">
          {value.map((row, index) => (
            <li key={`${row.platform || "row"}-${index}`}>
              {[row.platform, row.handle, row.followers && `${row.followers} followers`, row.engagement]
                .filter(Boolean)
                .join(" · ")}
            </li>
          ))}
        </ul>
      );
    }

    const text = String(value || "").trim();
    if (!text) return <span className="text-cn-p-muted">Not answered</span>;
    return <span className="whitespace-pre-line">{text}</span>;
  };

  return (
    <div className="space-y-5">
      <p className="text-sm leading-relaxed text-cn-p-ink-2">
        Check your answers. Your kit is written from these and nothing else — no number,
        award or follower count is ever added for you, so anything left blank here is
        something the kit will tell you to go and fill in.
      </p>

      {steps.map((step) => (
        <div key={step.id} className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4">
          <div className="mb-3 flex items-center justify-between gap-3">
            <h4 className="text-[13px] font-bold text-cn-p-ink">{step.title}</h4>
            <button
              type="button"
              onClick={() => onJumpToStep(step.id)}
              className="text-[11px] font-semibold text-cn-p-accent hover:underline"
            >
              Edit
            </button>
          </div>
          <dl className="space-y-2.5">
            {step.fields.map((field) => (
              <div key={field.key} className="grid gap-0.5 sm:grid-cols-[minmax(0,13rem)_minmax(0,1fr)]">
                <dt className="text-[11px] font-semibold text-cn-p-ink-2">{field.label}</dt>
                <dd className="text-[13px] leading-relaxed text-cn-p-ink">{render(field)}</dd>
              </div>
            ))}
          </dl>
        </div>
      ))}
    </div>
  );
}
