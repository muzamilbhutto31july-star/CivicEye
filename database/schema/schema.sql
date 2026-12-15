-- ============================================
-- CIVICEYE DATABASE SCHEMA
-- PostgreSQL + PostGIS
-- Source: Database.docx (reconciled with SRS FR-09 category list)
-- ============================================
-- Usage:
--   CREATE DATABASE civiceye;
--   \c civiceye
--   \i schema.sql
--   \i seed.sql

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto; -- gen_random_uuid() on older servers

-- ============================================
-- 1. USERS
-- ============================================
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    phone VARCHAR(30),
    city VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    email_verified BOOLEAN DEFAULT FALSE,
    reset_token_hash TEXT,
    reset_token_expires TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 2. ROLES
-- ============================================
CREATE TABLE roles (
    role_id SERIAL PRIMARY KEY,
    role_name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT
);

-- ============================================
-- 3. ORGANIZATIONS
-- ============================================
CREATE TABLE organizations (
    organization_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(200) NOT NULL,
    organization_type VARCHAR(100),
    address TEXT,
    city VARCHAR(100),
    email VARCHAR(255),
    status VARCHAR(30) DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'ACTIVE', 'SUSPENDED')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 4. USER ROLES  (users <-> roles <-> organization)
-- ============================================
CREATE TABLE user_roles (
    user_role_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    role_id INT NOT NULL REFERENCES roles(role_id),
    organization_id UUID REFERENCES organizations(organization_id) ON DELETE CASCADE,
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, role_id, organization_id)
);

-- ============================================
-- 5. DEPARTMENTS
-- ============================================
CREATE TABLE departments (
    department_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(organization_id) ON DELETE CASCADE,
    name VARCHAR(150) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (organization_id, name)
);

-- ============================================
-- 6. CATEGORIES
-- ============================================
CREATE TABLE categories (
    category_id SERIAL PRIMARY KEY,
    category_name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE
);

