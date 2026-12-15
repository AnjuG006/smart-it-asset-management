"use client";

import Link from "next/link";
import { useState } from "react";
import EmployeeForm from "@/components/EmployeeForm";
import { Badge, Empty, ErrorState, Loading, PageHeader } from "@/components/ui";
import { queryString } from "@/lib/api";
import { EMPLOYMENT_STATUSES } from "@/lib/constants";
import { useApi } from "@/lib/useApi";

export default function Employees() {
  const [filters, setFilters] = useState({ department: "", status: "", q: "" });
  // null = form closed, "new" = creating, otherwise the employee being edited
  const [editing, setEditing] = useState(null);
  const employees = useApi(`/employees${queryString(filters)}`);
  const departments = useApi("/employees/departments");
  const update = (key) => (e) => setFilters({ ...filters, [key]: e.target.value });

  function saved() {
    setEditing(null);
    employees.reload();
    departments.reload();
  }

  return (
    <>
      <PageHeader title="Employees">
        <button className="btn primary" onClick={() => setEditing("new")}>Add employee</button>
      </PageHeader>

      {editing && (
        <EmployeeForm
          key={editing === "new" ? "new" : editing.id}
          employee={editing === "new" ? null : editing}
          departments={departments.data || []}
          onSaved={saved}
          onCancel={() => setEditing(null)}
        />
      )}

      <div className="filters">
        <input type="search" placeholder="Search name, ID or email" value={filters.q} onChange={update("q")} aria-label="Search" />
        <select value={filters.department} onChange={update("department")} aria-label="Department">
          <option value="">All departments</option>
          {(departments.data || []).map((d) => <option key={d}>{d}</option>)}
        </select>
        <select value={filters.status} onChange={update("status")} aria-label="Status">
          <option value="">All statuses</option>
          {EMPLOYMENT_STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>

      {employees.error ? <ErrorState error={employees.error} onRetry={employees.reload} />
        : !employees.data ? <Loading />
        : employees.data.length === 0 ? <Empty>No employees match. Try clearing the filters or add one.</Empty>
        : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Employee ID</th><th>Name</th><th>Email</th><th>Department</th><th>Status</th><th>Actions</th></tr></thead>
              <tbody>
                {employees.data.map((e) => (
                  <tr key={e.id}>
                    <td>{e.employee_id}</td>
                    <td>{e.employee_name}</td>
                    <td>{e.email}</td>
                    <td>{e.department}</td>
                    <td><Badge value={e.employment_status} /></td>
                    <td className="nowrap">
                      <button className="btn small" onClick={() => { setEditing(e); window.scrollTo({ top: 0, behavior: "smooth" }); }}>Edit</button>{" "}
                      <Link className="btn small" href={`/assets?assigned_employee_id=${e.id}`}>View assets</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
    </>
  );
}
