import { gunzipSync, strFromU8 } from "fflate";
import { ContentRepositoryContractError } from "./repository";

function base64Value(code: number): number {
  if (code >= 65 && code <= 90) return code - 65;
  if (code >= 97 && code <= 122) return code - 97 + 26;
  if (code >= 48 && code <= 57) return code - 48 + 52;
  if (code === 43) return 62;
  if (code === 47) return 63;
  return -1;
}

export function decodeBase64ToBytes(value: string): Uint8Array {
  if (!value || value.length % 4 !== 0) {
    throw new ContentRepositoryContractError(
      "Compressed snapshot payload has invalid base64 length"
    );
  }

  let padding = 0;
  if (value.endsWith("==")) padding = 2;
  else if (value.endsWith("=")) padding = 1;

  const outputLength = (value.length / 4) * 3 - padding;
  const output = new Uint8Array(outputLength);
  let outputIndex = 0;

  for (let index = 0; index < value.length; index += 4) {
    const isLast = index + 4 === value.length;
    const a = base64Value(value.charCodeAt(index));
    const b = base64Value(value.charCodeAt(index + 1));
    const cChar = value[index + 2];
    const dChar = value[index + 3];
    const c = cChar === "=" ? 0 : base64Value(value.charCodeAt(index + 2));
    const d = dChar === "=" ? 0 : base64Value(value.charCodeAt(index + 3));

    if (
      a < 0 ||
      b < 0 ||
      c < 0 ||
      d < 0 ||
      (!isLast && (cChar === "=" || dChar === "=")) ||
      (cChar === "=" && dChar !== "=")
    ) {
      throw new ContentRepositoryContractError(
        "Compressed snapshot payload contains invalid base64"
      );
    }

    if (outputIndex < outputLength) {
      output[outputIndex++] = (a << 2) | (b >> 4);
    }
    if (outputIndex < outputLength) {
      output[outputIndex++] = ((b & 15) << 4) | (c >> 2);
    }
    if (outputIndex < outputLength) {
      output[outputIndex++] = ((c & 3) << 6) | d;
    }
  }

  return output;
}

export function parseCompressedJsonArray(
  payload: string,
  label: string
): readonly unknown[] {
  let jsonText: string;
  try {
    jsonText = strFromU8(gunzipSync(decodeBase64ToBytes(payload)));
  } catch (error) {
    if (error instanceof ContentRepositoryContractError) throw error;
    throw new ContentRepositoryContractError(
      `Unable to decompress ${label}: ${String(error)}`
    );
  }

  let parsed: unknown;
  try {
    parsed = JSON.parse(jsonText) as unknown;
  } catch (error) {
    throw new ContentRepositoryContractError(
      `Unable to parse ${label}: ${String(error)}`
    );
  }

  if (!Array.isArray(parsed)) {
    throw new ContentRepositoryContractError(
      `Compressed ${label} must decode to an array`
    );
  }

  return parsed;
}

