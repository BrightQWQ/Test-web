export interface User {
  id: number
  email: string
  name: string
  role: 'admin' | 'tester' | 'viewer'
  created_at: string
}

export interface TestTemplate {
  id: number
  name: string
  description: string | null
  schema: Record<string, any>
  ui_schema: Record<string, any> | null
  preset_media: { url: string; type: string; filename: string } | null
  version: number
  created_by: number
  created_at: string
  updated_at: string | null
}

export interface Zone {
  id: number
  name: string
  description: string | null
  created_at: string
  updated_at: string | null
}

export interface TestTask {
  id: number
  title: string
  description: string | null
  template_id: number
  zone_id: number | null
  status: 'draft' | 'published' | 'closed'
  assignees: number[]
  repeatable: boolean
  deadline: string | null
  created_by: number
  created_at: string
  updated_at: string | null
  template?: TestTemplate
  zone?: Zone
}

export interface SubmissionFile {
  id: number
  url: string
  type: string
  filename: string | null
  created_at: string
}

export interface SubmissionFieldValue {
  id: number
  submission_id: number
  field_key: string
  field_label: string | null
  field_type: string
  field_value: string | null
  created_at: string
}

export interface Submission {
  id: number
  task_id: number
  user_id: number
  data: Record<string, any>
  status: 'draft' | 'submitted'
  created_at: string
  updated_at: string | null
  user?: User
  files: SubmissionFile[]
  field_values: SubmissionFieldValue[]
}

export interface UploadResponse {
  url: string
  filename: string
  type: string
}

export interface DashboardStats {
  total_tasks: number
  total_submissions: number
  total_templates: number
  recent_tasks: TestTask[]
  recent_submissions: Submission[]
}

export interface LoginPayload {
  email: string
  password: string
}

export interface RegisterPayload {
  email: string
  name: string
  password: string
}

export interface UserCreatePayload {
  email: string
  name: string
  password: string
  role: string
}

export interface ApiError {
  detail: string
}

export interface SubmissionCreatePayload {
  task_id: number
  data: Record<string, any>
  status?: 'draft' | 'submitted'
}

export interface SubmissionUpdatePayload {
  data?: Record<string, any>
  status?: 'draft' | 'submitted'
}

// ============= AI Generation =============
export interface AIAttachment {
  url: string
  type: string
}

export interface AIGenerationRequest {
  prompt: string
  system_prompt?: string
  attachments?: AIAttachment[]
}

export interface AIGenerationResponse {
  status: string
  job_id: string
  message: string
}

export interface AIGenerationResult {
  content: string
  model: string
}

export interface AIGenerationStatus {
  job_id: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  progress: number
  result?: AIGenerationResult
  error?: string
}

export interface LyriaGeneratePayload {
  song_name: string
  model: string
  output_format: string
  prompt: string
}

export interface LyriaStatusResponse {
  job_id: string
  status: string
  progress: number
  result?: { audio_url: string; text?: string }
  error?: string
}
