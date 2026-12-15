"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import SubscriptionForm from "@/components/SubscriptionForm";
import { useToast } from "@/components/Toast";
import { PageHeader } from "@/components/ui";
import { api } from "@/lib/api";

export default function NewSubscription() {
  const router = useRouter();
  const toast = useToast();

  async function create(values) {
    const result = await api.post("/subscriptions", values);
    toast(result.message);
    router.push(`/subscriptions/${result.data.id}`);
  }

  return (
    <>
      <PageHeader title="Add subscription">
        <Link className="btn" href="/subscriptions">Back to list</Link>
      </PageHeader>
      <SubscriptionForm submitLabel="Create subscription" onSubmit={create} />
    </>
  );
}
