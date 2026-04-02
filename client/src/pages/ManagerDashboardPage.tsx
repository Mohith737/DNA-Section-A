import { ManagerDashboard } from "../components/manager/ManagerDashboard";
import { DnaPageHeader } from "../design-system";

export function ManagerDashboardPage() {
  return (
    <>
      <DnaPageHeader title="Manager" />
      <ManagerDashboard />
    </>
  );
}
