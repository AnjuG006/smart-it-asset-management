"use client";

import { BILLING_CYCLES, SUBSCRIPTION_CATEGORIES, SUBSCRIPTION_STATUSES } from "@/lib/constants";
import { Field } from "./ui";
import { required, useForm } from "./useForm";

const FIELDS = ["subscription_name", "service_provider", "subscription_category", "subscription_cost",
  "billing_cycle", "subscription_start_date", "next_renewal_date", "total_licenses", "used_licenses",
  "subscription_status", "auto_renewal", "notes"];

const DEFAULTS = {
  subscription_category: "Productivity Software", billing_cycle: "Monthly",
  used_licenses: "0", subscription_status: "Active", auto_renewal: "false",
};

const isWhole = (value) => Number.isInteger(Number(value));

function validate(v) {
  const errors = required(v, FIELDS.filter((f) => f !== "notes"));
  if (v.subscription_cost !== "" && !(Number(v.subscription_cost) > 0))
    errors.subscription_cost = "Cost must be greater than zero.";
  if (v.total_licenses !== "" && !(isWhole(v.total_licenses) && Number(v.total_licenses) > 0))
    errors.total_licenses = "Enter a whole number greater than zero.";
  if (v.used_licenses !== "" && !(isWhole(v.used_licenses) && Number(v.used_licenses) >= 0))
    errors.used_licenses = "Enter a whole number, zero or more.";
  else if (Number(v.used_licenses) > Number(v.total_licenses))
    errors.used_licenses = "Used licenses cannot exceed purchased licenses.";
  if (v.subscription_start_date && v.next_renewal_date && v.next_renewal_date < v.subscription_start_date)
    errors.next_renewal_date = "Renewal date cannot be earlier than the start date.";
  return errors;
}

export default function SubscriptionForm({ subscription, submitLabel, onSubmit }) {
  const initial = Object.fromEntries(
    FIELDS.map((f) => [f, subscription ? String(subscription[f] ?? "") : DEFAULTS[f] ?? ""]),
  );
  const form = useForm(initial, {
    validate,
    submit: (v) => onSubmit({
      ...v,
      total_licenses: Number(v.total_licenses),
      used_licenses: Number(v.used_licenses),
      auto_renewal: v.auto_renewal === "true",
    }),
  });

  return (
    <form className="card" onSubmit={form.onSubmit} noValidate>
      {form.formError && <p className="error-text">{form.formError}</p>}
      <div className="grid">
        <Field label="Subscription name" name="subscription_name" form={form} maxLength={150} />
        <Field label="Service provider" name="service_provider" form={form} maxLength={120} />
        <Field label="Category" name="subscription_category" form={form} options={SUBSCRIPTION_CATEGORIES} />
        <Field label="Cost per billing cycle (₹)" name="subscription_cost" type="number" step="0.01" min="0.01" form={form} />
        <Field label="Billing cycle" name="billing_cycle" form={form} options={BILLING_CYCLES} />
        <Field label="Status" name="subscription_status" form={form} options={SUBSCRIPTION_STATUSES} />
        <Field label="Start date" name="subscription_start_date" type="date" form={form} />
        <Field label="Next renewal date" name="next_renewal_date" type="date" form={form} />
        <Field label="Auto-renewal" name="auto_renewal" form={form} options={[["true", "Yes"], ["false", "No"]]}
          hint="For information only. No payment is made." />
        <Field label="Purchased licenses" name="total_licenses" type="number" min="1" step="1" form={form} />
        <Field label="Used licenses" name="used_licenses" type="number" min="0" step="1" form={form} />
        <Field label="Additional notes" name="notes" type="textarea" form={form} maxLength={2000} wide />
      </div>
      <button className="btn primary" disabled={form.saving}>
        {form.saving ? "Saving…" : submitLabel}
      </button>
    </form>
  );
}
