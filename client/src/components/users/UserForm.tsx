import Box from "@mui/material/Box";
import MenuItem from "@mui/material/MenuItem";
import { type FormEvent, useState } from "react";
import {
  DnaButton,
  DnaCheckbox,
  DnaFormField,
  DnaSection,
  DnaSelect,
  DnaTextField,
} from "../../design-system";
import type { Role, UserRow } from "../../lib/api";

type UserFormProps = {
  isSubmitting: boolean;
  managers: UserRow[];
  onSubmit: (payload: {
    email: string;
    full_name: string;
    role: Role;
    is_active: boolean;
    manager_id?: number | null;
  }) => void;
};

const ROLES: Role[] = ["employee", "manager", "hr", "admin"];

/**
 * Form for creating a new user.
 */
export function UserForm({ isSubmitting, onSubmit, managers }: UserFormProps) {
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<Role>("employee");
  const [isActive, setIsActive] = useState(true);
  const [managerId, setManagerId] = useState<number | "">("");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!email.trim() || !fullName.trim()) return;
    onSubmit({
      email: email.trim(),
      full_name: fullName.trim(),
      role,
      is_active: isActive,
      manager_id: managerId === "" ? null : managerId,
    });
    setEmail("");
    setFullName("");
    setRole("employee");
    setIsActive(true);
    setManagerId("");
  };

  return (
    <DnaSection title="Add user">
      <Box
        component="form"
        onSubmit={handleSubmit}
        data-testid="user-create-form"
        sx={{ display: "flex", flexWrap: "wrap", alignItems: "flex-end", gap: 2 }}
      >
        <DnaFormField label="Full name">
          <DnaTextField
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Full name"
            data-testid="user-create-name"
          />
        </DnaFormField>

        <DnaFormField label="Email">
          <DnaTextField
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="name@company.com"
            type="email"
            data-testid="user-create-email"
          />
        </DnaFormField>

        <DnaFormField label="Role">
          <DnaSelect
            value={role}
            onChange={(e) => setRole(e.target.value as Role)}
            data-testid="user-create-role"
          >
            {ROLES.map((roleOption) => (
              <MenuItem key={roleOption} value={roleOption}>
                {roleOption}
              </MenuItem>
            ))}
          </DnaSelect>
        </DnaFormField>

        <DnaFormField label="Manager">
          <DnaSelect
            value={managerId}
            onChange={(e) => setManagerId(e.target.value as number | "")}
            data-testid="user-create-manager"
            minWidth={200}
          >
            <MenuItem value="">No manager</MenuItem>
            {managers.map((manager) => (
              <MenuItem key={manager.id} value={manager.id}>
                {manager.full_name} ({manager.email})
              </MenuItem>
            ))}
          </DnaSelect>
        </DnaFormField>

        <DnaCheckbox
          label="Active"
          checked={isActive}
          onChange={(e) => setIsActive((e.target as HTMLInputElement).checked)}
          data-testid="user-create-active"
        />

        <DnaButton
          type="submit"
          size="small"
          disabled={isSubmitting}
          data-testid="user-create-submit"
        >
          {isSubmitting ? "Saving\u2026" : "Add user"}
        </DnaButton>
      </Box>
    </DnaSection>
  );
}
