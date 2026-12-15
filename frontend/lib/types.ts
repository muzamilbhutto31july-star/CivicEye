export interface RoleInfo {
  role_name: "CITIZEN" | "ORG_ADMIN" | "STAFF" | "SUPER_ADMIN" | string;
  organization_id: string | null;
}

export interface CurrentUser {
  user_id: string;
  full_name: string;
  email: string;
  phone: string | null;
  city: string | null;
  email_verified?: boolean;
  roles: RoleInfo[];
}

export interface Category {
  category_id: number;
  category_name: string;
  description: string | null;
}

export interface ComplaintSummary {
  complaint_id: string;
  reference_number: string;
  title: string;
  status: string;
  priority: string;
  created_at: string | null;
  latitude: number | null;
  longitude: number | null;
  category_name?: string;
}

export interface DuplicateCandidate {
  complaint_id: string;
  reference_number: string;
  title: string;
  status: string;
  score: number;
  verdict: string;
  components: {
    text_similarity: number;
    distance_m: number;
    proximity_score: number;
    category_match: boolean;
    time_score: number;
  };
}

export interface ComplaintDetail {
  complaint_id: string;
  reference_number: string;
  title: string;
  description: string;
  status: string;
  priority: string;
  category_id: number;
  category_name: string;
  incident_id: string | null;
  organization_id: string | null;
  created_at: string | null;
  updated_at: string | null;
  location: { latitude: number; longitude: number; address: string | null } | null;
  is_own: boolean;
  ai: {
    classification: { predicted_category: string; confidence: number; explanation: string };
    severity: { severity_level: string; severity_score: number; explanation: string };
    duplicate_score: number;
    duplicates: DuplicateCandidate[];
  } | null;
  duplicates: DuplicateCandidate[];
  evidence: { image_url: string; image_type: string | null; uploaded_at: string | null }[];
  internal_notes: { note_id: string; body: string; created_by: string; created_at: string | null }[];
  history: { old_status: string | null; new_status: string; remarks: string | null; changed_at: string | null }[];
}

export interface MapPoint {
  reference_number: string;
  title: string;
  category_name: string;
  status: string;
  latitude: number;
  longitude: number;
}

export interface AnalyticsSummary {
  scope: string;
  total: number;
  by_status: Record<string, number>;
  pending: number;
  resolved: number;
  rejected: number;
  reopened: number;
  average_rating: number | null;
  top_categories: { category: string; count: number }[];
}

export interface DepartmentInfo {
  department_id: string;
  organization_id: string;
  name: string;
  description: string | null;
  already_assigned?: boolean;
}

export interface OrganizationInfo {
  organization_id: string;
  name: string;
  organization_type: string | null;
  city: string | null;
  status: string;
  created_at: string;
}

export interface SubscriptionStatus {
  plan_name: string | null;
  billing_period?: string | null;
  subscription_status: string | null;
  max_users: number | null;
  current_users: number;
}

export interface StaffMember {
  user_id: string;
  full_name: string;
  email: string;
  role: string;
  is_active: boolean;
}

export interface NotificationItem {
  notification_id: string;
  message: string;
  type: string | null;
  is_read: boolean;
  created_at: string | null;
}
