-- ============================================
-- CIVICEYE REFERENCE DATA
-- Run after schema.sql. Demo accounts are created by
-- backend/app/core/seed.py instead, because password hashes
-- must be generated with bcrypt.
-- ============================================

INSERT INTO roles (role_name, description) VALUES
('CITIZEN', 'Can submit and track complaints'),
('ORG_ADMIN', 'Can manage an organization'),
('STAFF', 'Can handle assigned complaints'),
('SUPER_ADMIN', 'Can manage the entire platform');

-- Categories aligned with SRS FR-09
INSERT INTO categories (category_name, description) VALUES
('Road Damage', 'Damaged roads and potholes'),
('Garbage Accumulation', 'Overflowing or uncollected garbage'),
('Water Supply', 'Water availability, leakage and supply problems'),
('Drainage and Sewage', 'Blocked drainage and sewage problems'),
('Streetlight Failure', 'Broken or missing streetlights'),
('Open Manholes', 'Uncovered or dangerous manholes'),
('Public Property Damage', 'Damage to public facilities and property'),
('Other', 'Other public problems');

INSERT INTO subscriptions (plan_name, price, billing_period, max_users) VALUES
('Free Pilot', 0, 'FREE', 5),
('Starter', 0, 'MONTHLY', 20),
('Professional', 0, 'MONTHLY', 100),
('Enterprise', 0, 'YEARLY', NULL);