-- ============================================
-- 7. INCIDENTS  (one real-world problem, many complaints)
-- ============================================
CREATE TABLE incidents (
    incident_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    status VARCHAR(30) DEFAULT 'OPEN'
        CHECK (status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'CLOSED')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 8. COMPLAINTS
-- ============================================
CREATE TABLE complaints (
    complaint_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    reference_number VARCHAR(30) UNIQUE NOT NULL,
    user_id UUID NOT NULL REFERENCES users(user_id),
    category_id INT NOT NULL REFERENCES categories(category_id),
    incident_id UUID REFERENCES incidents(incident_id) ON DELETE SET NULL,
    organization_id UUID REFERENCES organizations(organization_id) ON DELETE SET NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    priority VARCHAR(20) DEFAULT 'MEDIUM'
        CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    status VARCHAR(30) DEFAULT 'SUBMITTED'
        CHECK (status IN ('SUBMITTED', 'UNDER_REVIEW', 'VERIFIED', 'ASSIGNED',
                          'IN_PROGRESS', 'RESOLVED', 'CLOSED', 'REJECTED', 'REOPENED',
                          'WITHDRAWN')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 9. LOCATIONS  (1:1 with complaints, PostGIS geography point)
-- ============================================
CREATE TABLE locations (
    location_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID UNIQUE NOT NULL REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    latitude DOUBLE PRECISION NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude DOUBLE PRECISION NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    address TEXT,
    coordinates GEOGRAPHY(POINT, 4326),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE OR REPLACE FUNCTION update_location_coordinates()
RETURNS TRIGGER AS $$
BEGIN
    NEW.coordinates = ST_SetSRID(ST_MakePoint(NEW.longitude, NEW.latitude), 4326)::geography;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER location_coordinates_trigger
BEFORE INSERT OR UPDATE OF latitude, longitude
ON locations
FOR EACH ROW EXECUTE FUNCTION update_location_coordinates();

-- ============================================
-- 10. COMPLAINT IMAGES
-- ============================================
CREATE TABLE complaint_images (
    image_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID NOT NULL REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    image_url TEXT NOT NULL,
    image_type VARCHAR(30) CHECK (image_type IN ('BEFORE', 'AFTER', 'OTHER')),
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 11. ASSIGNMENTS
-- ============================================
CREATE TABLE assignments (
    assignment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID NOT NULL REFERENCES complaints(complaint_id),
    department_id UUID NOT NULL REFERENCES departments(department_id),
    assigned_to UUID REFERENCES users(user_id),
    assigned_by UUID NOT NULL REFERENCES users(user_id),
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    assignment_status VARCHAR(30) DEFAULT 'ACTIVE'
        CHECK (assignment_status IN ('ACTIVE', 'COMPLETED', 'CANCELLED'))
);

-- ============================================
-- 12. STATUS HISTORY
-- ============================================
CREATE TABLE status_history (
    history_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID NOT NULL REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    changed_by UUID REFERENCES users(user_id) ON DELETE SET NULL,
    old_status VARCHAR(30),
    new_status VARCHAR(30) NOT NULL,
    remarks TEXT,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 13. INTERNAL NOTES  (organization-only remarks, FR-28)
-- ============================================
CREATE TABLE internal_notes (
    note_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID NOT NULL REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    created_by UUID NOT NULL REFERENCES users(user_id),
    body TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_internal_notes_complaint ON internal_notes(complaint_id);

-- ============================================
-- 14. AI ANALYSIS  (advisory results only)
-- ============================================
CREATE TABLE ai_analysis (
    analysis_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID NOT NULL REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    predicted_category VARCHAR(100),
    severity_score NUMERIC(5,2) CHECK (severity_score BETWEEN 0 AND 100),
    duplicate_score NUMERIC(5,2) CHECK (duplicate_score BETWEEN 0 AND 100),
    model_version VARCHAR(100),
    analysis_result JSONB,
    analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 15. FEEDBACK
-- ============================================
CREATE TABLE feedback (
    feedback_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id UUID NOT NULL REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(user_id),
    rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comments TEXT,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (complaint_id, user_id)
);

-- ============================================
-- 16. NOTIFICATIONS
-- ============================================
CREATE TABLE notifications (
    notification_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    complaint_id UUID REFERENCES complaints(complaint_id) ON DELETE SET NULL,
    message TEXT NOT NULL,
    notification_type VARCHAR(50),
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 17. SUBSCRIPTIONS
-- ============================================
CREATE TABLE subscriptions (
    subscription_id SERIAL PRIMARY KEY,
    plan_name VARCHAR(100) UNIQUE NOT NULL,
    price NUMERIC(10,2) DEFAULT 0 CHECK (price >= 0),
    billing_period VARCHAR(30) CHECK (billing_period IN ('MONTHLY', 'YEARLY', 'FREE')),
    max_users INT CHECK (max_users IS NULL OR max_users > 0),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 18. ORGANIZATION SUBSCRIPTIONS
-- ============================================
CREATE TABLE organization_subscriptions (
    org_subscription_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(organization_id),
    subscription_id INT NOT NULL REFERENCES subscriptions(subscription_id),
    subscription_status VARCHAR(30) DEFAULT 'ACTIVE'
        CHECK (subscription_status IN ('ACTIVE', 'EXPIRED', 'CANCELLED')),
    start_date DATE NOT NULL DEFAULT CURRENT_DATE,
    end_date DATE
);

-- ============================================
-- 19. AUDIT LOGS
-- ============================================
CREATE TABLE audit_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(user_id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(100),
    entity_id UUID,
    details JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- INDEXES
-- ============================================
CREATE INDEX idx_complaints_user ON complaints(user_id);
CREATE INDEX idx_complaints_status ON complaints(status);
CREATE INDEX idx_complaints_category ON complaints(category_id);
CREATE INDEX idx_complaints_organization ON complaints(organization_id);
CREATE INDEX idx_complaints_created ON complaints(created_at);
CREATE INDEX idx_complaints_incident ON complaints(incident_id);
CREATE INDEX idx_locations_coordinates ON locations USING GIST(coordinates);
CREATE INDEX idx_assignments_department ON assignments(department_id);
CREATE INDEX idx_assignments_staff ON assignments(assigned_to);
CREATE INDEX idx_status_history_complaint ON status_history(complaint_id);
CREATE INDEX idx_notifications_user ON notifications(user_id);
CREATE INDEX idx_notifications_unread ON notifications(user_id, is_read);
CREATE INDEX idx_images_complaint ON complaint_images(complaint_id);
CREATE INDEX idx_audit_logs_created ON audit_logs(created_at);

-- ============================================
-- HELPER: nearby complaints within a radius (metres)
-- ============================================
CREATE OR REPLACE FUNCTION nearby_complaints(lat double precision, lon double precision, radius_m double precision)
RETURNS TABLE (complaint_id UUID, distance_m double precision) AS $$
    SELECT l.complaint_id, ST_Distance(l.coordinates, ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography)
    FROM locations l
    WHERE ST_DWithin(l.coordinates, ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography, radius_m);
$$ LANGUAGE SQL STABLE;
