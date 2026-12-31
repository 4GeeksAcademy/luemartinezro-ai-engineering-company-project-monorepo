"use client";

import { useCallback, useMemo, useState, useEffect, lazy, Suspense } from "react";
import { getApiBase } from "@/lib/api";
import { authFetch } from "@/lib/authFetch";
import Link from "next/link";
import {
  type Incident,
  type SummaryData,
  STATUS_CONFIG,
  CATEGORY_LABELS,
  ORIGIN_LABELS,
  BRANCH_DISPLAY,
  STATUS_OPTIONS,
  ORIGIN_OPTIONS,
  BRANCH_OPTIONS,
  VALID_TRANSITIONS,
} from "@/types/incidents";

// ── Lazy-loaded components ─────────────────────────────────────────────────

const IncidentSummaryPanel = lazy(() => import("@/components/IncidentSummaryPanel"));

// ── Loading skeleton for summary panel ─────────────────────────────────────

function SummarySkeleton() {
  return (
    <section className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold text-[#0016a2]">📊 Summary</h2>
      <div className="mt-4 flex items-center gap-3">
        <div className="h-5 w-5 animate-spin rounded-full border-2 border-[#75d4ff] border-t-[#0069ff]" />
        <span className="text-sm text-gray-400">Loading summary…</span>
      </div>
    </section>
  );
}

// ── Types ──────────────────────────────────────────────────────────────────

type ListState = "loading" | "ready" | "error";
type SummaryState = "loading" | "ready" | "error";

// ── Component ──────────────────────────────────────────────────────────────

export default function IncidentsPage() {
  // ── List state ──
  const [listState, setListState] = useState<ListState>("loading");
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [listError, setListError] = useState("");
  const [statusUpdating, setStatusUpdating] = useState<Record<string, boolean>>({});

  // ── Summary state ──
  const [summaryState, setSummaryState] = useState<SummaryState>("loading");
  const [summary, setSummary] = useState<SummaryData | null>(null);
  const [summaryError, setSummaryError] = useState("");

  // ── Filter state ──
  const [filterStatus, setFilterStatus] = useState("");
  const [filterOrigin, setFilterOrigin] = useState("");
  const [filterBranch, setFilterBranch] = useState("");
  const [filterCategory, setFilterCategory] = useState("");

  // ── Memoized derived data ──
  // The sorted top branches from summary data — recalculated only when
  // summary changes, not on every render (e.g. when filters are toggled).
  const sortedTopBranches = useMemo(() => {
    if (!summary) return [];
    return Object.entries(summary.by_branch)
      .sort(([, a], [, b]) => b - a)
      .slice(0, 5);
  }, [summary]);

  // The unique category labels used in the incident list — derived from
  // the live incidents array, not recomputed on unrelated state changes.
  const availableCategories = useMemo(() => {
    return [...new Set(incidents.map((i) => i.category))].sort();
  }, [incidents]);

  // ── Fetch incidents ──────────────────────────────────────────────────────

  const fetchIncidents = useCallback(async () => {
    setListState("loading");
    setListError("");

    try {
      const params = new URLSearchParams();
      if (filterStatus) params.set("status", filterStatus);
      if (filterOrigin) params.set("origin", filterOrigin);
      if (filterBranch) params.set("branch", filterBranch);
      if (filterCategory) params.set("category", filterCategory);
      const qs = params.toString();

      const res = await fetch(`${getApiBase()}/api/incidents${qs ? `?${qs}` : ""}`);
      if (!res.ok) throw new Error("Failed to fetch incidents");

      const data: Incident[] = await res.json();
      setIncidents(data);
      setListState("ready");
    } catch {
      setListError("Could not load incidents. Check your connection and try again.");
      setListState("error");
    }
  }, [filterStatus, filterOrigin, filterBranch, filterCategory]);

  // ── Fetch summary (from incident manager, NOT the CSV analyzer) ─────────

  const fetchSummary = useCallback(async () => {
    setSummaryState("loading");
    setSummaryError("");

    try {
      const res = await authFetch<SummaryData>(`${getApiBase()}/api/incidents/summary`);
      setSummary(res);
      setSummaryState("ready");
    } catch {
      setSummaryError("Could not load summary.");
      setSummaryState("error");
    }
  }, []);

  // ── Initial load ──

  useEffect(() => {
    fetchIncidents();
    fetchSummary();
  }, [fetchIncidents, fetchSummary]);

  // ── Retry ──

  const handleRetryList = useCallback(() => fetchIncidents(), [fetchIncidents]);
  const handleRetrySummary = useCallback(() => fetchSummary(), [fetchSummary]);

  // ── Status update ──

  const handleStatusUpdate = useCallback(
    async (incidentId: string, newStatus: string) => {
      setStatusUpdating((prev) => ({ ...prev, [incidentId]: true }));
      try {
        await authFetch(`/api/incidents/${incidentId}/status`, {
          method: "PATCH",
          body: JSON.stringify({ status: newStatus }),
        });
        // Refresh both list and summary so all data is up-to-date
        await fetchIncidents();
        await fetchSummary();
      } catch {
        // Revert optimistic update by re-fetching
        await fetchIncidents();
      } finally {
        setStatusUpdating((prev) => ({ ...prev, [incidentId]: false }));
      }
    },
    [fetchIncidents, fetchSummary],
  );

  // ── Render ───────────────────────────────────────────────────────────────

  return (
    <div className="space-y-8">
      {/* ── Header ── */}
      <section className="rounded-2xl border border-blue-200 bg-gradient-to-br from-[#d6f6ff] via-white to-[#75d4ff] p-6 sm:p-8">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#0069ff]">
              HealthCore Digital &mdash; Incident Manager
            </p>
            <h1 className="mt-3 text-2xl font-semibold tracking-tight text-[#0016a2]">
              Incidents
            </h1>
            <p className="mt-2 text-sm text-gray-600">
              Track and manage all reported incidents across the HealthCore network.
            </p>
          </div>
          <Link
            href="/incidents/new"
            className="flex items-center gap-2 rounded-xl bg-[#0069ff] px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#0031c4]"
          >
            + New Incident
          </Link>
        </div>
      </section>

      {/* ── Summary Panel (lazy-loaded) ── */}
      <Suspense fallback={<SummarySkeleton />}>
        {summaryState === "loading" && <SummarySkeleton />}

        {summaryState === "error" && (
          <section className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
            <h2 className="text-sm font-semibold text-[#0016a2]">📊 Summary</h2>
            <div className="mt-4 flex items-center gap-3">
              <span className="text-sm text-red-600">{summaryError || "Failed to load summary"}</span>
              <button
                onClick={handleRetrySummary}
                className="rounded-lg bg-gray-100 px-3 py-1 text-xs font-medium text-gray-700 transition hover:bg-gray-200"
              >
                Retry
              </button>
            </div>
          </section>
        )}

        {summaryState === "ready" && summary && (
          <IncidentSummaryPanel summary={summary} />
        )}
      </Suspense>

      {/* ── Filters ── */}
      <section className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-end gap-4">
          {/* Status filter */}
          <div className="min-w-[160px]">
            <label
              htmlFor="filter-status"
              className="block text-xs font-medium text-gray-500"
            >
              Status
            </label>
            <select
              id="filter-status"
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#0069ff]"
            >
              <option value="">All statuses</option>
              {STATUS_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {STATUS_CONFIG[s]?.label ?? s}
                </option>
              ))}
            </select>
          </div>

          {/* Origin filter */}
          <div className="min-w-[160px]">
            <label
              htmlFor="filter-origin"
              className="block text-xs font-medium text-gray-500"
            >
              Origin
            </label>
            <select
              id="filter-origin"
              value={filterOrigin}
              onChange={(e) => setFilterOrigin(e.target.value)}
              className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#0069ff]"
            >
              <option value="">All origins</option>
              {ORIGIN_OPTIONS.map((o) => (
                <option key={o} value={o}>
                  {ORIGIN_LABELS[o] ?? o}
                </option>
              ))}
            </select>
          </div>

          {/* Branch filter */}
          <div className="min-w-[200px]">
            <label
              htmlFor="filter-branch"
              className="block text-xs font-medium text-gray-500"
            >
              Branch
            </label>
            <select
              id="filter-branch"
              value={filterBranch}
              onChange={(e) => setFilterBranch(e.target.value)}
              className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#0069ff]"
            >
              <option value="">All branches</option>
              {BRANCH_OPTIONS.map((b) => (
                <option key={b.value} value={b.value}>
                  {b.label}
                </option>
              ))}
            </select>
          </div>

          {/* Apply filters button */}
          <button
            onClick={fetchIncidents}
            className="rounded-lg bg-[#0069ff] px-4 py-2 text-sm font-medium text-white transition hover:bg-[#0031c4]"
          >
            Apply Filters
          </button>
        </div>
      </section>

      {/* ── Incident List ── */}
      <section className="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-semibold text-[#0016a2]">
          📋 Incident List
          {availableCategories.length > 0 && (
            <span className="ml-2 text-xs font-normal text-gray-400">
              ({availableCategories.length} categories)
            </span>
          )}
        </h2>

        {/* Loading */}
        {listState === "loading" && (
          <div className="mt-6 flex items-center justify-center py-12">
            <div className="flex flex-col items-center gap-3">
              <div className="h-8 w-8 animate-spin rounded-full border-3 border-[#75d4ff] border-t-[#0069ff]" />
              <p className="text-sm text-gray-400">Loading incidents…</p>
            </div>
          </div>
        )}

        {/* Error */}
        {listState === "error" && (
          <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-5">
            <div className="flex items-center gap-3">
              <span className="text-xl">❌</span>
              <div>
                <p className="text-sm font-semibold text-red-800">
                  Failed to load incidents
                </p>
                <p className="text-sm text-red-700">{listError}</p>
              </div>
            </div>
            <button
              onClick={handleRetryList}
              className="mt-3 rounded-lg bg-red-100 px-4 py-2 text-sm font-medium text-red-800 hover:bg-red-200"
            >
              Retry
            </button>
          </div>
        )}

        {/* Empty state */}
        {listState === "ready" && incidents.length === 0 && (
          <div className="mt-6 flex flex-col items-center gap-3 py-12">
            <p className="text-4xl">📭</p>
            <p className="text-sm text-gray-500">No incidents found.</p>
            <Link
              href="/incidents/new"
              className="text-sm font-medium text-[#0069ff] hover:text-[#0031c4]"
            >
              Report the first incident
            </Link>
          </div>
        )}

        {/* Table */}
        {listState === "ready" && incidents.length > 0 && (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-xs font-semibold uppercase tracking-wider text-gray-500">
                  <th className="py-3 pr-4">ID</th>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Origin</th>
                  <th className="px-4 py-3">Branch</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="pl-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {incidents.map((inc) => (
                  <tr key={inc.id} className="hover:bg-gray-50">
                    <td className="py-3 pr-4 font-mono text-xs text-gray-400">
                      {inc.id}
                    </td>
                    <td className="max-w-[200px] px-4 py-3">
                      <p className="truncate font-medium text-gray-900">
                        {inc.title}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs text-gray-700">
                        {CATEGORY_LABELS[inc.category] ?? inc.category}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-600">
                      {ORIGIN_LABELS[inc.origin] ?? inc.origin}
                    </td>
                    <td className="max-w-[160px] px-4 py-3">
                      <p className="truncate text-xs text-gray-600" title={BRANCH_DISPLAY[inc.branch] ?? inc.branch}>
                        {BRANCH_DISPLAY[inc.branch] ?? inc.branch}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                          STATUS_CONFIG[inc.status]?.badge ??
                          "bg-gray-100 text-gray-700"
                        }`}
                      >
                        {STATUS_CONFIG[inc.status]?.label ?? inc.status}
                      </span>
                    </td>
                    <td className="pl-4 py-3">
                      <div className="flex items-center gap-2">
                        <select
                          value={inc.status}
                          onChange={(e) =>
                            handleStatusUpdate(inc.id, e.target.value)
                          }
                          disabled={
                            statusUpdating[inc.id] ||
                            inc.status === "resolved" ||
                            inc.status === "discarded"
                          }
                          className="rounded-lg border border-gray-300 px-2 py-1 text-xs outline-none focus:border-[#0069ff] disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {STATUS_OPTIONS.map((s) => {
                            const allowed =
                              s === inc.status ||
                              (VALID_TRANSITIONS[inc.status]?.includes(s) ?? false);
                            return (
                              <option
                                key={s}
                                value={s}
                                disabled={!allowed}
                              >
                                {STATUS_CONFIG[s]?.label ?? s}
                              </option>
                            );
                          })}
                        </select>
                        {statusUpdating[inc.id] && (
                          <div className="h-3 w-3 animate-spin rounded-full border-2 border-[#75d4ff] border-t-[#0069ff]" />
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}