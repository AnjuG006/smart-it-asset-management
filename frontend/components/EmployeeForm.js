"use client";

import { api } from "@/lib/api";
import { EMPLOYMENT_STATUSES } from "@/lib/constants";
import { useToast } from "./Toast";
import { Field } from "./ui";
import { required, useForm } from "./useForm";

const EMPTY = { employee_id: "", employee_name: "", email: "", department: "", employment_status: "Active" };

function validate(values) {
  const errors = required(values, ["employee_id", "employee_name", "email", "department"]);
  if (values.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) errors.email = "Enter a valid email address.";
  return errors;
}

export default function EmployeeForm({ employee, departments, onSaved, onCancel }) {
  const toast = useToast();
  const initial = employee
    ? Object.fromEntries(Object.keys(EMPTY).map((key) => [key, employee[key]]))
    : EMPTY;
  const form = useForm(initial, {
    validate,
    submit: async (values) => {
      const result = employee
        ? await api.patch(`/employees/${employee.id}`, values)
        : await api.post("/employees", values);
      toast(result.message);
      onSaved();
    },
  });

  return (
    <form className="card" onSubmit={form.onSubmit} noValidate>
      <h2>{employee ? `Edit ${employee.employee_name}` : "Add employee"}</h2>
      {form.formError && <p className="error-text">{form.formError}</p>}
      <div className="grid">
        <Field label="Employee ID" name="employee_id" form={form} maxLength={30} />
        <Field label="Employee name" name="employee_name" form={form} maxLength={120} />
        <Field label="Email address" name="email" type="email" form={form} />
        <Field label="Department" name="department" form={form} maxLength={80} list="departments" />
        <Field label="Employment status" name="employment_status" form={form} options={EMPLOYMENT_STATUSES} />
      </div>
      <datalist id="departments">
        {departments.map((d) => <option key={d} value={d} />)}
      </datalist>
      <div className="actions">
        <button className="btn primary" disabled={form.saving}>
          {form.saving ? "Saving…" : employee ? "Save changes" : "Add employee"}
        </button>
        <button type="button" className="btn" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
