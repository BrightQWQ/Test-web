import client from './client'
import type {
  User,
  UserCreatePayload,
  TestTemplate,
  TestTask,
  Submission,
  SubmissionCreatePayload,
  SubmissionUpdatePayload,
  Zone,
  LoginPayload,
  RegisterPayload,
  UploadResponse,
  DashboardStats,
  AIGenerationRequest,
  AIGenerationResponse,
  AIGenerationStatus,
  LyriaGeneratePayload,
  LyriaStatusResponse,
} from '@/types'

export const authApi = {
  login: (data: LoginPayload) =>
    client.post<{ access_token: string; token_type: string }>('/auth/login', data),
  register: (data: RegisterPayload) =>
    client.post<{ access_token: string; token_type: string }>('/auth/register', data),
  me: () => client.get<User>('/auth/me'),
}

export const userApi = {
  list: () => client.get<User[]>('/users'),
  create: (data: UserCreatePayload) => client.post<User>('/users', data),
  delete: (id: number) => client.delete(`/users/${id}`),
}

export const templateApi = {
  list: () => client.get<TestTemplate[]>('/templates'),
  get: (id: number) => client.get<TestTemplate>(`/templates/${id}`),
  create: (data: Partial<TestTemplate>) => client.post<TestTemplate>('/templates', data),
  update: (id: number, data: Partial<TestTemplate>) =>
    client.put<TestTemplate>(`/templates/${id}`, data),
  delete: (id: number) => client.delete(`/templates/${id}`),
}

export const taskApi = {
  list: () => client.get<TestTask[]>('/tasks'),
  get: (id: number) => client.get<TestTask>(`/tasks/${id}`),
  create: (data: Partial<TestTask>) => client.post<TestTask>('/tasks', data),
  update: (id: number, data: Partial<TestTask>) =>
    client.put<TestTask>(`/tasks/${id}`, data),
  delete: (id: number) => client.delete(`/tasks/${id}`),
}

export const submissionApi = {
  list: (taskId?: number) =>
    client.get<Submission[]>('/submissions', { params: taskId !== undefined ? { task_id: taskId } : {} }),
  getMine: (taskId: number) =>
    client.get<Submission>(`/submissions/task/${taskId}/mine`),
  create: (data: SubmissionCreatePayload) =>
    client.post<Submission>('/submissions', data),
  update: (id: number, data: SubmissionUpdatePayload) =>
    client.put<Submission>(`/submissions/${id}`, data),
  delete: (id: number) =>
    client.delete(`/submissions/${id}`),
  deleteAll: () =>
    client.delete('/submissions'),
}

export const uploadApi = {
  upload: (file: File, onProgress?: (percent: number) => void) => {
    const formData = new FormData()
    formData.append('file', file)
    return client.post<UploadResponse>('/upload', formData, {
      headers: { 'Content-Type': undefined },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
          onProgress(percent)
        }
      },
    })
  },
}

export const statsApi = {
  dashboard: () => client.get<DashboardStats>('/stats/dashboard'),
}

export const zoneApi = {
  list: () => client.get<Zone[]>('/zones'),
  create: (data: Partial<Zone>) => client.post<Zone>('/zones', data),
  update: (id: number, data: Partial<Zone>) => client.put<Zone>(`/zones/${id}`, data),
  delete: (id: number) => client.delete(`/zones/${id}`),
}

export const aiApi = {
  generate: (data: AIGenerationRequest) =>
    client.post<AIGenerationResponse>('/ai/generate', data),
  getStatus: (jobId: string) =>
    client.get<AIGenerationStatus>(`/ai/status/${jobId}`),
}

export const geminiApi = {
  generate: (data: AIGenerationRequest) =>
    client.post<AIGenerationResponse>('/gemini/generate', data),
  getStatus: (jobId: string) =>
    client.get<AIGenerationStatus>(`/gemini/status/${jobId}`),
}

export const lyriaApi = {
  generate: (data: LyriaGeneratePayload) =>
    client.post<{ job_id: string }>('/lyria/generate', data),
  getStatus: (jobId: string) =>
    client.get<LyriaStatusResponse>(`/lyria/status/${jobId}`),
}
