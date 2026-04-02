import { DnaPageHeader } from "../design-system";
import { HolidaysContainer } from "../containers/HolidaysContainer";

/**
 * HolidaysPage – thin route handler.
 */
export function HolidaysPage() {
  return (
    <>
      <DnaPageHeader
        title="Holidays"
        subtitle="Company holidays for the year"
      />
      <HolidaysContainer />
    </>
  );
}
