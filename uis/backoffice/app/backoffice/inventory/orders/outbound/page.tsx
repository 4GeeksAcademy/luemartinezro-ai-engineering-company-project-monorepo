"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  ApiError,
  createOutboundOrder,
  errorMessage,
  getProduct,
  getProducts,
  type Product,
} from "@/lib/inventory";

function OutboundOrderForm() {
  const searchParams = useSearchParams();
  const [products, setProducts] = useState<Product[]>([]);
  const [productId, setProductId] = useState(searchParams.get("product_id") ?? "");
  const [selected, setSelected] = useState<Product | null>(null);
  const [stockLoading, setStockLoading] = useState(false);
  const [quantity, setQuantity] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [quantityError, setQuantityError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    getProducts().then(setProducts).catch((err) => setError(errorMessage(err)));
  }, []);

  // Fetch fresh stock whenever the selected product changes.
  useEffect(() => {
    if (!productId) {
      setSelected(null);
      return;
    }
    let cancelled = false;
    setStockLoading(true);
    setQuantityError("");
    getProduct(Number(productId))
      .then((p) => { if (!cancelled) setSelected(p); })
      .catch((err) => { if (!cancelled) { setSelected(null); setError(errorMessage(err)); } })
      .finally(() => { if (!cancelled) setStockLoading(false); });
    return () => { cancelled = true; };
  }, [productId]);

  const qty = Number(quantity);
  const exceedsStock = selected !== null && quantity !== "" && qty > selected.current_stock;

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setQuantityError("");
    setSuccess("");
    if (!productId) return setError("Select a product.");
    if (!Number.isInteger(qty) || qty <= 0) return setQuantityError("Quantity must be a whole number greater than 0.");

    setSubmitting(true);
    try {
      const order = await createOutboundOrder({ product_id: Number(productId), quantity: qty });
      setSuccess(`Outbound order registered: ${order.quantity} × ${order.product_name}.`);
      setProductId("");
      setQuantity("");
    } catch (err) {
      if (err instanceof ApiError && err.status === 400) setQuantityError(err.message);
      else setError(errorMessage(err));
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

      <div className="rounded border border-[#92eaff] bg-[#eefcff] p-3 text-sm" aria-live="polite">
        {!productId && <span className="text-gray-600">Select a product to see available stock.</span>}
        {productId && stockLoading && <span className="text-gray-600">Checking available stock...</span>}
        {productId && !stockLoading && selected && (
          <span className="text-[#0016a2]">
            Available stock: <strong>{selected.current_stock}</strong> {selected.unit}
          </span>
        )}
      </div>

      <div>
        <label htmlFor="quantity" className="mb-1 block text-sm font-medium text-gray-700">Quantity used or removed</label>
        <input
          id="quantity"
          type="number"
          min={1}
          step={1}
          value={quantity}
          onChange={(e) => { setQuantity(e.target.value); setQuantityError(""); }}
          aria-invalid={Boolean(quantityError) || exceedsStock}
          aria-describedby="quantity-help"
          className={`w-full rounded border px-3 py-2 text-sm focus:outline-none ${quantityError || exceedsStock ? "border-red-400 focus:border-red-500" : "border-gray-300 focus:border-[#0069ff]"}`}
          required
        />
        <div id="quantity-help">
          {exceedsStock && !quantityError && (
            <p className="mt-1 text-sm text-amber-700">Warning: quantity exceeds the available stock ({selected?.current_stock}).</p>
          )}
          {quantityError && <p role="alert" className="mt-1 text-sm text-red-700">{quantityError}</p>}
        </div>
      </div>

      {error && <p role="alert" className="rounded border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {success && <p role="status" className="rounded border border-green-300 bg-green-50 p-3 text-sm text-green-800">{success}</p>}

      <button type="submit" disabled={submitting || stockLoading} className="rounded bg-[#0069ff] px-4 py-2 text-sm font-medium text-white hover:bg-[#0031c4] disabled:opacity-50">
        {submitting ? "Registering..." : "Register outbound order"}
      </button>
    </form>
  );
}

export default function OutboundOrderPage() {
  return (
    <main className="mx-auto max-w-xl px-6 py-8">
      <div className="mb-6 flex items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#0016a2]">Register outbound order</h1>
          <p className="text-sm text-gray-600">Log a consumption or exit of stock.</p>
        </div>
        <Link href="/backoffice/inventory/products" className="text-sm font-medium text-[#0031c4] hover:text-[#0016a2]">Back to inventory</Link>
      </div>
      <Suspense fallback={<p className="text-sm text-gray-500">Loading form...</p>}>
        <OutboundOrderForm />
      </Suspense>
    </main>
  );
}
