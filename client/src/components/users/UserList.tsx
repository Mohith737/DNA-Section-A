import MenuItem from "@mui/material/MenuItem";
import Typography from "@mui/material/Typography";
import {
  DnaButton,
  DnaCheckbox,
  DnaSection,
  DnaSelect,
  DnaSkeleton,
  DnaTable,
  DnaTableCell,
  DnaTableRow,
  DnaTextField,
} from "../../design-system";
import type { Role, UserRow } from "../../lib/api";

type UserDraft = {
  full_name: string;
  email: string;
  role: Role;
  is_active: boolean;
  manager_id?: number | null;
};

type UserListProps = {
  users: UserRow[];
  managers: UserRow[];
  isLoading: boolean;
  drafts: Record<number, UserDraft>;
  isSaving: boolean;
  onDraftChange: (userId: number, draft: UserDraft) => void;
  onSave: (userId: number) => void;
};

const ROLES: Role[] = ["employee", "manager", "hr", "admin"];

const COLUMNS = [
  { key: "name", label: "Name" },
  { key: "email", label: "Email" },
  { key: "role", label: "Role", width: 160 },
  { key: "manager", label: "Manager", width: 220 },
  { key: "active", label: "Active", width: 120 },
  { key: "actions", label: "", width: 80, align: "right" as const },
];

/**
 * Renders the list of users with inline editing.
 */
export function UserList({
  users,
  managers,
  isLoading,
  drafts,
  isSaving,
  onDraftChange,
  onSave,
}: UserListProps) {
  return (
    <DnaSection title="Users">
      {isLoading ? (
        <>
          <DnaSkeleton height={40} sx={{ mb: 1 }} />
          <DnaSkeleton height={40} sx={{ mb: 1 }} />
          <DnaSkeleton height={40} />
        </>
      ) : users.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No users found.
        </Typography>
      ) : (
        <DnaTable columns={COLUMNS} data-testid="users-table">
          {users.map((user) => {
            const draft = drafts[user.id] ?? user;
            return (
              <DnaTableRow key={user.id} data-testid={`user-row-${user.id}`}>
                <DnaTableCell>
                  <DnaTextField
                    value={draft.full_name}
                    onChange={(e) =>
                      onDraftChange(user.id, {
                        ...draft,
                        full_name: e.target.value,
                      })
                    }
                    fullWidth
                    data-testid={`user-name-input-${user.id}`}
                  />
                </DnaTableCell>
                <DnaTableCell>
                  <DnaTextField
                    value={draft.email}
                    onChange={(e) =>
                      onDraftChange(user.id, {
                        ...draft,
                        email: e.target.value,
                      })
                    }
                    fullWidth
                    data-testid={`user-email-input-${user.id}`}
                  />
                </DnaTableCell>
                <DnaTableCell>
                  <DnaSelect
                    value={draft.role}
                    onChange={(e) =>
                      onDraftChange(user.id, {
                        ...draft,
                        role: e.target.value as Role,
                      })
                    }
                    minWidth={140}
                    data-testid={`user-role-select-${user.id}`}
                  >
                    {ROLES.map((role) => (
                      <MenuItem key={role} value={role}>
                        {role}
                      </MenuItem>
                    ))}
                  </DnaSelect>
                </DnaTableCell>
                <DnaTableCell>
                  <DnaSelect
                    value={draft.manager_id ?? ""}
                    onChange={(e) =>
                      onDraftChange(user.id, {
                        ...draft,
                        manager_id: e.target.value === "" ? null : Number(e.target.value),
                      })
                    }
                    minWidth={200}
                    data-testid={`user-manager-select-${user.id}`}
                  >
                    <MenuItem value="">No manager</MenuItem>
                    {managers
                      .filter((manager) => manager.id !== user.id)
                      .map((manager) => (
                        <MenuItem key={manager.id} value={manager.id}>
                          {manager.full_name} ({manager.email})
                        </MenuItem>
                      ))}
                  </DnaSelect>
                </DnaTableCell>
                <DnaTableCell>
                  <DnaCheckbox
                    label="Active"
                    checked={draft.is_active}
                    onChange={(e) =>
                      onDraftChange(user.id, {
                        ...draft,
                        is_active: (e.target as HTMLInputElement).checked,
                      })
                    }
                    data-testid={`user-active-toggle-${user.id}`}
                  />
                </DnaTableCell>
                <DnaTableCell align="right">
                  <DnaButton
                    size="small"
                    variant="outlined"
                    color="inherit"
                    onClick={() => onSave(user.id)}
                    disabled={isSaving}
                    data-testid={`user-save-${user.id}`}
                  >
                    Save
                  </DnaButton>
                </DnaTableCell>
              </DnaTableRow>
            );
          })}
        </DnaTable>
      )}
    </DnaSection>
  );
}
