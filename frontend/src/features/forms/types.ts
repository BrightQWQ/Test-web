export interface UploadResponse {
  url: string
  filename: string
  type: string
}

export interface DashboardStats {
  total_tasks: number
  total_submissions: number
  total_templates: number
  published_tasks: number
  completed_tasks: number
  recent_tasks: import('@/features/tasks/types').TestTask[]
  recent_submissions: import('@/features/submissions/types').Submission[]
}
