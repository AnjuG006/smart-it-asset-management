"use client";

import { ASSET_CATEGORIES } from "@/lib/constants";
import { Field } from "./ui";
import { required, useForm } from "./useForm";

const FIELDS = ["asset_code", "asset_name", "asset_category", "brand", "model", "serial_number",
  "purchase_date", "purchase_price", "warranty_expiry_date", "notes"];

function validate(values) {
  const errors = required(values, FIELDS.filter((f) => f !== "notes"));
  if (values.purchase_price !== "" && !(Number(values.purchase_price) > 0))
    errors.purchase_price = "Purchase price must be greater than zero.";
  if (values.purchase_date && values.warranty_expiry_date && values.warranty_expiry_date < values.purchase_date)
    errors.warranty_expiry_date = "Warranty cannot expire before the purchase date.";
  return errors;
}

export default function AssetForm({ asset, submitLabel, onSubmit }) {
  const initial = Object.fromEntries(FIELDS.map((f) => [f, asset?.[f] ?? ""]));
  if (!asset) initial.asset_category = "Laptop";
  const form = useForm(initial, { validate, submit: onSubmit });

  return (
    <form className="card" onSubmit={form.onSubmit} noValidate>
      {form.formError && <p className="error-text">{form.formError}</p>}
      <div className="grid">
        <Field label="Asset ID" name="asset_code" form={form} maxLength={30} />
        <Field label="Asset name" name="asset_name" form={form} maxLength={150} />
        <Field label="Category" name="asset_category" form={form} options={ASSET_CATEGORIES} />
        <Field label="Brand" name="brand" form={form} maxLength={80} />
        <Field label="Model" name="model" form={form} maxLength={100} />
        <Field label="Serial number" name="serial_number" form={form} maxLength={100} />
        <Field label="Purchase date" name="purchase_date" type="date" form={form} />
        <Field label="Purchase price (₹)" name="purchase_price" type="number" step="0.01" min="0.01" form={form} />
        <Field label="Warranty expiry date" name="warranty_expiry_date" type="date" form={form} />
        <Field label="Additional notes" name="notes" type="textarea" form={form} maxLength={2000} wide />
      </div>
      <button className="btn primary" disabled={form.saving}>
        {form.saving ? "Saving…" : submitLabel}
      </button>
    </form>
  );
}
