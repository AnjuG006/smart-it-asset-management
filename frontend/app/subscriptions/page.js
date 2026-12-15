"use client";

import Link from "next/link";
import { useState } from "react";
import { Badge, Empty, ErrorState, Loading, PageHeader, Utilization } from "@/components/ui";
import { API_URL, queryString } from "@/lib/api";
import { BILLING_CYCLES, SUBSCRIPTION_CATEGORIES, SUBSCRIPTION_STATUSES } from "@/lib/constants";
import { date, dueIn, money } from "@/lib/format";
import { useApi } from "@/lib/useApi";

export default function Subscriptions() {
  const [filters, setFilters] = useState({ q: "", category: "", status: "", billing_cycle: "" });
  const query = queryString(filters);
  const subscriptions = useApi(`/subscriptions${query}`);
  const update = (key) => (e) => setFilters({ ...filters, [key]: e.target.value });
  const select = (key, label, options) => (
    <select value={filters[key]} onChange={update(key)} aria-label={label}>
      <option value="">{label}</option>
      {options.map((o) => <option key={o}>{o}</option>)}
    </select>
  );

  return (
    <>
      <PageHeader title="Software Subscriptions" subtitle={subscriptions.data && `${subscriptions.data.length} shown`}>
        <a className="btn" href={`${API_URL}/subscriptions/export${query}`}>Export CSV</a>
        <Link className="btn primary" href="/subscriptions/new">Add subscription</Link>
      </PageHeader>

      <div className="filters">
        <input type="search" placeholder="Search name or provider" value={filters.q} onChange={update("q")} aria-label="Search" />
        {select("category", "All categories", SUBSCRIPTION_CATEGORIES)}
        {select("billing_cycle", "All billing cycles", BILLING_CYCLES)}
        {select("status", "All statuses", SUBSCRIPTION_STATUSES)}
      </div>

      {subscriptions.error ? <ErrorState error={subscriptions.error} onRetry={subscriptions.reload} />
        : !subscriptions.data ? <Loading />
        : subscriptions.data.length === 0 ? <Empty>No subscriptions match these filters.</Empty>
        : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Subscription</th><th>Provider</th><th>Category</th><th>Cost</th><th>Cycle</th><th>Next renewal</th><th>License utilization</th><th>Status</th></tr>
              </thead>
              <tbody>
                {subscriptions.data.map((s) => (
                  <tr key={s.id} className={s.low_utilization && s.subscription_status === "Active" ? "highlight" : ""}>
                    <td><Link href={`/subscriptions/${s.id}`}>{s.subscription_name}</Link></td>
                    <td>{s.service_provider}</td>
                    <td>{s.subscription_category}</td>
                    <td className="nowrap">{money(s.subscription_cost)}</td>
                    <td className="nowrap">{s.billing_cycle}</td>
                    <td className="nowrap">
                      {date(s.next_renewal_date)}
                      {s.subscription_status === "Active" && <div className={s.days_until_renewal < 0 ? "error-text" : "muted"}>{dueIn(s.days_until_renewal)}</div>}
                    </td>
                    <td><Utilization item={s} /></td>
                    <td><Badge value={s.subscription_status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
    </>
  );
}
