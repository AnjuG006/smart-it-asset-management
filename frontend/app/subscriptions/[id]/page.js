"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import SubscriptionForm from "@/components/SubscriptionForm";
import { useToast } from "@/components/Toast";
import { Badge, Details, Empty, ErrorState, Loading, PageHeader, Utilization } from "@/components/ui";
import { api } from "@/lib/api";
import { date, dateTime, dueIn, money } from "@/lib/format";
import { useApi } from "@/lib/useApi";

export default function SubscriptionDetail() {
  const { id } = useParams();
  const subscription = useApi(`/subscriptions/${encodeURIComponent(id)}`);
  const toast = useToast();
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);

  if (subscription.error) return <ErrorState error={subscription.error} onRetry={subscription.reload} />;
  if (!subscription.data) return <Loading />;
  const s = subscription.data;
  const active = s.subscription_status === "Active";

  async function renew() {
    if (!window.confirm(`Renew ${s.subscription_name} for one ${s.billing_cycle.toLowerCase()} cycle?`)) return;
    setBusy(true);
    try {
      const result = await api.post(`/subscriptions/${s.id}/renew`, { expected_renewal_date: s.next_renewal_date });
      subscription.setData(result.data);
      toast(result.message);
    } catch (error) {
      toast(error.message, "bad");
      subscription.reload();
    } finally {
      setBusy(false);
    }
  }

  async function save(values) {
    const result = await api.patch(`/subscriptions/${s.id}`, values);
    subscription.setData(result.data);
    toast(result.message);
    setEditing(false);
  }

  return (
    <>
      <PageHeader title={s.subscription_name} subtitle={`${s.service_provider} · ${s.subscription_category}`}>
        <Badge value={s.subscription_status} />
        {active && !editing && <button className="btn primary" disabled={busy} onClick={renew}>{busy ? "Renewing…" : "Renew"}</button>}
        <button className="btn" onClick={() => setEditing(!editing)}>{editing ? "Cancel editing" : "Edit details"}</button>
        <Link className="btn" href="/subscriptions">Back to list</Link>
      </PageHeader>

      {editing ? <SubscriptionForm subscription={s} submitLabel="Save changes" onSubmit={save} /> : (
        <section className="card">
          <h2>Subscription information</h2>
          <Details items={[
            ["Cost per cycle", money(s.subscription_cost)], ["Billing cycle", s.billing_cycle],
            ["Start date", date(s.subscription_start_date)],
            ["Next renewal", `${date(s.next_renewal_date)}${active ? ` (${dueIn(s.days_until_renewal)})` : ""}`],
            ["Auto-renewal", s.auto_renewal ? "Yes" : "No"], ["Status", s.subscription_status],
            ["Additional notes", s.notes || "—"],
          ]} />
        </section>
      )}

      <section className="card">
        <h2>Cost and license usage</h2>
        <Details items={[
          ["Monthly equivalent", money(s.monthly_equivalent_cost)],
          ["Annual equivalent", money(s.annual_equivalent_cost)],
          ["Purchased licenses", s.total_licenses], ["Used licenses", s.used_licenses], ["Unused licenses", s.unused_licenses],
          ["License utilization", <Utilization item={s} />],
          ["Est. unused license cost / month", money(s.unused_license_monthly_cost)],
        ]} />
        {!active && <p className="muted">This subscription is {s.subscription_status}, so it is not counted in recurring expenses.</p>}
      </section>

      <section className="card">
        <h2>Renewal history</h2>
        {s.renewals.length === 0 ? <Empty>No renewals recorded yet.</Empty> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Renewed on</th><th>Previous date</th><th>New date</th><th>Cost</th></tr></thead>
              <tbody>
                {s.renewals.map((r) => (
                  <tr key={r.id}>
                    <td>{dateTime(r.renewed_at)}</td>
                    <td>{date(r.previous_renewal_date)}</td>
                    <td>{date(r.new_renewal_date)}</td>
                    <td>{money(r.cost)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
