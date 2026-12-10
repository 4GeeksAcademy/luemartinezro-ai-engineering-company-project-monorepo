/**
 * Jest configuration for HealthCore Backoffice tests.
 * Uses ts-jest to compile TypeScript on the fly.
 */
const nextJest = require("next/jest");

const createJestConfig = nextJest({
  dir: ".",
});

/** @type {import('jest').Config} */
const config = {
  testEnvironment: "node",
  roots: ["<rootDir>/__tests__"],
  moduleNameMapper: {
    "^@/(.*)$": "<rootDir>/$1",
    "^@/src/(.*)$": "<rootDir>/../../src/$1",
  },
  transform: {
    "^.+\\.tsx?$": ["ts-jest", { tsconfig: "tsconfig.json" }],
  },
  testMatch: ["**/*.test.ts"],
};

module.exports = createJestConfig(config);