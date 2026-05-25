import * as React from "react";
import { cn } from "@/lib/utils";

const Icon = React.forwardRef(
  ({
    icon, // Phosphor icon component (e.g., Globe, Users)
    size = 24, // default to main action size
    weight = "duotone", // default to duotone weight
    title,
    className,
    ...props
  }, ref) => {
    // Validate size: only allow 16 (micro) or 24 (main) per design system
    // In development, warn if other sizes are used
    if (process.env.NODE_ENV !== "production") {
      if (![16, 24].includes(size)) {
        console.warn(
          `[Icon] Size ${size} is not allowed. Use 16 for micro-copy or 24 for main actions.`
        );
      }
    }

    // Validate weight: only allow 'duotone' or 'light'
    if (process.env.NODE_ENV !== "production") {
      if (!["duotone", "light"].includes(weight)) {
        console.warn(
          `[Icon] Weight "${weight}" is not allowed. Use 'duotone' or 'light'.`
        );
      }
    }

    const Component = icon;

    return (
      <Component
        size={size}
        weight={weight}
        title={title}
        className={className}
        ref={ref}
        {...props}
      />
    );
  }
);

Icon.displayName = "Icon";

export { Icon };