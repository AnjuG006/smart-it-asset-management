"use client";

import { useState } from "react";
import { useToast } from "./Toast";

/** Values, field errors and submit handling shared by every form. */
export function useForm(initialValues, { validate, submit }) {
  const [values, setValues] = useState(initialValues);
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const toast = useToast();

  const set = (name, value) => {
    setValues((v) => ({ ...v, [name]: value }));
    setErrors((e) => ({ ...e, [name]: undefined }));
  };

  async function onSubmit(event) {
    event.preventDefault();
    const problems = validate(values);
    setErrors(problems);
    setFormError("");
    if (Object.keys(problems).length) return;

    setSaving(true);
    try {
      await submit(values);
    } catch (error) {
      setErrors(error.fields || {});
      setFormError(error.message);
      toast(error.message, "bad");
    } finally {
      setSaving(false);
    }
  }

  return { values, errors, formError, saving, set, onSubmit };
}

export function required(values, names) {
  const errors = {};
  for (const name of names) {
    if (!String(values[name] ?? "").trim()) errors[name] = "This field is required.";
  }
  return errors;
}
