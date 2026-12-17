"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CATEGORY_LABELS, errorMessage, getProducts, type Product } from "@/lib/inventory";

// Stock thresholds: 0 = out of stock (red), <= min_stock = low (amber), above min_stock = healthy (green).
function stockLevel(p: Product) {
  if (p.current_stock === 0) return { label: "Out of stock", className: "bg-red-100 text-red-800", icon: "✕" };
  if (p.current_stock <= p.min_stock) return { label: "Low", className: "bg-amber-100 text-amber-800", icon: "!" };
  return { label: "Healthy", className: "bg-green-100 text-green-800", icon: "✓" };
}

export default function InventoryProductsPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getProducts()
      .then(setProducts)
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  return (
    <main className="mx-auto max-w-6xl px-6 py-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#0016a2]">Medical supply inventory</h1>
          <p className="text-sm text-gray-600">Current stock for every product. Low stock is at or below the minimum stock level.</p>
        </div>
        <div className="flex gap-2 text-sm">
          <Link href="/backoffice/inventory/orders" className="rounded border border-gray-300 px-3 py-2 hover:bg-gray-50">Order history</Link>
          <Link href="/backoffice/inventory/orders/inbound" className="rounded bg-[#0069ff] px-3 py-2 font-medium text-white hover:bg-[#0031c4]">Register delivery</Link>
        </div>
      </div>

      {error && <p role="alert" className="mb-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {loading && <p className="text-sm text-gray-500">Loading products...</p>}
      {!loading && !error && products.length === 0 && <p className="text-sm text-gray-500">No products registered yet.</p>}

      {products.length > 0 && (
        <div className="overflow-x-auto rounded border border-gray-200">
          <table className="min-w-full divide-y divide-gray-200 text-sm">
            <thead className="bg-[#eefcff] text-left text-xs font-semibold uppercase text-[#0016a2]">
              <tr>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3">SKU</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Supplier</th>
                <th className="px-4 py-3 text-right">Min. stock</th>
                <th className="px-4 py-3 text-right">Current stock</th>
                <th className="px-4 py-3">Level</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100 bg-white">
              {products.map((p) => {
                const level = stockLevel(p);
                return (
                  <tr key={p.id}>
                    <td className="px-4 py-3 font-medium text-gray-900">{p.name}</td>
                    <td className="px-4 py-3 font-mono text-gray-600">{p.sku}</td>
                    <td className="px-4 py-3 text-gray-700">{CATEGORY_LABELS[p.category] ?? p.category}</td>
                    <td className="px-4 py-3 text-gray-700">{p.supplier}</td>
                    <td className="px-4 py-3 text-right text-gray-700">{p.min_stock}</td>
                    <td className="px-4 py-3 text-right font-semibold text-gray-900">{p.current_stock} <span className="font-normal text-gray-500">{p.unit}</span></td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${level.className}`}>
                        <span aria-hidden="true">{level.icon}</span>{level.label}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2 whitespace-nowrap">
                        <Link href={`/backoffice/inventory/orders/inbound?product_id=${p.id}`} className="rounded border border-green-300 px-2 py-1 text-xs font-medium text-green-800 hover:bg-green-50">Register inbound</Link>
                        <Link href={`/backoffice/inventory/orders/outbound?product_id=${p.id}`} className="rounded border border-orange-300 px-2 py-1 text-xs font-medium text-orange-800 hover:bg-orange-50">Register outbound</Link>
                      </div>
                    </td>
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
