-- Smart IT Asset & Subscription Management System (PostgreSQL 14+)
-- Running this file drops and recreates every table.

DROP TABLE IF EXISTS subscription_renewals, asset_assignments, subscriptions, assets, employees CASCADE;

CREATE TABLE employees (
    id                INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    employee_id       VARCHAR(30)  NOT NULL,
    employee_name     VARCHAR(120) NOT NULL,
    email             VARCHAR(254) NOT NULL,
    department        VARCHAR(80)  NOT NULL,
    employment_status VARCHAR(10)  NOT NULL DEFAULT 'Active'
                      CHECK (employment_status IN ('Active', 'Inactive')),
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ  NOT NULL DEFAULT now()
);
-- Unique regardless of letter case: "A@x.com" and "a@x.com" are the same person.
CREATE UNIQUE INDEX uq_employees_employee_id ON employees (lower(employee_id));
CREATE UNIQUE INDEX uq_employees_email       ON employees (lower(email));
CREATE INDEX ix_employees_department         ON employees (department);

CREATE TABLE assets (
    id                   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    asset_code           VARCHAR(30)   NOT NULL,
    asset_name           VARCHAR(150)  NOT NULL,
    asset_category       VARCHAR(30)   NOT NULL
        CHECK (asset_category IN ('Laptop', 'Desktop', 'Mobile Phone', 'Monitor',
                                  'Networking Equipment', 'Accessories', 'Other')),
    brand                VARCHAR(80)   NOT NULL,
    model                VARCHAR(100)  NOT NULL,
    serial_number        VARCHAR(100)  NOT NULL,
    purchase_date        DATE          NOT NULL,
    purchase_price       NUMERIC(12,2) NOT NULL CHECK (purchase_price > 0),
    warranty_expiry_date DATE          NOT NULL,
    asset_status         VARCHAR(20)   NOT NULL DEFAULT 'Available'
        CHECK (asset_status IN ('Available', 'Assigned', 'Under Maintenance', 'Retired')),
    assigned_employee_id INTEGER REFERENCES employees (id) ON DELETE RESTRICT,
    notes                TEXT,
    created_at           TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT ck_assets_warranty_after_purchase CHECK (warranty_expiry_date >= purchase_date),
    -- An asset has an assignee if, and only if, its status is 'Assigned'.
    CONSTRAINT ck_assets_assignment_matches_status
        CHECK ((asset_status = 'Assigned') = (assigned_employee_id IS NOT NULL))
);
CREATE UNIQUE INDEX uq_assets_asset_code    ON assets (lower(asset_code));
CREATE UNIQUE INDEX uq_assets_serial_number ON assets (lower(serial_number));
CREATE INDEX ix_assets_category             ON assets (asset_category);
CREATE INDEX ix_assets_status               ON assets (asset_status);
CREATE INDEX ix_assets_assigned_employee    ON assets (assigned_employee_id);
CREATE INDEX ix_assets_warranty_expiry      ON assets (warranty_expiry_date);

CREATE TABLE subscriptions (
    id                      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subscription_name       VARCHAR(150)  NOT NULL,
    service_provider        VARCHAR(120)  NOT NULL,
    subscription_category   VARCHAR(30)   NOT NULL
        CHECK (subscription_category IN ('Productivity Software', 'Cloud Infrastructure',
               'Artificial Intelligence', 'Developer Tools', 'Security',
               'Domain and Hosting', 'Communication', 'Other')),
    subscription_cost       NUMERIC(12,2) NOT NULL CHECK (subscription_cost > 0),
    billing_cycle           VARCHAR(12)   NOT NULL
        CHECK (billing_cycle IN ('Monthly', 'Quarterly', 'Half-Yearly', 'Yearly')),
    subscription_start_date DATE          NOT NULL,
    next_renewal_date       DATE          NOT NULL,
    total_licenses          INTEGER       NOT NULL CHECK (total_licenses > 0),
    used_licenses           INTEGER       NOT NULL DEFAULT 0 CHECK (used_licenses >= 0),
    subscription_status     VARCHAR(10)   NOT NULL DEFAULT 'Active'
        CHECK (subscription_status IN ('Active', 'Expired', 'Cancelled')),
    auto_renewal            BOOLEAN       NOT NULL DEFAULT FALSE,
    notes                   TEXT,
    created_at              TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT ck_subscriptions_licenses CHECK (used_licenses <= total_licenses),
    CONSTRAINT ck_subscriptions_renewal_after_start
        CHECK (next_renewal_date >= subscription_start_date)
);
CREATE INDEX ix_subscriptions_status        ON subscriptions (subscription_status);
CREATE INDEX ix_subscriptions_category      ON subscriptions (subscription_category);
CREATE INDEX ix_subscriptions_billing_cycle ON subscriptions (billing_cycle);
CREATE INDEX ix_subscriptions_next_renewal  ON subscriptions (next_renewal_date);

-- Additional table: who held which asset, and when.
CREATE TABLE asset_assignments (
    id            INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    asset_id      INTEGER     NOT NULL REFERENCES assets (id) ON DELETE CASCADE,
    employee_id   INTEGER     NOT NULL REFERENCES employees (id) ON DELETE RESTRICT,
    assigned_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    unassigned_at TIMESTAMPTZ
);
CREATE INDEX ix_asset_assignments_asset ON asset_assignments (asset_id);
-- At most one open assignment per asset.
CREATE UNIQUE INDEX uq_asset_assignments_open
    ON asset_assignments (asset_id) WHERE unassigned_at IS NULL;

-- Additional table: every renewal performed, with the cost at that time.
CREATE TABLE subscription_renewals (
    id                    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subscription_id       INTEGER       NOT NULL REFERENCES subscriptions (id) ON DELETE CASCADE,
    previous_renewal_date DATE          NOT NULL,
    new_renewal_date      DATE          NOT NULL,
    cost                  NUMERIC(12,2) NOT NULL,
    billing_cycle         VARCHAR(12)   NOT NULL,
    renewed_at            TIMESTAMPTZ   NOT NULL DEFAULT now()
);
CREATE INDEX ix_subscription_renewals_subscription ON subscription_renewals (subscription_id);
