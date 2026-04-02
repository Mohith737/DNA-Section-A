import { ManagerClientsContainer } from "../containers/ManagerClientsContainer";
import { DnaPageHeader } from "../design-system";

export function ManagerClientsPage() {
  return (
    <>
      <DnaPageHeader title="Clients" />
      <ManagerClientsContainer />
    </>
  );
}
