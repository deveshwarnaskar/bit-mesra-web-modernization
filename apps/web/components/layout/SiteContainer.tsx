import type { ElementType, ReactNode } from "react";

export type ContainerVariant = "standard" | "narrow" | "wide";

export interface SiteContainerProps {
  children: ReactNode;
  variant?: ContainerVariant;
  className?: string;
  as?: ElementType;
}

const variantWidthMap: Record<ContainerVariant, string> = {
  narrow: "max-w-[var(--container-narrow)]",
  standard: "max-w-[var(--container-standard)]",
  wide: "max-w-[var(--container-wide)]",
};

export function SiteContainer({
  children,
  variant = "standard",
  className = "",
  as: Component = "div",
}: SiteContainerProps) {
  const widthClass = variantWidthMap[variant] ?? variantWidthMap.standard;

  return (
    <Component
      className={`w-full mx-auto px-4 sm:px-6 lg:px-8 ${widthClass} ${className}`.trim()}
    >
      {children}
    </Component>
  );
}

export default SiteContainer;
