"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Badge, Empty, ErrorState, Loading, PageHeader } from "@/components/ui";
import { API_URL, queryString } from "@/lib/api";
import { ASSET_CATEGORIES, ASSET_STATUSES } from "@/lib/constants";
import { date, money } from "@/lib/format";
import { useApi } from "@/lib/useApi";

const SORTS = [
  ["asset_code:asc", "Sort: Asset ID"],
  ["purchase_price:desc", "Price: high to low"],
  ["purchase_price:asc", "Price: low to high"],
  ["purchase_date:desc", "Purchased: newest"],
  ["purchase_date:asc", "Purchased: oldest"],
];

function AssetList() {
  const params = useSearchParams();
  const [filters, setFilters] = useState({
    q: "", category: "", status: "",
    assigned_employee_id: params.get("assigned_employee_id") || "",
    sort: "asset_code:asc",
  });
  const [sort_by, order] = filters.sort.split(":");
  const { sort, ...rest } = filters;
  const query = queryString({ ...rest, sort_by, order });
  const assets = useApi(`/assets${query}`);
  const employees = useApi("/employees");
  const update = (key) => (e) => setFilters({ ...filters, [key]: e.target.value });

  return (
    <>
      <PageHeader title="IT Assets" subtitle={assets.data && `${assets.data.length} shown`}>
        <a className="btn" href={`${API_URL}/assets/export${query}`}>Export CSV</a>
        <Link className="btn primary" href="/assets/new">Register asset</Link>
      </PageHeader>

      <div className="filters">
        <input type="search" placeholder="Search name, Asset ID or serial number" value={filters.q} onChange={update("q")} aria-label="Search" />
        <select value={filters.category} onChange={update("category")} aria-label="Category">
          <option value="">All categories</option>
          {ASSET_CATEGORIES.map((c) => <option key={c}>{c}</option>)}
        </select>
        <select value={filters.status} onChange={update("status")} aria-label="Status">
          <option value="">All statuses</option>
          {ASSET_STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select value={filters.assigned_employee_id} onChange={update("assigned_employee_id")} aria-label="Assigned employee">
          <option value="">All employees</option>
          {(employees.data || []).map((e) => <option key={e.id} value={e.id}>{e.employee_name} ({e.employee_id})</option>)}
        </select>
        <select value={filters.sort} onChange={update("sort")} aria-label="Sort">
          {SORTS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>

      {assets.error ? <ErrorState error={assets.error} onRetry={assets.reload} />
        : !assets.data ? <Loading />
        : assets.data.length === 0 ? <Empty>No assets match these filters.</Empty>
        : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Asset ID</th><th>Asset name</th><th>Category</th><th>Brand</th><th>Purchase price</th><th>Assigned to</th><th>Warranty expiry</th><th>Status</th></tr>
              </thead>
              <tbody>
                {assets.data.map((a) => (
                  <tr key={a.id}>
                    <td className="nowrap"><Link href={`/assets/${a.id}`}>{a.asset_code}</Link></td>
                    <td><Link href={`/assets/${a.id}`}>{a.asset_name}</Link></td>
                    <td>{a.asset_category}</td>
                    <td>{a.brand}</td>
                    <td className="nowrap">{money(a.purchase_price)}</td>
                    <td>{a.assigned_employee?.employee_name || "—"}</td>
                    <td className="nowrap">
                      {date(a.warranty_expiry_date)}
                      {a.warranty_expiring_soon && <div><Badge value="Expiring soon" tone="warn" /></div>}
                    </td>
                    <td><Badge value={a.asset_status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
    </>
  );
}

export default function AssetsPage() {
  return (
    <Suspense fallback={<Loading />}>
      <AssetList />
    </Suspense>
  );
}
