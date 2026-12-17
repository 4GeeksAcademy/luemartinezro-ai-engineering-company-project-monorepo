/**
 * Inventory API client — HealthCore Backoffice.
 *
 * Single entry point for every /inventory call; components must not call fetch directly.
 */

import { getApiBase } from "./api";
import { clearAuthToken, getAuthToken } from "./auth";

export type ProductCategory =
  | "medical_supplies"
  | "pharmaceuticals"
  | "medical_equipment"
  | "administrative";

export type OrderType = "inbound" | "outbound";

export interface Product {
  id: number;
  name: string;
  sku: string;
  unit: string;
  category: ProductCategory;
  supplier: string;
  min_stock: number;
  current_stock: number;
}

export interface Order {
  id: number;
  product_id: number;
  product_name: string;
  quantity: number;
  order_type: OrderType;
  user_uuid: string;
  created_at: string;
}

export interface OrderInput {
  product_id: number;
  quantity: number;
}

export const CATEGORY_LABELS: Record<ProductCategory, string> = {
  medical_supplies: "Medical supplies",
  pharmaceuticals: "Pharmaceuticals",
  medical_equipment: "Medical equipment",
  administrative: "Administrative",
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

function getInventoryBase(): string {
  // Optional override to call the API directly instead of the Next.js proxy.
  return process.env.NEXT_PUBLIC_INVENTORY_API_URL || getApiBase();
}

function extractErrorMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail ?? body;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => (item as { msg?: string; message?: string })?.msg ?? (item as { message?: string })?.message)
      .filter(Boolean);
    if (messages.length) return messages.join(" ");
  }
  if (status >= 500) return "The inventory service is unavailable. Please try again in a few minutes.";
  return "The request could not be completed. Please check the details and try again.";
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getAuthToken();
  if (!token) {
    window.location.assign(`/login?redirect=${encodeURIComponent(window.location.pathname)}`);
    throw new ApiError(401, "Your session has expired. Please sign in again.");
  }

  let res: Response;
  try {
    res = await fetch(`${getInventoryBase()}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
    });
  } catch {
    throw new ApiError(0, "Unable to connect to the HealthCore API. Check that the API server is running.");
  }

  if (res.status === 401) {
    clearAuthToken();
    window.location.assign(`/login?redirect=${encodeURIComponent(window.location.pathname)}`);
    throw new ApiError(401, "Your session has expired. Please sign in again.");
  }

  const body: unknown = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, extractErrorMessage(body, res.status));
  return body as T;
}

export function getProducts(): Promise<Product[]> {
  return request<Product[]>("/inventory/products");
}

export function getProduct(id: number): Promise<Product> {
  return request<Product>(`/inventory/products/${id}`);
}

export function getOrders(): Promise<Order[]> {
  return request<Order[]>("/inventory/orders");
}

export function createInboundOrder(input: OrderInput): Promise<Order> {
  return request<Order>("/inventory/orders/inbound", { method: "POST", body: JSON.stringify(input) });
}

export function createOutboundOrder(input: OrderInput): Promise<Order> {
  return request<Order>("/inventory/orders/outbound", { method: "POST", body: JSON.stringify(input) });
}

export function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : "Unexpected error. Please try again.";
}
