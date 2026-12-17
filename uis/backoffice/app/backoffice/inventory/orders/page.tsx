"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { errorMessage, getOrders, type Order } from "@/lib/inventory";

export default function InventoryOrdersPage() {
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getOrders()
      .then(setOrders)
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  return (
    <main className="mx-auto max-w-6xl px-6 py-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#0016a2]">Order history</h1>
          <p className="text-sm text-gray-600">All inbound deliveries and outbound consumptions. Read-only.</p>
        </div>
        <Link href="/backoffice/inventory/products" className="rounded border border-gray-300 px-3 py-2 text-sm hover:bg-gray-50">Back to inventory</Link>
      </div>

      {error && <p role="alert" className="mb-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {loading && <p className="text-sm text-gray-500">Loading orders...</p>}
      {!loading && !error && orders.length === 0 && <p className="text-sm text-gray-500">No orders registered yet.</p>}

      {orders.length > 0 && (
        <div className="overflow-x-auto rounded border border-gray-200">
          <table className="min-w-full divide-y divide-gray-200 text-sm">
            <thead className="bg-[#eefcff] text-left text-xs font-semibold uppercase text-[#0016a2]">
              <tr>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3 text-right">Quantity</th>
                <th className="px-4 py-3">Created</th>
                <th className="px-4 py-3">Created by (user_uuid)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100 bg-white">
              {orders.map((o) => {
                const inbound = o.order_type === "inbound";
                return (
                  <tr key={o.id}>
                    <td className="px-4 py-3">
                      <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${inbound ? "bg-green-100 text-green-800" : "bg-orange-100 text-orange-800"}`}>
                        <span aria-hidden="true">{inbound ? "↓" : "↑"}</span>{inbound ? "Inbound" : "Outbound"}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-medium text-gray-900">{o.product_name}</td>
                    <td className={`px-4 py-3 text-right font-semibold ${inbound ? "text-green-700" : "text-orange-700"}`}>{inbound ? "+" : "−"}{o.quantity}</td>
                    <td className="px-4 py-3 text-gray-700">{new Date(o.created_at).toLocaleString("en-US")}</td>
                    <td className="px-4 py-3 font-mono text-gray-600">{o.user_uuid}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
