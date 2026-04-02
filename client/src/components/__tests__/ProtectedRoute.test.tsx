import { render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "../ProtectedRoute";
import type { User } from "../../lib/api";

let mockUser: User | null = null;
let mockLoading = false;

vi.mock("../../lib/auth", () => ({
  useAuth: () => ({ data: mockUser, isLoading: mockLoading }),
}));

describe("ProtectedRoute", () => {
  it("renders access denied for unauthorized role", () => {
    mockUser = {
      id: 1,
      email: "employee@dna.example.com",
      full_name: "Employee",
      role: "employee",
    };
    mockLoading = false;

    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <Routes>
          <Route element={<ProtectedRoute roles={["admin"]} />}>
            <Route path="/admin" element={<div>Secret</div>} />
          </Route>
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText(/access denied/i)).toBeInTheDocument();
  });

  it("renders children for authorized role", () => {
    mockUser = {
      id: 2,
      email: "admin@dna.example.com",
      full_name: "Admin",
      role: "admin",
    };
    mockLoading = false;

    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <Routes>
          <Route element={<ProtectedRoute roles={["admin"]} />}>
            <Route path="/admin" element={<div>Secret</div>} />
          </Route>
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText("Secret")).toBeInTheDocument();
  });
});
