import type { User } from '@/features/auth/types'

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

export interface SubmissionCreatePayload {
  task_id: number
  data: Record<string, any>
  status?: 'draft' | 'submitted'
}

export interface SubmissionUpdatePayload {
  data?: Record<string, any>
  status?: 'draft' | 'submitted'
}
