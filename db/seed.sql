-- Fictional sample data. Run after schema.sql.
-- Dates are relative to today's date in IST, so "due within 30 days"
-- always has results, whenever you run this.
BEGIN;
TRUNCATE subscription_renewals, asset_assignments, subscriptions, assets, employees RESTART IDENTITY;

INSERT INTO employees (employee_id, employee_name, email, department, employment_status) VALUES
('EMP001', 'Aarav Mehta', 'aarav.mehta@example.com', 'Engineering', 'Active'),
('EMP002', 'Diya Nair', 'diya.nair@example.com', 'Engineering', 'Active'),
('EMP003', 'Kabir Rao', 'kabir.rao@example.com', 'Finance', 'Active'),
('EMP004', 'Isha Kulkarni', 'isha.kulkarni@example.com', 'Operations', 'Active'),
('EMP005', 'Rohan Das', 'rohan.das@example.com', 'Sales', 'Active'),
('EMP006', 'Meera Iyer', 'meera.iyer@example.com', 'Human Resources', 'Inactive');

INSERT INTO assets (asset_code, asset_name, asset_category, brand, model, serial_number, purchase_date, purchase_price,
                    warranty_expiry_date, asset_status, assigned_employee_id, notes) VALUES
('AST-001', 'Engineering Laptop 1', 'Laptop', 'Dell', 'Latitude 5450', 'DL5450-7F3K21', (now() AT TIME ZONE 'Asia/Kolkata')::date - 400, 85000.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 330, 'Assigned', 1, NULL),
('AST-002', 'Engineering Laptop 2', 'Laptop', 'Apple', 'MacBook Air M3', 'MBA-C02XK91', (now() AT TIME ZONE 'Asia/Kolkata')::date - 350, 114900.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 15, 'Assigned', 2, 'Warranty renewal quote requested.'),
('AST-003', 'Finance Desktop', 'Desktop', 'HP', 'ProDesk 400 G9', 'HP400-88213', (now() AT TIME ZONE 'Asia/Kolkata')::date - 720, 58000.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 375, 'Assigned', 3, NULL),
('AST-004', 'Spare Laptop', 'Laptop', 'Lenovo', 'ThinkPad E14', 'LN-E14-55102', (now() AT TIME ZONE 'Asia/Kolkata')::date - 200, 72500.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 530, 'Available', NULL, 'Kept for new joiners.'),
('AST-005', 'Sales Phone', 'Mobile Phone', 'Samsung', 'Galaxy A55', 'SGA55-99120', (now() AT TIME ZONE 'Asia/Kolkata')::date - 340, 38999.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 25, 'Assigned', 5, NULL),
('AST-006', 'Design Monitor', 'Monitor', 'LG', '27UP850', 'LG27-44871', (now() AT TIME ZONE 'Asia/Kolkata')::date - 500, 32000.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 230, 'Available', NULL, NULL),
('AST-007', 'Office Router', 'Networking Equipment', 'Cisco', 'RV345', 'CSC-RV345-01', (now() AT TIME ZONE 'Asia/Kolkata')::date - 700, 27500.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 9, 'Available', NULL, 'Primary office router.'),
('AST-008', 'Core Switch', 'Networking Equipment', 'TP-Link', 'TL-SG3428', 'TPL-SG-70311', (now() AT TIME ZONE 'Asia/Kolkata')::date - 150, 18999.50, (now() AT TIME ZONE 'Asia/Kolkata')::date + 945, 'Under Maintenance', NULL, 'Port 12 fault, sent for service.'),
('AST-009', 'Wireless Headset', 'Accessories', 'Jabra', 'Evolve2 40', 'JBR-EV2-6620', (now() AT TIME ZONE 'Asia/Kolkata')::date - 100, 9500.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 630, 'Assigned', 4, NULL),
('AST-010', 'Old Desktop', 'Desktop', 'Acer', 'Veriton M200', 'ACR-M200-1189', (now() AT TIME ZONE 'Asia/Kolkata')::date - 1600, 35000.00, (now() AT TIME ZONE 'Asia/Kolkata')::date - 505, 'Retired', NULL, 'Scheduled for disposal.'),
('AST-011', 'Conference Camera', 'Other', 'Logitech', 'Rally Bar Mini', 'LOG-RBM-3301', (now() AT TIME ZONE 'Asia/Kolkata')::date - 60, 210000.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 1035, 'Available', NULL, NULL),
('AST-012', 'Docking Station', 'Accessories', 'Dell', 'WD19S', 'DLWD19-2207', (now() AT TIME ZONE 'Asia/Kolkata')::date - 340, 14500.00, (now() AT TIME ZONE 'Asia/Kolkata')::date + 28, 'Available', NULL, NULL);

INSERT INTO asset_assignments (asset_id, employee_id, assigned_at)
SELECT id, assigned_employee_id, (purchase_date + 1)::timestamptz FROM assets WHERE assigned_employee_id IS NOT NULL;

INSERT INTO subscriptions (subscription_name, service_provider, subscription_category, subscription_cost, billing_cycle,
                           subscription_start_date, next_renewal_date, total_licenses, used_licenses,
                           subscription_status, auto_renewal, notes) VALUES
('Google Workspace', 'Google', 'Productivity Software', 10000.00, 'Monthly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 500, (now() AT TIME ZONE 'Asia/Kolkata')::date + 6, 25, 22, 'Active', TRUE, NULL),
('GitHub Team', 'GitHub', 'Developer Tools', 24000.00, 'Yearly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 300, (now() AT TIME ZONE 'Asia/Kolkata')::date + 65, 20, 12, 'Active', TRUE, NULL),
('Cloud Hosting', 'Amazon Web Services', 'Cloud Infrastructure', 30000.00, 'Quarterly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 420, (now() AT TIME ZONE 'Asia/Kolkata')::date + 18, 10, 7, 'Active', TRUE, 'Production and staging servers.'),
('AI API Access', 'OpenAI', 'Artificial Intelligence', 8500.00, 'Monthly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 180, (now() AT TIME ZONE 'Asia/Kolkata')::date + 2, 10, 4, 'Active', FALSE, 'Review usage before renewing.'),
('CRM Platform', 'Zoho', 'Productivity Software', 45000.00, 'Half-Yearly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 260, (now() AT TIME ZONE 'Asia/Kolkata')::date + 100, 15, 6, 'Active', FALSE, NULL),
('Company Domain', 'GoDaddy', 'Domain and Hosting', 1499.00, 'Yearly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 340, (now() AT TIME ZONE 'Asia/Kolkata')::date + 25, 1, 1, 'Active', TRUE, NULL),
('Team Chat', 'Slack', 'Communication', 18000.00, 'Quarterly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 200, (now() AT TIME ZONE 'Asia/Kolkata')::date + 70, 30, 28, 'Active', TRUE, NULL),
('Endpoint Security', 'CrowdStrike', 'Security', 96000.00, 'Yearly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 330, (now() AT TIME ZONE 'Asia/Kolkata')::date + 35, 40, 18, 'Active', FALSE, NULL),
('Project Tracker', 'Atlassian', 'Developer Tools', 6000.00, 'Monthly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 400, (now() AT TIME ZONE 'Asia/Kolkata')::date - 40, 15, 5, 'Cancelled', FALSE, 'Moved to another tool.'),
('Email Marketing', 'Mailchimp', 'Communication', 4200.00, 'Monthly', (now() AT TIME ZONE 'Asia/Kolkata')::date - 380, (now() AT TIME ZONE 'Asia/Kolkata')::date - 15, 5, 2, 'Expired', FALSE, NULL);

COMMIT;
