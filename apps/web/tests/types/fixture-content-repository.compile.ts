import type { ContentRepository } from "@/lib/content";
import { FixtureContentRepository } from "@/lib/content/fixtures";

/**
 * Compile-only test verifying that FixtureContentRepository structurally
 * and strictly satisfies the ContentRepository interface.
 */
const repository: ContentRepository = new FixtureContentRepository();
void repository;
