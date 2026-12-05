export type UserRole = 'SUPER_ADMIN' | 'PLACEMENT_OFFICER' | 'STUDENT' | 'RECRUITER';

export type User = {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role: UserRole;
  phone: string;
  avatar_url: string;
  is_verified: boolean;
  is_active: boolean;
  created_at: string;
};

export type Skill = {
  id: number;
  name: string;
  category: string;
  description: string;
};

export type StudentSkill = {
  id: number;
  student: number;
  skill: number;
  skill_name: string;
  skill_category: string;
  proficiency: 'BEGINNER' | 'INTERMEDIATE' | 'ADVANCED' | 'EXPERT';
  years_experience: string;
  verified: boolean;
};

export type StudentProfile = {
  id: number;
  user: User;
  roll_number: string;
  department: string;
  graduation_year: number;
  cgpa: string;
  backlogs: number;
  tenth_percentage: string;
  twelfth_percentage: string;
  is_academic_verified: boolean;
  academic_verification_status: 'PENDING' | 'VERIFIED' | 'REJECTED';
  requested_roll_number: string;
  requested_department: string;
  requested_graduation_year: number | null;
  headline: string;
  career_goal: string;
  bio: string;
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
  placement_status: 'UNPLACED' | 'INTERVIEWING' | 'PLACED' | 'OPTED_OUT';
  student_skills: StudentSkill[];
};

export type RecruiterProfile = {
  id: number;
  user: User;
  company: number | null;
  company_name: string;
  designation: string;
  work_email: string;
  is_approved: boolean;
};

export type Company = {
  id: number;
  name: string;
  industry: string;
  website: string;
  location: string;
  description: string;
  logo_url: string;
  tier: 'TIER_1' | 'TIER_2' | 'TIER_3';
  is_verified: boolean;
  open_jobs_count: number;
};

export type JobEligibility = {
  is_eligible: boolean;
  reasons: string[];
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  missing_mandatory: string[];
};

export type JobRequirement = {
  id: number;
  skill: number;
  skill_name: string;
  is_mandatory: boolean;
  min_proficiency: string;
  weight: number;
};

export type Job = {
  id: number;
  company: number;
  company_name: string;
  company_tier: string;
  drive: number | null;
  drive_title: string;
  title: string;
  job_type: 'FULL_TIME' | 'INTERNSHIP' | 'INTERNSHIP_PPO';
  location: string;
  ctc_lpa: string;
  min_cgpa: string;
  max_backlogs: number;
  eligible_departments: string[];
  openings: number;
  description: string;
  responsibilities: string;
  application_deadline: string;
  status: 'DRAFT' | 'OPEN' | 'CLOSED';
  requirements: JobRequirement[];
  applications_count: number;
  eligibility: JobEligibility | null;
  has_applied: boolean;
  created_at: string;
};

export type PlacementDrive = {
  id: number;
  title: string;
  company: number;
  company_name: string;
  description: string;
  drive_date: string;
  registration_deadline: string;
  venue: string;
  mode: 'ON_CAMPUS' | 'VIRTUAL' | 'HYBRID';
  min_cgpa: string;
  max_backlogs: number;
  eligible_departments: string[];
  status: 'UPCOMING' | 'ONGOING' | 'COMPLETED' | 'CANCELLED';
  jobs_count: number;
};

export type Resume = {
  id: number;
  student: number;
  student_name: string;
  roll_number: string;
  title: string;
  file: string | null;
  file_url: string;
  extracted_text: string;
  is_primary: boolean;
  ats_score: number | null;
  uploaded_at: string;
};

export type InterviewResult = {
  id: number;
  interview: number;
  outcome: 'PASS' | 'FAIL' | 'ON_HOLD';
  technical_score: string;
  communication_score: string;
  problem_solving_score: string;
  feedback: string;
  evaluated_at: string;
};

export type Interview = {
  id: number;
  application: number;
  student_name: string;
  roll_number: string;
  job_title: string;
  company_name: string;
  round_type: string;
  scheduled_at: string;
  duration_minutes: number;
  meeting_link_or_venue: string;
  interviewer_name: string;
  status: 'SCHEDULED' | 'COMPLETED' | 'RESCHEDULED' | 'CANCELLED';
  notes: string;
  result?: InterviewResult;
};

export type Application = {
  id: number;
  student: number;
  student_name: string;
  student_email: string;
  roll_number: string;
  student_cgpa: string;
  student_department: string;
  job: number;
  job_title: string;
  company_name: string;
  ctc_lpa: string;
  resume: number | null;
  cover_note: string;
  status:
    | 'APPLIED'
    | 'UNDER_REVIEW'
    | 'SHORTLISTED'
    | 'INTERVIEW_SCHEDULED'
    | 'OFFERED'
    | 'ACCEPTED'
    | 'REJECTED'
    | 'WITHDRAWN';
  match_score: string;
  reviewer_notes: string;
  interviews: Interview[];
  applied_at: string;
  updated_at: string;
};

export type NotificationItem = {
  id: number;
  title: string;
  message: string;
  category: string;
  action_url: string;
  is_read: boolean;
  email_sent: boolean;
  created_at: string;
};

export type AnalyticsOverview = {
  kpis: {
    total_students: number;
    placed_students: number;
    interviewing_students: number;
    placement_rate: number;
    total_companies: number;
    open_jobs: number;
    total_applications: number;
    upcoming_drives: number;
    avg_ctc_lpa: number;
    highest_ctc_lpa: number;
  };
  application_pipeline: Array<{ status: string; count: number }>;
  department_stats: Array<{ department: string; total: number; placed: number; avg_cgpa: number }>;
  top_companies: Array<{ name: string; applications: number; jobs: number; tier: string }>;
  monthly_trend: Array<{ month: string; applications: number }>;
};
