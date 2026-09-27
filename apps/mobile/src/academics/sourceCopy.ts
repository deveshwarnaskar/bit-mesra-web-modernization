/**
 * Deterministic text-only presentation helper for HTML content.
 * Converts source bodyHtml into plain text without native HTML renderer dependencies or text summarizing.
 */
export function convertSourceHtmlToCopyText(html?: string): string {
  if (!html || typeof html !== "string") {
    return "";
  }

  let text = html;

  // Convert block boundaries to newlines or spaces before stripping tags
  text = text.replace(/<br\s*\/?>/gi, "\n");
  text = text.replace(
    /<\/(p|div|li|h[1-6]|tr|section|article|header|footer|table|blockquote|ul|ol)>/gi,
    "\n"
  );
  text = text.replace(
    /<(p|div|li|h[1-6]|tr|section|article|header|footer|table|blockquote|ul|ol)[^>]*>/gi,
    " "
  );

  // Strip remaining HTML tags
  text = text.replace(/<[^>]+>/g, "");

  // Decode common HTML entities
  text = text
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&nbsp;/g, " ")
    .replace(/&#(\d+);/g, (_, code) => String.fromCharCode(Number(code)))
    .replace(/&#x([0-9a-fA-F]+);/g, (_, hex) =>
      String.fromCharCode(parseInt(hex, 16))
    );

  // Normalize excessive whitespace without altering word sequence
  text = text.replace(/\r\n|\r/g, "\n");
  text = text.replace(/[ \t]+/g, " ");

  // Collapse 3+ consecutive newlines to 2 newlines
  text = text.replace(/\n{3,}/g, "\n\n");

  // Trim line endings and join
  const lines = text.split("\n").map((line) => line.trim());

  return lines.join("\n").replace(/\n{3,}/g, "\n\n").trim();
}
