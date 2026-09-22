import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");

export const REQUIRED_ROUTES = [
  { path: "/", file: "app/page.tsx" },
  { path: "/about", file: "app/about/page.tsx" },
  { path: "/admissions", file: "app/admissions/page.tsx" },
  { path: "/academics", file: "app/academics/page.tsx" },
  { path: "/research", file: "app/research/page.tsx" },
  { path: "/campus-life", file: "app/campus-life/page.tsx" },
  { path: "/placements", file: "app/placements/page.tsx" },
  { path: "/notices", file: "app/notices/page.tsx" },
  { path: "/events", file: "app/events/page.tsx" },
  { path: "/campuses", file: "app/campuses/page.tsx" },
  { path: "/faculty", file: "app/faculty/page.tsx" },
  { path: "/search", file: "app/search/page.tsx" },
];

test("route shells - all required route files exist", () => {
  for (const route of REQUIRED_ROUTES) {
    const fullPath = path.join(webRoot, route.file);
    assert.ok(
      fs.existsSync(fullPath),
      `Expected route page file to exist: ${route.file} for path ${route.path}`
    );
  }
});

test("route shells - RouteShell component exists and is a server component", () => {
  const componentPath = path.join(webRoot, "components/RouteShell.tsx");
  assert.ok(fs.existsSync(componentPath), "components/RouteShell.tsx must exist");
  const content = fs.readFileSync(componentPath, "utf-8");
  assert.ok(
    !content.includes('"use client"') && !content.includes("'use client'"),
    "RouteShell must be a Server Component without 'use client'"
  );
  assert.ok(
    content.includes("export function RouteShell") || content.includes("export default"),
    "RouteShell must export component"
  );
});

test("route shells - all route pages export metadata and default function", () => {
  for (const route of REQUIRED_ROUTES) {
    if (route.path === "/") continue;
    const fullPath = path.join(webRoot, route.file);
    const content = fs.readFileSync(fullPath, "utf-8");
    assert.ok(
      content.includes("export const metadata"),
      `${route.file} must export explicit Next.js metadata`
    );
    assert.ok(
      content.includes("export default function"),
      `${route.file} must export default page component`
    );
    assert.ok(
      content.includes("RouteShell"),
      `${route.file} must use reusable RouteShell component`
    );
  }
});
