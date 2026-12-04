/**
 * What kind of file a name or a URL names, for the screens that have to show
 * one.
 *
 * The question these answer is never "what is this file" in the abstract —
 * it is **"can the browser render this, and with what"**, which is the only
 * thing a preview panel can act on. So the kinds are the viewers we have
 * (`pdf`, `docx`, `image`) plus `doc` and `other`, which are the two shapes
 * of "offer a download and say why".
 *
 * Read from the extension rather than a content type, because a content type
 * is only on the upload request: by the time anything renders a document we
 * hold a URL and the name it was uploaded under, and nothing else.
 */

const EXTENSION_KINDS = {
  pdf: "pdf",
  // Word's modern format is a zip of XML, which `mammoth` reads in the
  // browser; the legacy binary `.doc` is its own kind precisely because
  // nothing in a browser can.
  docx: "docx",
  doc: "doc",
  png: "image",
  jpg: "image",
  jpeg: "image",
  webp: "image",
  gif: "image",
};

/** The lower-cased extension, without its dot. `""` when there is none. */
export function fileExtension(nameOrUrl) {
  if (!nameOrUrl) return "";
  // The query string and fragment go first: a media URL may carry a signature
  // or a cache-buster, and `certificate.pdf?v=2` has no extension otherwise.
  const path = String(nameOrUrl).split(/[?#]/)[0];
  const base = path.split("/").pop() || "";
  const dot = base.lastIndexOf(".");
  return dot <= 0 ? "" : base.slice(dot + 1).toLowerCase();
}

/** One of `pdf` / `docx` / `doc` / `image` / `other`. */
export function fileKind(nameOrUrl) {
  return EXTENSION_KINDS[fileExtension(nameOrUrl)] || "other";
}

const KIND_LABELS = {
  pdf: "PDF",
  docx: "Word document",
  doc: "Word document",
  image: "Image",
  other: "File",
};

/**
 * What to call the file in a chip beside its name. Falls back to the
 * extension in capitals for anything unrecognised, which says more than
 * "File" does.
 */
export function fileKindLabel(nameOrUrl) {
  const kind = fileKind(nameOrUrl);
  if (kind !== "other") return KIND_LABELS[kind];
  const extension = fileExtension(nameOrUrl);
  return extension ? extension.toUpperCase() : KIND_LABELS.other;
}

/** `527 KB`, `1.4 MB`. Null for an unknown or zero size. */
export function formatFileSize(bytes) {
  if (!bytes) return null;
  const megabytes = bytes / (1024 * 1024);
  return megabytes >= 1
    ? `${megabytes.toFixed(1)} MB`
    : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}
