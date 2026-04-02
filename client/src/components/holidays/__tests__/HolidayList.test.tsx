import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ThemeProvider } from "@mui/material/styles";
import { theme } from "../../../design-system/tokens";
import { HolidayList } from "../HolidayList";

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={theme}>{ui}</ThemeProvider>);
}

describe("HolidayList", () => {
  it("renders upcoming and past sections", () => {
    renderWithTheme(
      <HolidayList
        upcoming={[{ id: 1, name: "Upcoming Holiday", date: "2026-02-20" }]}
        past={[{ id: 2, name: "Past Holiday", date: "2026-01-01" }]}
      />,
    );

    expect(screen.getByText("Upcoming")).toBeInTheDocument();
    expect(screen.getByText("Past")).toBeInTheDocument();
    expect(screen.getByText("Upcoming Holiday")).toBeInTheDocument();
    expect(screen.getByText("Past Holiday")).toBeInTheDocument();
  });
});
