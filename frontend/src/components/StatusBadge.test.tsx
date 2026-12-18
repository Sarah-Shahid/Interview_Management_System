import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { StatusBadge } from "./StatusBadge";

describe("StatusBadge", () => {
  it("renders the status text for a known status", () => {
    render(<StatusBadge status="In Progress" />);
    expect(screen.getByText("In Progress")).toBeDefined();
  });

  it("falls back gracefully for an unknown status", () => {
    render(<StatusBadge status="Something Else" />);
    expect(screen.getByText("Something Else")).toBeDefined();
  });
});
