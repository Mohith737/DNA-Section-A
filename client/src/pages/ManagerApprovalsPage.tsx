import { ManagerApprovalsContainer } from "../containers/ManagerApprovalsContainer";
import { DnaPageHeader } from "../design-system";

export function ManagerApprovalsPage() {
  return (
    <>
      <DnaPageHeader title="Manager Approvals" />
      <ManagerApprovalsContainer />
    </>
  );
}
