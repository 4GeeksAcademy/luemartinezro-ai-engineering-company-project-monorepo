"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { getApiBase } from "@/lib/api";
import { FormInput } from "@/components/FormInput";
import { Card } from "@/components/Card";

export default function RegisterPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      const response = await fetch(`${getApiBase()}/users`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        // Role is intentionally omitted; the API assigns the least-privileged user role.
        body: JSON.stringify({ email, password, name, phone, address }),
      });
      if (!response.ok) {
        setError("We couldn't create your account. Check your details and try again, or contact support if the problem continues.");
        return;
      }
      router.push("/auth/login?registered=success");
    } catch {
      setError("Network error. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto mt-10 max-w-md px-4">
      <Card noPadding>
        <div className="p-8">
          <h1 className="text-xl font-semibold text-[#0016a2]">Create your account</h1>
          <p className="mt-2 text-sm text-gray-600">Register for a standard HealthCore account.</p>
          <div className="mt-4 min-h-[2.75rem]">{error && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}</div>
          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <FormInput label="Full name" autoComplete="name" maxLength={100} value={name} onChange={(e) => setName(e.target.value)} disabled={loading} />
            <FormInput label="Email address" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} disabled={loading} />
            <FormInput label="Phone (optional)" type="tel" autoComplete="tel" maxLength={30} value={phone} onChange={(e) => setPhone(e.target.value)} disabled={loading} />
            <FormInput label="Address (optional)" autoComplete="street-address" maxLength={255} value={address} onChange={(e) => setAddress(e.target.value)} disabled={loading} />
            <FormInput label="Password" type="password" autoComplete="new-password" minLength={6} required value={password} onChange={(e) => setPassword(e.target.value)} disabled={loading} />
            <FormInput label="Confirm password" type="password" autoComplete="new-password" minLength={6} required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} disabled={loading} />
            <button type="submit" disabled={loading} className="w-full rounded-lg bg-[#0069ff] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#0031c4] disabled:opacity-50">{loading ? "Creating account..." : "Create account"}</button>
          </form>
          <p className="mt-6 text-center text-sm text-gray-600">Already have an account? <Link href="/auth/login" className="font-medium text-[#0069ff] hover:text-[#0031c4]">Sign in</Link></p>
        </div>
      </Card>
    </div>
  );
}
