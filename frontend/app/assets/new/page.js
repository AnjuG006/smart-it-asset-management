"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import AssetForm from "@/components/AssetForm";
import { useToast } from "@/components/Toast";
import { PageHeader } from "@/components/ui";
import { api } from "@/lib/api";

export default function NewAsset() {
  const router = useRouter();
  const toast = useToast();

  async function create(values) {
    const result = await api.post("/assets", values);
    toast(result.message);
    router.push(`/assets/${result.data.id}`);
  }

  return (
    <>
      <PageHeader title="Register IT asset" subtitle="New assets start as Available.">
        <Link className="btn" href="/assets">Back to list</Link>
      </PageHeader>
      <AssetForm submitLabel="Register asset" onSubmit={create} />
    </>
  );
}
