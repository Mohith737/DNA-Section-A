import Button, { type ButtonProps } from "@mui/material/Button";
import type { ElementType } from "react";

/**
 * DnaButton – primary action component.
 *
 * Defaults to `variant="contained"` and `color="secondary"` (dark slate)
 * matching the existing DNA brand. Override via standard MUI props.
 */
export function DnaButton<RootComponent extends ElementType = "button">(
  props: ButtonProps<RootComponent>,
) {
  return <Button variant="contained" color="secondary" {...props} />;
}
