"use client";

import Link from "next/link";
import BarList from "@/components/Charts";
import { Empty, ErrorState, Loading, PageHeader, Utilization } from "@/components/ui";
import { date, dueIn, money } from "@/lib/format";
import { useApi } from "@/lib/useApi";

export default function Dashboard() {
  const summary = useApi("/dashboard/summary");
  const expenses = useApi("/dashboard/expenses");
  const renewals = useApi("/dashboard/upcoming-renewals");
  const requests = [summary, expenses, renewals];

  const failed = requests.find((r) => r.error);
  if (failed) return <ErrorState error={failed.error} onRetry={() => requests.forEach((r) => r.reload())} />;
  if (requests.some((r) => !r.data)) return <Loading label="Loading dashboard…" />;

  const s = summary.data;
  const stats = [
    ["Total IT assets", s.total_assets],
    ["Assigned assets", s.assigned_assets],
    ["Available assets", s.available_assets],
    ["Assets under maintenance", s.maintenance_assets],
    ["Total asset purchase value", money(s.total_purchase_value)],
    ["Active subscriptions", s.active_subscriptions],
    ["Est. monthly subscription expense", money(s.monthly_subscription_expense)],
    ["Est. annual subscription expense", money(s.annual_subscription_expense)],
    [`Renewals in next ${s.window_days} days`, s.renewals_due],
    [`Warranties expiring in ${s.window_days} days`, s.warranties_expiring],
    ["Total unused licenses", s.total_unused_licenses],
    ["Est. monthly unused license cost", money(s.monthly_unused_license_cost)],
  ];

  return (
    <>
      <PageHeader title="Technology Management Dashboard" subtitle={`As of ${date(s.as_of)} (IST)`} />
      <div className="stats">
        {stats.map(([label, value]) => (
          <div className="stat" key={label}><span>{label}</span><b>{value}</b></div>
        ))}
      </div>

      <div className="two-col">
        <section className="card">
          <h2>Upcoming renewals</h2>
          {renewals.data.length === 0 ? <Empty>No renewals in the next {s.window_days} days.</Empty> : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Subscription</th><th>Renews</th><th>Cost</th></tr></thead>
                <tbody>
                  {renewals.data.map((r) => (
                    <tr key={r.id}>
                      <td><Link href={`/subscriptions/${r.id}`}>{r.subscription_name}</Link></td>
                      <td>{date(r.next_renewal_date)}<div className="muted">{dueIn(r.days_until_renewal)}</div></td>
                      <td className="nowrap">{money(r.subscription_cost)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
        <section className="card">
          <h2>Warranties expiring soon</h2>
          {s.expiring_warranties.length === 0 ? <Empty>No warranties expire in the next {s.window_days} days.</Empty> : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Asset</th><th>Expires</th><th>Status</th></tr></thead>
                <tbody>
                  {s.expiring_warranties.map((a) => (
                    <tr key={a.id}>
                      <td><Link href={`/assets/${a.id}`}>{a.asset_name}</Link><div className="muted">{a.asset_code}</div></td>
                      <td className="nowrap">{date(a.warranty_expiry_date)}</td>
                      <td>{a.asset_status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <BarList title="Monthly expense by category" data={expenses.data.by_category} dataKey="monthly_cost" isMoney />
        <BarList title="Monthly expense by service provider" data={expenses.data.by_provider} dataKey="monthly_cost" isMoney />
        <BarList title="IT assets by category" data={s.assets_by_category} dataKey="count" />
        <BarList title="IT assets by status" data={s.assets_by_status} dataKey="count" />
      </div>

      <section className="card">
        <h2>Software license utilization (lowest first)</h2>
        {expenses.data.license_utilization.length === 0 ? <Empty>No active subscriptions.</Empty> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Subscription</th><th>Utilization</th><th>Unused</th><th>Est. unused cost / month</th></tr></thead>
              <tbody>
                {expenses.data.license_utilization.map((item) => (
                  <tr key={item.id} className={item.low_utilization ? "highlight" : ""}>
                    <td><Link href={`/subscriptions/${item.id}`}>{item.subscription_name}</Link></td>
                    <td><Utilization item={item} /></td>
                    <td>{item.unused_licenses}</td>
                    <td className="nowrap">{money(item.unused_license_monthly_cost)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="muted">Unused license cost is an estimated share of the subscription cost, not guaranteed savings.</p>
      </section>
    </>
  );
}
