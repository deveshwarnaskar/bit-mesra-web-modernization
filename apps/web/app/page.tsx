import type { Metadata } from "next";
import { FixtureContentRepository } from "@/lib/content/fixtures";
import { getHomepageContent } from "@/lib/content/homepage";
import {
  HomeHero,
  AudienceShortcuts,
  AcademicDiscovery,
  LatestNotices,
  UpcomingEvents,
  CampusesSection,
  QuickDiscoveryStrip,
  PrototypeTrustNotice,
} from "@/components/home";

export const metadata: Metadata = {
  title: "Home | BIT Mesra Web Modernization Prototype",
  description:
    "Public website modernization prototype demonstrating structured institutional architecture using synthetic data.",
};

export default async function HomePage() {
  const repository = new FixtureContentRepository();
  const content = await getHomepageContent(repository);

  return (
    <div className="space-y-12">
      <HomeHero siteSettings={content.siteSettings} />
      <AudienceShortcuts />
      <AcademicDiscovery
        departments={content.departments}
        programs={content.programs}
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <LatestNotices notices={content.notices} />
        <UpcomingEvents events={content.events} />
      </div>
      <CampusesSection campuses={content.campuses} />
      <QuickDiscoveryStrip />
      <PrototypeTrustNotice />
    </div>
  );
}
