"use client";

import { pickKitAccent } from "@/lib/brandKit";

/**
 * The generated kit, as the sponsor will read it.
 *
 * Laid out to match `brand_validator/kit_document.py` section for section —
 * the accent masthead, the hairline under each label, the tinted follower
 * table, the package cards, the closing band — because this is the student's
 * proof of what they are about to send. A preview that looks nothing like the
 * PDF is a preview nobody can trust, so the two are kept deliberately in step
 * and `pickKitAccent` mirrors the renderer's own colour choice.
 *
 * Deliberately without `gaps_to_fill` and `brand_voice`, which are coaching
 * for the athlete and have their own panels. Those two are the difference
 * between a page written for the sponsor and notes written for the athlete.
 */

function Section({ title, accent, children }) {
  return (
    <section>
      <h4
        className="text-[10px] font-bold tracking-[0.1em] uppercase"
        style={{ color: accent }}
      >
        {title}
      </h4>
      <span className="mt-1 mb-3 block h-px w-full" style={{ backgroundColor: accent }} />
      {children}
    </section>
  );
}

export default function BrandKitPreview({ kit }) {
  const platforms = (kit.social_platforms || []).filter((row) => row?.platform);
  const showHandle = platforms.some((row) => row.handle);
  const showEngagement = platforms.some((row) => row.engagement);
  const accent = pickKitAccent(kit.color_palette);

  return (
    <div className="overflow-hidden rounded-2xl border border-cn-p-line bg-cn-p-card shadow-sm">
      {/* The masthead, reversed out of the athlete's own accent exactly as the
          PDF prints it. */}
      <header className="px-7 py-7" style={{ backgroundColor: accent }}>
        <h3 className="text-[28px] leading-tight font-extrabold tracking-[-0.02em] text-white">
          {kit.athlete_name || "Your media kit"}
        </h3>
        {kit.tagline && (
          <p className="mt-1.5 text-sm font-bold text-white/95">{kit.tagline}</p>
        )}
        {kit.sport_line && (
          <p className="mt-1.5 text-xs font-medium text-white/75">{kit.sport_line}</p>
        )}
      </header>

      <div className="space-y-6 px-7 py-6">
        {kit.bio && (
          <p className="text-[15px] leading-relaxed text-cn-p-ink">{kit.bio}</p>
        )}

        {(kit.brand_pillars || []).length > 0 && (
          <Section title="What I stand for" accent={accent}>
            <ul className="grid gap-3 sm:grid-cols-3">
              {kit.brand_pillars.map((pillar, index) => (
                <li key={`${pillar.title}-${index}`}>
                  <p className="text-[13px] font-bold text-cn-p-ink">{pillar.title}</p>
                  {pillar.detail && (
                    <p className="mt-0.5 text-[12px] leading-relaxed text-cn-p-ink-2">
                      {pillar.detail}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          </Section>
        )}

        {(kit.audience_summary || platforms.length > 0) && (
          <Section title="My audience" accent={accent}>
            {kit.audience_summary && (
              <p className="mb-3 text-[13px] leading-relaxed text-cn-p-ink">
                {kit.audience_summary}
              </p>
            )}
            {platforms.length > 0 && (
              <div className="overflow-x-auto rounded-cn-p-sm border border-cn-p-line">
                <table className="w-full text-left text-[13px]">
                  <thead>
                    <tr className="bg-cn-p-page">
                      <th className="px-3 py-2 text-[10px] font-semibold tracking-[0.06em] text-cn-p-ink-2 uppercase">
                        Platform
                      </th>
                      {showHandle && (
                        <th className="px-3 py-2 text-[10px] font-semibold tracking-[0.06em] text-cn-p-ink-2 uppercase">
                          Handle
                        </th>
                      )}
                      <th className="px-3 py-2 text-[10px] font-semibold tracking-[0.06em] text-cn-p-ink-2 uppercase">
                        Followers
                      </th>
                      {showEngagement && (
                        <th className="px-3 py-2 text-[10px] font-semibold tracking-[0.06em] text-cn-p-ink-2 uppercase">
                          Avg. engagement
                        </th>
                      )}
                    </tr>
                  </thead>
                  <tbody>
                    {platforms.map((row, index) => (
                      <tr
                        key={`${row.platform}-${index}`}
                        className="border-t border-cn-p-line"
                      >
                        <td className="px-3 py-2.5 text-cn-p-ink">{row.platform}</td>
                        {showHandle && (
                          <td className="px-3 py-2.5 text-cn-p-ink-2">{row.handle || "—"}</td>
                        )}
                        {/* The number a sponsor is buying, set like one. */}
                        <td className="px-3 py-2.5 font-bold tabular-nums text-cn-p-ink">
                          {row.followers || "—"}
                        </td>
                        {showEngagement && (
                          <td className="px-3 py-2.5 text-cn-p-ink-2">
                            {row.engagement || "—"}
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {kit.audience_demographics && (
              <p className="mt-2 text-[12px] text-cn-p-ink-2">{kit.audience_demographics}</p>
            )}
          </Section>
        )}

        {kit.value_proposition && (
          <Section title="Why partner with me" accent={accent}>
            <p className="text-[13px] leading-relaxed text-cn-p-ink">
              {kit.value_proposition}
            </p>
          </Section>
        )}

        {(kit.deliverables || []).length > 0 && (
          <Section title="What you get" accent={accent}>
            <ul className="space-y-2.5">
              {kit.deliverables.map((entry, index) => (
                <li key={`${entry.title}-${index}`}>
                  <p className="text-[13px] font-bold text-cn-p-ink">{entry.title}</p>
                  {entry.detail && (
                    <p className="mt-0.5 text-[12px] leading-relaxed text-cn-p-ink-2">
                      {entry.detail}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          </Section>
        )}

        {(kit.packages || []).length > 0 && (
          <Section title="Partnership options" accent={accent}>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {kit.packages.map((pack, index) => (
                <div
                  key={`${pack.name}-${index}`}
                  className="overflow-hidden rounded-cn-p-sm bg-cn-p-page"
                >
                  <span className="block h-[3px] w-full" style={{ backgroundColor: accent }} />
                  <div className="p-3.5">
                    <p className="text-[13px] font-bold" style={{ color: accent }}>
                      {pack.name}
                    </p>
                    {pack.description && (
                      <p className="mt-1 text-[11px] leading-relaxed text-cn-p-ink-2">
                        {pack.description}
                      </p>
                    )}
                    {(pack.includes || []).length > 0 && (
                      <ul className="mt-2.5 space-y-1.5">
                        {pack.includes.map((item, position) => (
                          <li
                            key={`${item}-${position}`}
                            className="flex gap-2 text-[11px] leading-relaxed text-cn-p-ink"
                          >
                            <span aria-hidden="true" style={{ color: accent }}>
                              •
                            </span>
                            <span className="min-w-0">{item}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              ))}
            </div>
            {/* The one thing deliberately absent from every package. */}
            <p className="mt-3 text-[11px] text-cn-p-muted">
              No prices are set for you. What to charge depends on your market and your
              audience — work that out with an adult before you quote anyone.
            </p>
          </Section>
        )}

        {(kit.achievements || []).length > 0 && (
          <Section title="Highlights" accent={accent}>
            <ul className="space-y-1.5">
              {kit.achievements.map((item, index) => (
                <li
                  key={`${item}-${index}`}
                  className="flex gap-2.5 text-[13px] leading-relaxed text-cn-p-ink"
                >
                  <span aria-hidden="true" style={{ color: accent }}>
                    •
                  </span>
                  <span className="min-w-0">{item}</span>
                </li>
              ))}
            </ul>
          </Section>
        )}

        {(kit.academics || []).length > 0 && (
          <Section title="Academics and community" accent={accent}>
            <ul className="space-y-1.5">
              {kit.academics.map((item, index) => (
                <li
                  key={`${item}-${index}`}
                  className="flex gap-2.5 text-[13px] leading-relaxed text-cn-p-ink"
                >
                  <span aria-hidden="true" style={{ color: accent }}>
                    •
                  </span>
                  <span className="min-w-0">{item}</span>
                </li>
              ))}
            </ul>
          </Section>
        )}

        <Section title="Let's work together" accent={accent}>
          <div className="overflow-hidden rounded-cn-p-sm bg-cn-p-page">
            <div className="p-4">
              {kit.call_to_action && (
                <p className="mb-2.5 text-[13px] leading-relaxed text-cn-p-ink">
                  {kit.call_to_action}
                </p>
              )}
              <p className="text-[14px] font-bold break-words text-cn-p-ink">
                {[kit.contact?.email, kit.contact?.phone, kit.contact?.website]
                  .filter(Boolean)
                  .join("  ·  ")}
              </p>
              {(kit.contact?.socials || []).length > 0 && (
                <p className="mt-1 text-[12px] text-cn-p-ink-2">
                  {kit.contact.socials.join(" · ")}
                </p>
              )}
            </div>
          </div>
        </Section>
      </div>
    </div>
  );
}
