"use client";

import { type SummaryData } from "@/types/incidents";

const STATUS_CONFIG: Record<string, { label: string; badge: string }> = {
  open: { label: "Open", badge: "bg-amber-100 text-amber-800" },
  in_progress: { label: "In Progress", badge: "bg-blue-100 text-blue-800" },
  resolved: { label: "Resolved", badge: "bg-green-100 text-green-800" },
  discarded: { label: "Discarded", badge: "bg-gray-200 text-gray-600" },
};

const CATEGORY_LABELS: Record<string, string> = {
  clinical_equipment: "Clinical Equipment",
  it_system: "IT System",
  billing_error: "Billing Error",
  compliance_breach: "Compliance Breach",
  patient_experience: "Patient Experience",
  staff_issue: "Staff Issue",
  facility_issue: "Facility Issue",
  referral_issue: "Referral Issue",
  other: "Other",
};

const ORIGIN_LABELS: Record<string, string> = {
  customer: "Customer",
  branch: "Branch",
  internal: "Internal",
};

const BRANCH_DISPLAY: Record<string, string> = {
  central: "Central — Austin Main Clinic",
  austin_north: "Austin — North",
  dallas_uptown: "Dallas Uptown",
  houston_med_center: "Houston Medical Center",
  san_antonio_west: "San Antonio West",
  miami_brickell: "Miami Brickell",
  miami_doral: "Miami Doral",
  orlando_east: "Orlando East",
  tampa_bay: "Tampa Bay",
  atlanta_midtown: "Atlanta Midtown",
  savannah: "Savannah",
  london_city: "London City",
  london_west: "London West End",
  manchester_central: "Manchester Central",
};

interface IncidentSummaryPanelProps {
  summary: SummaryData;
}

export default function IncidentSummaryPanel({ summary }: IncidentSummaryPanelProps) {
  return (
    <section className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold text-[#0016a2]">📊 Summary</h2>
      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {/* By Status */}
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">
            By Status
          </p>
          <div className="mt-2 space-y-1">
            {Object.entries(summary.by_status).map(([key, count]) => (
              <div key={key} className="flex items-center justify-between text-sm">
                <span
                  className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                    STATUS_CONFIG[key]?.badge ?? "bg-gray-100 text-gray-700"
                  }`}
                >
                  {STATUS_CONFIG[key]?.label ?? key}
                </span>
                <span className="font-semibold text-gray-800">{count}</span>
              </div>
            ))}
          </div>
        </div>

        {/* By Category */}
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">
            By Category
          </p>
          <div className="mt-2 max-h-48 space-y-1 overflow-y-auto">
            {Object.entries(summary.by_category).map(([key, count]) => (
              <div key={key} className="flex items-center justify-between text-sm">
                <span className="text-gray-700">{CATEGORY_LABELS[key] ?? key}</span>
                <span className="font-semibold text-gray-800">{count}</span>
              </div>
            ))}
          </div>
        </div>

        {/* By Origin */}
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">
            By Origin
          </p>
          <div className="mt-2 space-y-1">
            {Object.entries(summary.by_origin).map(([key, count]) => (
              <div key={key} className="flex items-center justify-between text-sm">
                <span className="text-gray-700">{ORIGIN_LABELS[key] ?? key}</span>
                <span className="font-semibold text-gray-800">{count}</span>
              </div>
            ))}
          </div>
        </div>

        {/* By Branch (top 5) */}
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">
            By Branch (top)
          </p>
          <div className="mt-2 max-h-48 space-y-1 overflow-y-auto">
            {Object.entries(summary.by_branch)
              .sort(([, a], [, b]) => b - a)
              .slice(0, 5)
              .map(([key, count]) => (
                <div key={key} className="flex items-center justify-between text-sm">
                  <span className="text-gray-700">{BRANCH_DISPLAY[key] ?? key}</span>
                  <span className="font-semibold text-gray-800">{count}</span>
                </div>
              ))}
          </div>
        </div>
      </div>
    </section>
  );
}