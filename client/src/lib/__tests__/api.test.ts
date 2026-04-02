import { describe, it, expect, beforeEach, vi } from "vitest";
import { writeCsrfToken } from "../api";

describe("api() fetch wrapper", () => {
  beforeEach(() => {
    sessionStorage.clear();
    document.cookie = "ts_csrf=; Max-Age=0; path=/";
    vi.restoreAllMocks();
  });

  it("sends GET without CSRF header", async () => {
    const { api } = await import("../api");
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ data: "ok" }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await api("/api/v1/test");

    const [, options] = mockFetch.mock.calls[0];
    expect(options.method).toBe("GET");
    const headers = options.headers as Headers;
    expect(headers.has("X-CSRF-Token")).toBe(false);
  });

  it("sends POST with CSRF header when token is set", async () => {
    writeCsrfToken("my-csrf");
    // Re-import to pick up the new sessionStorage state
    const { api } = await import("../api");
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ id: 1 }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await api("/api/v1/test", { body: "{}" }, "POST");

    const [, options] = mockFetch.mock.calls[0];
    expect(options.method).toBe("POST");
    const headers = options.headers as Headers;
    expect(headers.get("X-CSRF-Token")).toBe("my-csrf");
    expect(headers.get("Content-Type")).toBe("application/json");
  });

  it("prefers csrf cookie over stale session storage token", async () => {
    writeCsrfToken("stale-csrf");
    document.cookie = "ts_csrf=fresh-cookie-token; path=/";
    const { api } = await import("../api");
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ id: 1 }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await api("/api/v1/test", { body: "{}" }, "POST");

    const [, options] = mockFetch.mock.calls[0];
    const headers = options.headers as Headers;
    expect(headers.get("X-CSRF-Token")).toBe("fresh-cookie-token");
    expect(sessionStorage.getItem("ts_csrf")).toBe("fresh-cookie-token");
  });

  it("throws on non-OK response", async () => {
    const { api } = await import("../api");
    const mockFetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 401,
      statusText: "Unauthorized",
      headers: { get: () => "text/plain" },
      text: () => Promise.resolve("Not authorized"),
    });
    vi.stubGlobal("fetch", mockFetch);

    await expect(api("/api/v1/test")).rejects.toThrow("Not authorized");
  });

  it("does not force json content-type for form-data", async () => {
    writeCsrfToken("my-csrf");
    const { api } = await import("../api");
    const formData = new FormData();
    formData.append("file", new Blob(["a,b"], { type: "text/csv" }), "rows.csv");
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ created_count: 0, entries: [] }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await api("/api/v1/timesheets/entries/bulk-upload", { body: formData }, "POST");

    const [, options] = mockFetch.mock.calls[0];
    const headers = options.headers as Headers;
    expect(headers.get("X-CSRF-Token")).toBe("my-csrf");
    expect(headers.has("Content-Type")).toBe(false);
  });

  it("throws ApiError with parsed json payload", async () => {
    const { api, ApiError } = await import("../api");
    const mockFetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 422,
      statusText: "Unprocessable Entity",
      headers: { get: () => "application/json" },
      json: () =>
        Promise.resolve({
          error: { code: "bulk_validation_failed", message: "CSV validation failed" },
          file_errors: [],
          rows: [],
        }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await expect(api("/api/v1/test")).rejects.toBeInstanceOf(ApiError);
  });
});
