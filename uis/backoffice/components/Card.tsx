"use client";

/**
 * Card — Reusable card container with HealthCore styling.
 *
 * The `rounded-2xl border border-gray-200 bg-white p-5 shadow-sm` pattern
 * appears in 7+ backoffice pages. This component centralises the styling
 * and provides consistent spacing and theming.
 */

import type { ReactNode } from "react";

interface CardProps {
  children: ReactNode;
  className?: string;
  /** When true, removes padding for custom content layouts */
  noPadding?: boolean;
  /** Semantic HTML element to render. Defaults to "section" */
  as?: "section" | "article" | "div";
}

export function Card({ children, className = "", noPadding = false, as: Tag = "section" }: CardProps) {
  return (
    <Tag
      className={`rounded-2xl border border-gray-200 bg-white shadow-sm ${
        noPadding ? "" : "p-5"
      } ${className}`}
    >
      {children}
    </Tag>
  );
}

/**
 * CardHeader — Optional header area within a Card.
 */
export function CardHeader({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`mb-4 ${className}`}>
      {children}
    </div>
  );
}

/**
 * CardTitle — Standardised title within a Card.
 */
export function CardTitle({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <h2 className={`text-sm font-semibold text-gray-700 ${className}`}>
      {children}
    </h2>
  );
}
