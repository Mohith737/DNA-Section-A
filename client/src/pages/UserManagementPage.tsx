import { UserManagementContainer } from "../containers/UserManagementContainer";
import { DnaPageHeader } from "../design-system";

export function UserManagementPage() {
  return (
    <>
      <DnaPageHeader title="User Management" />
      <UserManagementContainer />
    </>
  );
}
