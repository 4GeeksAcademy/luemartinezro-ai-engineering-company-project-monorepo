/**
 * Tests for validateClaim from @repo/shared-types.
 *
 * Rules tested:
 *  - claimAmount > 0
 *  - submissionDate not in the future
 *  - locationId must be in knownLocationIds
 *  - denialReason required when status === "denied"
 *  - patientId must match HC-XXXXXX
 */

import { validateClaim } from "../../../src/utils/validations";
import type { Claim } from "../../../src/types/models";

function makeClaim(overrides: Partial<Claim> = {}): Claim {
  return {
    claimId: "CLM-001",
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

describe("validateClaim", () => {
  const knownLocationIds = ["LOC-001", "LOC-002"];

  // ── Happy path ─────────────────────────────────────

  it("returns valid for a correct claim", () => {
    const claim = makeClaim();
    const result = validateClaim(claim, knownLocationIds);
    expect(result.valid).toBe(true);
    expect(result.errors).toHaveLength(0);
  });

  // ── claimAmount rules ──────────────────────────────

  it("rejects a claim with zero claimAmount", () => {
    const claim = makeClaim({ claimAmount: 0 });
    const result = validateClaim(claim, knownLocationIds);
    expect(result.valid).toBe(false);
    expect(result.errors).toContain("claimAmount must be greater than 0");
  });

  it("rejects a claim with negative claimAmount", () => {
    const claim = makeClaim({ claimAmount: -50 });
    const result = validateClaim(claim, knownLocationIds);
    expect(result.valid).toBe(false);
    expect(result.errors).toContain("claimAmount must be greater than 0");
  });

  // ── submissionDate rules ───────────────────────────

  it("rejects a claim with a future submissionDate", () => {
    const future = new Date();
    future.setFullYear(future.getFullYear() + 1);
    const claim = makeClaim({ submissionDate: future.toISOString() });
    const result = validateClaim(claim, knownLocationIds);
    expect(result.valid).toBe(false);
    expect(result.errors).toContain("submissionDate cannot be in the future");
  });

  // ── locationId rules ───────────────────────────────

  it("rejects a claim with an unknown locationId", () => {
    const claim = makeClaim({ locationId: "LOC-999" });
    const result = validateClaim(claim, knownLocationIds);
    expect(result.valid).toBe(false);
    expect(result.errors).toContain(
      'locationId "LOC-999" is not a known location'
    );
  });

  // ── denialReason rules ─────────────────────────────

  it("rejects a denied claim with missing denialReason", () => {
    const claim = makeClaim({ status: "denied", denialReason: undefined });
    const result = validateClaim(claim, knownLocationIds);
    expect(result.valid).toBe(false);
    expect(result.errors).toContain(
      "denialReason is required when status is denied"
    );
  });

  it("accepts a denied claim with a valid denialReason", () => {
    const claim = makeClaim({
      status: "denied",
      denialReason: "coding_error",
    });
    const result = validateClaim(claim, knownLocationIds);
    expect(result.valid).toBe(true);
  });

  // ── patientId rules ────────────────────────────────

  it("rejects a claim with malformed patientId", () => {
    const claim = makeClaim({ patientId: "ABC-123" });
    const result = validateClaim(claim, knownLocationIds);
    expect(result.valid).toBe(false);
    expect(result.errors).toContain(
      "patientId must match format HC-XXXXXX (e.g. HC-123456)"
    );
  });

  it("rejects a claim with lowercase prefix in patientId", () => {
    const claim = makeClaim({ patientId: "hc-123456" });
    const result = validateClaim(claim, knownLocationIds);
    expect(result.valid).toBe(false);
    expect(result.errors).toContain(
      "patientId must match format HC-XXXXXX (e.g. HC-123456)"
    );
  });
});