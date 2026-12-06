/**
 * Tests for findClaimById from @repo/shared-types.
 *
 * Linear search: returns the claim if found, null otherwise.
 */

import { findClaimById } from "../../../src/utils/search";
import type { Claim } from "../../../src/types/models";

function makeClaim(claimId: string, overrides: Partial<Claim> = {}): Claim {
  return {
    claimId,
    patientId: "HC-123456",
    locationId: "LOC-001",
    serviceType: "primary_care",
    payerName: "BlueCross",
    payerId: "BC-001",
    submissionDate: "2024-06-01",
    claimAmount: 250.0,
    status: "submitted",
    resubmitted: false,
    ...overrides,
  };
}

describe("findClaimById", () => {
  const claims = [
    makeClaim("CLM-001"),
    makeClaim("CLM-002", { claimAmount: 500 }),
    makeClaim("CLM-003", { status: "denied", denialReason: "coding_error" }),
  ];

  // ── Happy path ─────────────────────────────────────

  it("finds a claim that exists", () => {
    const result = findClaimById(claims, "CLM-002");
    expect(result).not.toBeNull();
    expect(result!.claimId).toBe("CLM-002");
    expect(result!.claimAmount).toBe(500);
  });

  it("finds claim at the beginning of the array", () => {
    const result = findClaimById(claims, "CLM-001");
    expect(result).not.toBeNull();
    expect(result!.claimId).toBe("CLM-001");
  });

  it("finds claim at the end of the array", () => {
    const result = findClaimById(claims, "CLM-003");
    expect(result).not.toBeNull();
    expect(result!.claimId).toBe("CLM-003");
  });

  // ── Edge cases ─────────────────────────────────────

  it("returns null when claimId does not exist", () => {
    const result = findClaimById(claims, "CLM-999");
    expect(result).toBeNull();
  });

  it("returns null for an empty array", () => {
    const result = findClaimById([], "CLM-001");
    expect(result).toBeNull();
  });

  it("is case-sensitive", () => {
    const result = findClaimById(claims, "clm-001");
    expect(result).toBeNull();
  });

  // ── Failure mode ──────────────────────────────────

  it("handles duplicate claimIds (returns first match)", () => {
    const dupes = [makeClaim("CLM-001"), makeClaim("CLM-001", { claimAmount: 999 })];
    const result = findClaimById(dupes, "CLM-001");
    expect(result).not.toBeNull();
    expect(result!.claimAmount).toBe(250); // first match's amount
  });
});