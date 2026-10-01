import sanitizeHtml from "sanitize-html";

export interface SanitizedHtmlProps {
  readonly html: string;
  readonly className?: string;
}

const ALLOWED_TAGS = [
  "p",
  "br",
  "strong",
  "em",
  "b",
  "i",
  "u",
  "s",
  "a",
  "ul",
  "ol",
  "li",
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "blockquote",
  "pre",
  "code",
  "table",
  "thead",
  "tbody",
  "tfoot",
  "tr",
  "th",
  "td",
  "caption",
  "div",
  "span",
  "section",
  "article",
  "figure",
  "figcaption",
  "dl",
  "dt",
  "dd",
  "hr",
  "sup",
  "sub",
] as const;

/**
 * Centralized server-side sanitizer boundary for repository bodyHtml.
 *
 * WEB-012 is the first entity template that renders repository HTML. Keeping
 * dangerous HTML handling here prevents individual templates from inventing
 * their own sanitization rules. Inline styles, executable elements, event
 * handlers, iframes, and unreviewed URL schemes are deliberately discarded.
 */
export function sanitizeRepositoryHtml(html: string): string {
  if (!html.trim()) {
    return "";
  }

  return sanitizeHtml(html, {
    allowedTags: [...ALLOWED_TAGS],
    allowedAttributes: {
      a: ["href", "title", "target", "rel"],
      th: ["colspan", "rowspan", "scope"],
      td: ["colspan", "rowspan"],
    },
    allowedSchemes: ["http", "https", "mailto", "tel"],
    allowProtocolRelative: false,
    disallowedTagsMode: "discard",
    transformTags: {
      a: (tagName, attributes) => {
        const nextAttributes = { ...attributes };
        if (nextAttributes.target === "_blank") {
          nextAttributes.rel = "noopener noreferrer";
        }
        return { tagName, attribs: nextAttributes };
      },
    },
  });
}

export function SanitizedHtml({
  html,
  className = "",
}: SanitizedHtmlProps) {
  const sanitized = sanitizeRepositoryHtml(html);

  if (!sanitized) {
    return null;
  }

  return (
    <div
      className={`prose max-w-none text-[var(--color-text)] ${className}`.trim()}
      dangerouslySetInnerHTML={{ __html: sanitized }}
    />
  );
}

export default SanitizedHtml;
