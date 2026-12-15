"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import AssetForm from "@/components/AssetForm";
import { useToast } from "@/components/Toast";
import { Badge, Details, Empty, ErrorState, Loading, PageHeader } from "@/components/ui";
import { api } from "@/lib/api";
import { date, dateTime, money } from "@/lib/format";
import { useApi } from "@/lib/useApi";

export default function AssetDetail() {
  const { id } = useParams();
  const asset = useApi(`/assets/${encodeURIComponent(id)}`);
  const employees = useApi("/employees?status=Active");
  const toast = useToast();
  const [employeeId, setEmployeeId] = useState("");
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(false);

  if (asset.error) return <ErrorState error={asset.error} onRetry={asset.reload} />;
  if (!asset.data) return <Loading />;
  const a = asset.data;

  async function run(action) {
    setBusy(true);
    try {
      const result = await action();
      asset.setData(result.data);
      toast(result.message);
      setEmployeeId("");
    } catch (error) {
      toast(error.message, "bad");
      asset.reload();
    } finally {
      setBusy(false);
    }
  }

  async function save(values) {
    const result = await api.patch(`/assets/${a.id}`, values);
    asset.setData(result.data);
    toast(result.message);
    setEditing(false);
  }

  return (
    <>
      <PageHeader title={a.asset_name} subtitle={`${a.asset_code} · ${a.asset_category}`}>
        <Badge value={a.asset_status} />
        {!editing && <button className="btn" onClick={() => setEditing(true)}>Edit details</button>}
        {editing && <button className="btn" onClick={() => setEditing(false)}>Cancel editing</button>}
        <Link className="btn" href="/assets">Back to list</Link>
      </PageHeader>

      {editing ? <AssetForm asset={a} submitLabel="Save changes" onSubmit={save} /> : (
        <section className="card">
          <h2>Asset information</h2>
          <Details items={[
            ["Asset ID", a.asset_code], ["Brand", a.brand], ["Model", a.model], ["Serial number", a.serial_number],
            ["Purchase date", date(a.purchase_date)], ["Purchase price", money(a.purchase_price)],
            ["Warranty expiry", <>{date(a.warranty_expiry_date)} {a.warranty_expiring_soon && <Badge value="Expiring soon" tone="warn" />}</>],
            ["Assigned employee", a.assigned_employee ? `${a.assigned_employee.employee_name} (${a.assigned_employee.employee_id})` : "Not assigned"],
            ["Additional notes", a.notes || "—"],
          ]} />
        </section>
      )}

      <div className="two-col">
        <section className="card">
          <h2>Assignment</h2>
          {a.asset_status === "Assigned" ? (
            <>
              <p>
                Assigned to <strong>{a.assigned_employee.employee_name}</strong>.
                {a.assigned_employee.employment_status === "Inactive" && " This employee is now inactive, so please collect the asset."}
              </p>
              <button className="btn" disabled={busy}
                onClick={() => window.confirm(`Unassign ${a.asset_name}?`) && run(() => api.post(`/assets/${a.id}/unassign`))}>
                Unassign
              </button>
            </>
          ) : a.asset_status === "Available" ? (
            <div className="filters">
              <select value={employeeId} onChange={(e) => setEmployeeId(e.target.value)} aria-label="Employee">
                <option value="">Select an active employee</option>
                {(employees.data || []).map((e) => <option key={e.id} value={e.id}>{e.employee_name} ({e.employee_id})</option>)}
              </select>
              <button className="btn primary" disabled={!employeeId || busy}
                onClick={() => run(() => api.post(`/assets/${a.id}/assign`, { employee_id: Number(employeeId) }))}>
                Assign
              </button>
            </div>
          ) : (
            <p className="muted">An asset that is {a.asset_status} cannot be assigned.</p>
          )}
        </section>

        <section className="card">
          <h2>Change status</h2>
          {a.asset_status === "Assigned" ? <p className="muted">Unassign the asset to change its status.</p> : (
            <div className="actions">
              {["Available", "Under Maintenance", "Retired"].filter((s) => s !== a.asset_status).map((status) => (
                <button key={status} className="btn" disabled={busy}
                  onClick={() => window.confirm(`Mark this asset as ${status}?`) && run(() => api.patch(`/assets/${a.id}`, { asset_status: status }))}>
                  Mark as {status}
                </button>
              ))}
            </div>
          )}
        </section>
      </div>

      <section className="card">
        <h2>Assignment history</h2>
        {a.history.length === 0 ? <Empty>This asset has never been assigned.</Empty> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Employee</th><th>Assigned</th><th>Returned</th></tr></thead>
              <tbody>
                {a.history.map((h) => (
                  <tr key={h.id}>
                    <td>{h.employee.employee_name} ({h.employee.employee_id})</td>
                    <td>{dateTime(h.assigned_at)}</td>
                    <td>{h.unassigned_at ? dateTime(h.unassigned_at) : <Badge value="Current" tone="info" />}</td>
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
