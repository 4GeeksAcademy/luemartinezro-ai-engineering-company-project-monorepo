"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { createInboundOrder, errorMessage, getProducts, type Product } from "@/lib/inventory";

function InboundOrderForm() {
  const searchParams = useSearchParams();
  const [products, setProducts] = useState<Product[]>([]);
  const [productId, setProductId] = useState(searchParams.get("product_id") ?? "");
  const [quantity, setQuantity] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    getProducts().then(setProducts).catch((err) => setError(errorMessage(err)));
  }, []);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setSuccess("");
    const qty = Number(quantity);
    if (!productId) return setError("Select a product.");
    if (!Number.isInteger(qty) || qty <= 0) return setError("Quantity must be a whole number greater than 0.");

    setSubmitting(true);
    try {
      const order = await createInboundOrder({ product_id: Number(productId), quantity: qty });
      setSuccess(`Delivery registered: ${order.quantity} × ${order.product_name}.`);
      setProductId("");
      setQuantity("");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5 rounded border border-gray-200 bg-white p-6" noValidate>
      <div>
        <label htmlFor="product" className="mb-1 block text-sm font-medium text-gray-700">Product</label>
        <select id="product" value={productId} onChange={(e) => setProductId(e.target.value)} className="w-full rounded border border-gray-300 px-3 py-2 text-sm focus:border-[#0069ff] focus:outline-none" required>
          <option value="">Select a product...</option>
          {products.map((p) => (
            <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
          ))}
        </select>
      </div>
      <div>
        <label htmlFor="quantity" className="mb-1 block text-sm font-medium text-gray-700">Quantity received</label>
        <input id="quantity" type="number" min={1} step={1} value={quantity} onChange={(e) => setQuantity(e.target.value)} className="w-full rounded border border-gray-300 px-3 py-2 text-sm focus:border-[#0069ff] focus:outline-none" required />
      </div>

      {error && <p role="alert" className="rounded border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {success && <p role="status" className="rounded border border-green-300 bg-green-50 p-3 text-sm text-green-800">{success}</p>}

      <button type="submit" disabled={submitting} className="rounded bg-[#0069ff] px-4 py-2 text-sm font-medium text-white hover:bg-[#0031c4] disabled:opacity-50">
        {submitting ? "Registering..." : "Register delivery"}
      </button>
    </form>
  );
}

export default function InboundOrderPage() {
  return (
    <main className="mx-auto max-w-xl px-6 py-8">
      <div className="mb-6 flex items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#0016a2]">Register inbound order</h1>
          <p className="text-sm text-gray-600">Log a delivery received at the clinic.</p>
        </div>
        <Link href="/backoffice/inventory/products" className="text-sm font-medium text-[#0031c4] hover:text-[#0016a2]">Back to inventory</Link>
      </div>
      <Suspense fallback={<p className="text-sm text-gray-500">Loading form...</p>}>
        <InboundOrderForm />
      </Suspense>
    </main>
  );
}
