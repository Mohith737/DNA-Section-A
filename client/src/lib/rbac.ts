import type { Role, User } from "./api";

const hasRole = (user: User | null | undefined, roles: Role[]): boolean => {
  if (!user) return false;
  return roles.includes(user.role);
};

export const canManageClientsProjects = (user: User | null | undefined): boolean =>
  hasRole(user, ["admin"]);

export const canManageUsers = (user: User | null | undefined): boolean =>
  hasRole(user, ["admin"]);

export const canManageHolidays = (user: User | null | undefined): boolean =>
  hasRole(user, ["admin"]);

export const canApproveTimesheets = (user: User | null | undefined): boolean =>
  hasRole(user, ["manager", "hr", "admin"]);

export const canViewReports = (user: User | null | undefined): boolean =>
  hasRole(user, ["employee", "manager", "hr", "admin"]);

export const canViewApprovals = canApproveTimesheets;

export const canViewManagerNav = (user: User | null | undefined): boolean =>
  hasRole(user, ["manager", "admin"]);

export const canViewHrNav = (user: User | null | undefined): boolean =>
  hasRole(user, ["hr", "admin"]);

export const canViewAdminNav = (user: User | null | undefined): boolean =>
  hasRole(user, ["admin"]);

export const hasAnyRole = hasRole;

export type { Role };
