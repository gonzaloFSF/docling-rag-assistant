/**
 * Utility functions for parsing message templates with image placeholders
 */

/**
 * Checks if an image exists for a given placeholder key
 *
 * @param {string} imageKey - Image key (e.g., "image_1")
 * @param {Object} images - Dictionary of image keys to base64 strings
 * @returns {boolean} True if image exists
 */
const _hasImage = (imageKey, images) => {
  return images && images[imageKey] !== undefined;
};

/**
 * Removes image placeholders from text that don't have corresponding images
 *
 * @param {string} text - Text that may contain placeholders
 * @param {Object} images - Dictionary of image keys to base64 strings
 * @returns {string} Text with invalid placeholders removed
 */
const _removeInvalidPlaceholders = (text, images) => {
  return text.replace(/\{image_\w+\}/g, (match) => {
    const imageKey = match.slice(1, -1);
    return _hasImage(imageKey, images) ? match : "";
  });
};

/**
 * Removes malformed markdown image/link fragments that frequently appear
 * when the model emits an unfinished construct like: ![Alt](
 *
 * @param {string} text - Candidate markdown text
 * @returns {string} Text without broken markdown fragments
 */
export const sanitizeBrokenMarkdown = (text) => {
  if (!text) return text;

  const sanitizedLines = text
    .split("\n")
    .map((line) => {
      let rewritten = line;

      // Remove any markdown image/link start that does not close on the same line.
      // Examples:
      //   ![Pinout Diagram](
      //   [Some Link](
      rewritten = rewritten.replace(/!\[[^\]]*\]\([^)]*$/g, "");
      rewritten = rewritten.replace(/\[[^\]]*\]\([^)]*$/g, "");

      // Remove lone orphan closing parenthesis lines emitted by malformed markdown.
      if (/^\s*\)\s*$/.test(rewritten)) {
        return "";
      }

      return rewritten;
    })
    .join("\n");

  return sanitizedLines
    .replace(/^\s*[-*+]\s*$/gm, "")
    .replace(/^\s*\d+\.\s*$/gm, "")
    .replace(/\n{3,}/g, "\n\n")
    .trimEnd();
};

/**
 * Parses a template string and extracts text segments and image placeholders
 * Removes placeholders that don't have corresponding images
 *
 * @param {string} template - Template string with {image_N} placeholders
 * @param {Object} images - Dictionary of image keys to base64 strings
 * @returns {Array} Array of objects with type 'text' or 'image' and content
 */
export const parseMessageTemplate = (template, images) => {
  const sanitizedTemplate = sanitizeBrokenMarkdown(template);
  const parts = [];
  const imagePattern = /\{image_\w+\}/g;
  let lastIndex = 0;
  let match;

  while ((match = imagePattern.exec(sanitizedTemplate)) !== null) {
    if (match.index > lastIndex) {
      const textContent = sanitizedTemplate.substring(lastIndex, match.index);
      const cleanedText = sanitizeBrokenMarkdown(
        _removeInvalidPlaceholders(textContent, images)
      );
      if (cleanedText.trim()) {
        parts.push({ type: "text", content: cleanedText });
      }
    }

    const imageKey = match[0].slice(1, -1);
    if (_hasImage(imageKey, images)) {
      parts.push({ type: "image", content: images[imageKey], key: imageKey });
    }

    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < sanitizedTemplate.length) {
    const remainingText = sanitizedTemplate.substring(lastIndex);
    const cleanedText = sanitizeBrokenMarkdown(
      _removeInvalidPlaceholders(remainingText, images)
    );
    if (cleanedText.trim()) {
      parts.push({ type: "text", content: cleanedText });
    }
  }

  if (parts.length === 0) {
    const cleanedTemplate = sanitizeBrokenMarkdown(
      _removeInvalidPlaceholders(sanitizedTemplate, images)
    );
    parts.push({ type: "text", content: cleanedTemplate || sanitizedTemplate });
  }

  return parts;
};
