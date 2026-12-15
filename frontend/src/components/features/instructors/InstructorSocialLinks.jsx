import { ExternalLink, Globe } from "lucide-react";

const LINKS = [
  { key: "website", label: "Website", icon: Globe },
  { key: "linkedin_url", label: "LinkedIn", icon: ExternalLink },
  { key: "x_url", label: "X", icon: ExternalLink },
  { key: "youtube_url", label: "YouTube", icon: ExternalLink },
];

// Outbound links the instructor chose to share. Only http(s) links are
// rendered (the API validates them, this is a second guard) and they open in
// a new tab without leaking the referrer.
//
// `tone` is the surface they sit on: "ink" on the page's dark band, "paper"
// anywhere on white.
export default function InstructorSocialLinks({ instructor, tone = "ink" }) {
  const links = LINKS.filter(
    ({ key }) => typeof instructor[key] === "string" && /^https?:\/\//i.test(instructor[key]),
  );
  if (links.length === 0) return null;

  const toneClass =
    tone === "ink"
      ? "border-cn-ink-line bg-white/5 text-cn-on-ink hover:border-cn-accent-soft hover:bg-white/10"
      : "border-cn-rule bg-white text-cn-ink shadow-cn-1 hover:border-cn-ink";

  return (
    <ul className="m-0 mt-2 flex list-none flex-wrap gap-2.5 p-0" aria-label="Links">
      {links.map(({ key, label, icon: Icon }) => (
        <li key={key}>
          <a
            href={instructor[key]}
            target="_blank"
            rel="noopener noreferrer"
            className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-cn-sm font-semibold no-underline transition-colors duration-150 ease-cn-out focus:outline-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cn-accent-soft ${toneClass}`}
          >
            <Icon className="h-3.5 w-3.5" aria-hidden="true" />
            {label}
          </a>
        </li>
      ))}
    </ul>
  );
}
