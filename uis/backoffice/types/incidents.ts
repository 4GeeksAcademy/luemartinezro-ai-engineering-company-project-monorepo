/** Incident types shared across the backoffice. */

export interface Incident {
  id: string;
  title: string;
  description: string;
  category: string;
  status: string;
  origin: string;
  branch: string;
  created_at: string;
  updated_at: string;
}

export interface SummaryData {
  by_status: Record<string, number>;
  by_category: Record<string, number>;
  by_origin: Record<string, number>;
  by_branch: Record<string, number>;
}

export const STATUS_CONFIG: Record<string, { label: string; badge: string }> = {
  open: { label: "Open", badge: "bg-amber-100 text-amber-800" },
  in_progress: { label: "In Progress", badge: "bg-blue-100 text-blue-800" },
  resolved: { label: "Resolved", badge: "bg-green-100 text-green-800" },
  discarded: { label: "Discarded", badge: "bg-gray-200 text-gray-600" },
};

export const CATEGORY_LABELS: Record<string, string> = {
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

export const ORIGIN_LABELS: Record<string, string> = {
  customer: "Customer",
  branch: "Branch",
  internal: "Internal",
};

export const BRANCH_DISPLAY: Record<string, string> = {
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

export const STATUS_OPTIONS = ["open", "in_progress", "resolved", "discarded"];
export const ORIGIN_OPTIONS = ["customer", "branch", "internal"];
export const BRANCH_OPTIONS = Object.entries(BRANCH_DISPLAY).map(([value, label]) => ({
  value,
  label,
}));

export const VALID_TRANSITIONS: Record<string, string[]> = {
  open: ["in_progress", "discarded"],
  in_progress: ["resolved", "discarded"],
};