"use client";

export function PageHeader({ title, subtitle, children }) {
  return (
    <header className="page-header">
      <div>
        <h1>{title}</h1>
        {subtitle && <p className="muted">{subtitle}</p>}
      </div>
      <div className="actions">{children}</div>
    </header>
  );
}

export function Loading({ label = "Loading…" }) {
  return (
    <div className="state" role="status">
      <span className="spinner" /> {label}
    </div>
  );
}

export function ErrorState({ error, onRetry }) {
  return (
    <div className="state error-box" role="alert">
      <span>{error.message}</span>
      {onRetry && <button className="btn" onClick={onRetry}>Try again</button>}
    </div>
  );
}

export function Empty({ children }) {
  return <div className="state muted">{children}</div>;
}

const TONES = {
  Active: "good", Available: "good",
  Assigned: "info",
  "Under Maintenance": "warn", Expired: "warn",
  Inactive: "off", Retired: "off", Cancelled: "off",
};

export const Badge = ({ value, tone }) => <span className={`badge ${tone || TONES[value] || ""}`}>{value}</span>;

export function Utilization({ item }) {
  return (
    <div className="utilization">
      <div className="meter">
        <span className={item.low_utilization ? "low" : ""} style={{ width: `${item.license_utilization}%` }} />
      </div>
      <span>
        {item.used_licenses}/{item.total_licenses} · {item.license_utilization}%
      </span>
      {item.low_utilization && <Badge value="Low" tone="warn" />}
    </div>
  );
}

/** A labelled input, select or textarea with its error message. */
export function Field({ label, name, form, type = "text", options, hint, wide, ...rest }) {
  const error = form.errors[name];
  const props = {
    id: name,
    name,
    value: form.values[name] ?? "",
    onChange: (e) => form.set(name, e.target.value),
    "aria-invalid": Boolean(error),
    ...rest,
  };
  return (
    <div className={`field ${wide ? "wide" : ""}`}>
      <label htmlFor={name}>{label}</label>
      {options ? (
        <select {...props}>
          {options.map((option) => {
            const [value, text] = Array.isArray(option) ? option : [option, option];
            return <option key={value} value={value}>{text}</option>;
          })}
        </select>
      ) : type === "textarea" ? (
        <textarea rows={3} {...props} />
      ) : (
        <input type={type} {...props} />
      )}
      {hint && !error && <small className="muted">{hint}</small>}
      {error && <small className="error-text">{error}</small>}
    </div>
  );
}

export function Details({ items }) {
  return (
    <dl className="details">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
