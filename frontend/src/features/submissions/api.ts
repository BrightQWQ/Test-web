import client from '@/shared/api/client'
import type { Submission, SubmissionCreatePayload, SubmissionUpdatePayload } from './types'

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
  exportXlsx: (taskId: number) =>
    client.get('/submissions/export/xlsx', { params: { task_id: taskId }, responseType: 'blob' }),
  exportHtml: (taskId: number) =>
    client.get('/submissions/export/html', { params: { task_id: taskId }, responseType: 'blob' }),
}
