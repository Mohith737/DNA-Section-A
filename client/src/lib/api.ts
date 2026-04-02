type HttpMethod = "GET" | "HEAD" | "POST" | "PUT" | "PATCH" | "DELETE";

const CSRF_STORAGE_KEY = "ts_csrf";
const CSRF_COOKIE_NAME = "ts_csrf";

const readCookie = (name: string): string | undefined => {
  if (typeof document === "undefined") return undefined;
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : undefined;
};

const readCsrfToken = (): string | undefined => {
  if (typeof window === "undefined") return undefined;
  const fromCookie = readCookie(CSRF_COOKIE_NAME);
  const stored = sessionStorage.getItem(CSRF_STORAGE_KEY);
  if (fromCookie) {
    if (stored !== fromCookie) {
      sessionStorage.setItem(CSRF_STORAGE_KEY, fromCookie);
    }
    return fromCookie;
  }
  if (stored) return stored;
  return undefined;
};

export const writeCsrfToken = (token: string) => {
  if (typeof window === "undefined") return;
  sessionStorage.setItem(CSRF_STORAGE_KEY, token);
};

export const clearCsrfToken = () => {
  if (typeof window === "undefined") return;
  sessionStorage.removeItem(CSRF_STORAGE_KEY);
};

const ensureCsrfToken = async (): Promise<string | undefined> => readCsrfToken();

export class ApiError extends Error {
  status: number;
  data: unknown;

  constructor(status: number, message: string, data: unknown) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

const isFormData = (value: unknown): value is FormData =>
  typeof FormData !== "undefined" && value instanceof FormData;

export async function api<T>(
  input: string,
  init: RequestInit = {},
  method: HttpMethod = "GET",
): Promise<T> {
  const headers = new Headers(init.headers);
  const body = init.body;
  const formDataBody = isFormData(body);

  if (method !== "GET" && method !== "HEAD") {
    const csrf = await ensureCsrfToken();
    if (csrf) {
      headers.set("X-CSRF-Token", csrf);
    }
    if (!formDataBody && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
  }

  const response = await fetch(input, {
    ...init,
    method,
    headers,
    credentials: "include",
  });

  if (!response.ok) {
    const contentType = response.headers.get("content-type") ?? "";
    if (contentType.includes("application/json")) {
      const payload = await response.json();
      throw new ApiError(
        response.status,
        response.statusText || "Request failed",
        payload,
      );
    }

    const text = await response.text();
    throw new ApiError(response.status, text || response.statusText, text);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export type User = {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  manager_id?: number | null;
};

export type Role = "employee" | "manager" | "hr" | "admin";

export type Client = {
  id: number;
  name: string;
  is_active: boolean;
};

export type Project = {
  id: number;
  client_id: number;
  name: string;
  is_billable: boolean;
  is_active: boolean;
};

export type Activity = {
  id: number;
  name: string;
  is_active: boolean;
};

export type TimesheetEntry = {
  id: number;
  user_id: number;
  project_id: number | null;
  activity_id: number | null;
  work_date: string;
  minutes: number;
  description?: string | null;
};

export type TimesheetWeek = {
  id: number;
  user_id: number;
  week_start: string;
  status: string;
};
export type BulkUploadRowFieldError = {
  field: string;
  message: string;
};

export type BulkUploadRowError = {
  row_number: number;
  row: Record<string, string>;
  errors: BulkUploadRowFieldError[];
};

export type BulkUploadValidationErrorPayload = {
  error: {
    code: "bulk_validation_failed";
    message: string;
  };
  file_errors: string[];
  rows: BulkUploadRowError[];
};

export type TimesheetBulkUploadSuccess = {
  created_count: number;
  entries: TimesheetEntry[];
};

export type Holiday = {
  id: number;
  name: string;
  date: string;
};

export type UserRow = {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  role: Role;
  manager_id?: number | null;
};

export type TimesheetApproval = {
  id: number;
  action: string;
  comment?: string | null;
  actor_id?: number | null;
  actor_name?: string | null;
  created_at: string;
  from_status: string;
  to_status: string;
};

export type TimesheetApprovalWeek = {
  id: number;
  user_id: number;
  user_name: string;
  user_email: string;
  week_start: string;
  status: string;
  decision: "pending" | "approved" | "rejected" | "draft" | string;
  approvals: TimesheetApproval[];
};

export type TimesheetSummary = {
  user_id: number;
  email: string;
  full_name: string;
  total_minutes: number;
  project_minutes: number;
  activity_minutes: number;
  entries_count: number;
  project_entries_count: number;
  activity_entries_count: number;
  weeks_submitted: number;
  weeks_approved: number;
};

export type PersonalReport = {
  scope: string;
  user_count: number;
  logged_minutes: number;
  billable_minutes: number;
  non_billable_minutes: number;
  expected_minutes: number;
  utilization_pct: number;
};

export type ProjectReport = {
  project_id: number;
  project_name: string;
  client_id: number;
  client_name: string;
  total_minutes: number;
  total_hours: number;
  billable_minutes: number;
  non_billable_minutes: number;
};

export type ClientReport = {
  client_id: number;
  client_name: string;
  total_minutes: number;
  total_hours: number;
  project_count: number;
};

export type TrendReport = {
  week_start: string;
  logged_minutes: number;
  billable_minutes: number;
  non_billable_minutes: number;
  expected_minutes: number;
  utilization_pct: number;
};

export type TeamOverviewReport = {
  user_id: number;
  full_name: string;
  email: string;
  logged_minutes: number;
  expected_minutes: number;
  utilization_pct: number;
  submitted_weeks: number;
  approved_weeks: number;
  missing_weeks: number;
  submission_status: string;
};

export type MissingTimesheetReport = {
  user_id: number;
  full_name: string;
  email: string;
  missing_count: number;
  missing_week_starts: string[];
};
