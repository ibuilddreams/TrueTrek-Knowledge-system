"use client";

import { Info, Lightbulb, TriangleAlert } from "lucide-react";

/**
 * One block of a documentation article.
 *
 * The library's content is authored as data in `data/adminDocs.js`, so this
 * is the single place a block type is turned into markup — a guide gains a
 * table or a callout by naming one, never by anybody writing JSX.
 *
 * Six kinds, and the distinction between the first two is the one that
 * matters to a reader: `steps` is numbered because its order is the
 * instruction, while `list` is a set of points that can be read in any order.
 */

const NOTE_TONES = {
  tip: {
    icon: Lightbulb,
    wrap: "border-cn-p-ok/30 bg-cn-p-ok-bg",
    badge: "bg-cn-p-ok/15 text-cn-p-ok",
    title: "text-cn-p-ok",
  },
  info: {
    icon: Info,
    wrap: "border-cn-p-accent/30 bg-cn-p-soft",
    badge: "bg-cn-p-accent/15 text-cn-p-soft-ink",
    title: "text-cn-p-soft-ink",
  },
  warn: {
    icon: TriangleAlert,
    wrap: "border-cn-p-warn/30 bg-cn-p-warn-bg",
    badge: "bg-cn-p-warn/15 text-cn-p-warn",
    title: "text-cn-p-warn",
  },
};

const BODY_CLASS = "text-[15px] leading-[1.7] text-cn-p-ink-2";

function BlockTitle({ children }) {
  if (!children) return null;
  return (
    <h3 className="mb-3 text-base font-bold tracking-[-0.01em] text-cn-p-ink">
      {children}
    </h3>
  );
}

export default function DocsBlock({ block }) {
  if (!block) return null;

  switch (block.type) {
    case "p":
      return <p className={BODY_CLASS}>{block.text}</p>;

    case "steps":
      return (
        <section>
          <BlockTitle>{block.title}</BlockTitle>
          <ol className="flex flex-col gap-3">
            {block.items.map((item, index) => (
              <li key={index} className="flex items-start gap-3.5">
                <span
                  aria-hidden="true"
                  className="mt-0.5 grid h-7 w-7 flex-none place-items-center rounded-full bg-cn-p-accent text-[13px] font-bold text-white"
                >
                  {index + 1}
                </span>
                <span className={`${BODY_CLASS} pt-0.5`}>{item}</span>
              </li>
            ))}
          </ol>
        </section>
      );

    case "list":
      return (
        <section>
          <BlockTitle>{block.title}</BlockTitle>
          <ul className="flex flex-col gap-2.5">
            {block.items.map((item, index) => (
              <li key={index} className="flex items-start gap-3">
                <span
                  aria-hidden="true"
                  className="mt-[0.6rem] h-1.5 w-1.5 flex-none rounded-full bg-cn-p-accent-soft"
                />
                <span className={BODY_CLASS}>{item}</span>
              </li>
            ))}
          </ul>
        </section>
      );

    case "fields":
      return (
        <section>
          <BlockTitle>{block.title}</BlockTitle>
          <dl className="m-0 overflow-hidden rounded-cn-p-sm border border-cn-p-line">
            {block.items.map((item, index) => (
              <div
                key={item.term}
                className={`grid gap-1 px-4 py-3.5 min-[48rem]:grid-cols-[minmax(9rem,13rem)_minmax(0,1fr)] min-[48rem]:gap-5 ${
                  index % 2 === 1 ? "bg-cn-p-page" : "bg-cn-p-card"
                } ${index > 0 ? "border-t border-cn-p-line" : ""}`}
              >
                <dt className="text-sm font-bold text-cn-p-ink">{item.term}</dt>
                <dd className="m-0 text-sm leading-[1.65] text-cn-p-ink-2">
                  {item.text}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      );

    case "table":
      return (
        <section>
          <BlockTitle>{block.title}</BlockTitle>
          <div className="cn-p-scroll overflow-x-auto rounded-cn-p-sm border border-cn-p-line">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="bg-cn-p-page">
                  {block.columns.map((column) => (
                    <th
                      key={column}
                      scope="col"
                      className="border-b border-cn-p-line px-4 py-3 text-xs font-bold tracking-[0.06em] whitespace-nowrap text-cn-p-ink-2 uppercase"
                    >
                      {column}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {block.rows.map((row, rowIndex) => (
                  <tr key={rowIndex} className="border-t border-cn-p-line first:border-t-0">
                    {row.map((cell, cellIndex) => (
                      <td
                        key={cellIndex}
                        className={`px-4 py-3 align-top leading-[1.6] ${
                          cellIndex === 0
                            ? "font-semibold whitespace-nowrap text-cn-p-ink"
                            : "text-cn-p-ink-2"
                        }`}
                      >
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      );

    case "note": {
      const tone = NOTE_TONES[block.tone] ?? NOTE_TONES.info;
      const NoteIcon = tone.icon;
      return (
        <aside
          className={`flex items-start gap-3.5 rounded-cn-p-sm border p-4 ${tone.wrap}`}
        >
          <span
            aria-hidden="true"
            className={`grid h-8 w-8 flex-none place-items-center rounded-cn-p-sm ${tone.badge}`}
          >
            <NoteIcon className="h-[18px] w-[18px]" strokeWidth={2} />
          </span>
          <div className="min-w-0">
            {block.title && (
              <p className={`text-sm font-bold ${tone.title}`}>{block.title}</p>
            )}
            <p
              className={`text-sm leading-[1.65] text-cn-p-ink-2 ${
                block.title ? "mt-1" : ""
              }`}
            >
              {block.text}
            </p>
          </div>
        </aside>
      );
    }

    default:
      return null;
  }
}
