import { StyleSheet, View } from "react-native";
import type { MobileContentRepository } from "../content/repository";
import { theme } from "../theme";
import { GenericPublicPage } from "./GenericPublicPage";
import {
  resolvePageDocuments,
  type GenericPublicPagePresentationModel,
} from "./publicInformationModel";

export interface GenericPublicPageStackProps {
  readonly pages: readonly GenericPublicPagePresentationModel[];
  readonly repository: MobileContentRepository;
}

export function GenericPublicPageStack({
  pages,
  repository,
}: GenericPublicPageStackProps) {
  return (
    <View style={styles.stack}>
      {pages.map((page) => (
        <GenericPublicPage
          key={page.id}
          page={page}
          documents={resolvePageDocuments(repository, page.documentIds)}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  stack: {
    gap: theme.spacing.xl,
  },
});
