import { ManagerTeamContainer } from "../containers/ManagerTeamContainer";
import { DnaPageHeader } from "../design-system";

export function ManagerTeamPage() {
  return (
    <>
      <DnaPageHeader title="My Team" />
      <ManagerTeamContainer />
    </>
  );
}
