/**
 * Tests for calculateDenialRate from @repo/shared-types.
 *
 * rate = (denied / total) × 100, rounded to 2 decimals.
 * Throws on empty array.
 */

import { calculateDenialRate } from "../../../src/utils/transformations";
import type { Claim } from "../../../src/types/models";

function makeClaim(
  status: Claim["status"],
  overrides: Partial<Claim> = {}
): Claim {
  return {
    claimId: `CLM-${Math.random().toString(36).slice(2, 8)}`,
    patientId: "HC-123456",
    locationId: "LOC-001",
    serviceType: "primary_care",
    payerName: "BlueCross",
    payerId: "BC-001",
    submissionDate: "2024-06-01",
    claimAmount: 250.0,
    status,
    resubmitted: false,
    ...overrides,
  };
}

describe("calculateDenialRate", () => {
  // ── Happy path ─────────────────────────────────────

  it("returns 0 when no claims are denied", () => {
    const claims = [
      makeClaim("approved"),
      makeClaim("submitted"),
      makeClaim("pending"),
    ];
    expect(calculateDenialRate(claims)).toBe(0);
  });

  it("returns 50 when half of claims are denied", () => {
    const claims = [
      makeClaim("denied"),
      makeClaim("denied"),
      makeClaim("approved"),
      makeClaim("approved"),
    ];
    expect(calculateDenialRate(claims)).toBe(50);
  });

  it("returns 100 when all claims are denied", () => {
    const claims = [makeClaim("denied"), makeClaim("denied")];
    expect(calculateDenialRate(claims)).toBe(100);
  });

  // ── Edge cases ─────────────────────────────────────

  it("rounds to 2 decimal places", () => {
    // 1 denied out of 3 = 33.333... → 33.33
    const claims = [
      makeClaim("denied"),
      makeClaim("approved"),
      makeClaim("approved"),
    ];
    expect(calculateDenialRate(claims)).toBe(33.33);
  });

  // ── Failure modes ──────────────────────────────────

  it("throws on empty claims array", () => {
    expect(() => calculateDenialRate([])).toThrow(
      "Cannot calculate denial rate for an empty claims array"
    );
  });
});