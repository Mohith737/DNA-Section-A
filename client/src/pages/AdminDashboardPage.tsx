import { AdminDashboardContainer } from "../containers/AdminDashboardContainer";
import { DnaPageHeader } from "../design-system";

export function AdminDashboardPage() {
  return (
    <>
      <DnaPageHeader title="Admin Dashboard" />
      <AdminDashboardContainer />
    </>
  );
}
