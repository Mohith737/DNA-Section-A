import Box from "@mui/material/Box";
import { useState } from "react";
import { useCreateUser, useUpdateUser, useUsers } from "../data";
import { UserForm, UserList } from "../components/users";
import { DnaAlert } from "../design-system";
import type { Role } from "../lib/api";

export function UserManagementContainer() {
  const usersQuery = useUsers(true);
  const createUser = useCreateUser();
  const updateUser = useUpdateUser();
  const [drafts, setDrafts] = useState<
    Record<
      number,
      { full_name: string; email: string; role: Role; is_active: boolean; manager_id?: number | null }
    >
  >({});

  const managerOptions = (usersQuery.data ?? []).filter((user) =>
    ["manager", "admin"].includes(user.role),
  );

  return (
    <Box sx={{ display: "flex", flexDirection: "column", gap: 3 }}>
      <UserForm
        isSubmitting={createUser.isPending}
        managers={managerOptions}
        onSubmit={(payload) => createUser.mutate(payload)}
      />
      {usersQuery.isError ? (
        <DnaAlert severity="error" sx={{ mb: 2 }}>
          Unable to load users.
        </DnaAlert>
      ) : null}
      <UserList
        users={usersQuery.data ?? []}
        managers={managerOptions}
        isLoading={usersQuery.isLoading}
        drafts={drafts}
        isSaving={updateUser.isPending}
        onDraftChange={(id, draft) =>
          setDrafts((prev) => ({ ...prev, [id]: draft }))
        }
        onSave={(id) => {
          const draft = drafts[id];
          if (!draft) return;
          updateUser.mutate({ id, ...draft, manager_id: draft.manager_id ?? null });
        }}
      />
    </Box>
  );
}
