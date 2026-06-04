import client from '@/shared/api/client'
import type { TestTask } from './types'

export const taskApi = {
  list: () => client.get<TestTask[]>('/tasks'),
  get: (id: number) => client.get<TestTask>(`/tasks/${id}`),
  create: (data: Partial<TestTask>) => client.post<TestTask>('/tasks', data),
  update: (id: number, data: Partial<TestTask>) =>
    client.put<TestTask>(`/tasks/${id}`, data),
  delete: (id: number) => client.delete(`/tasks/${id}`),
}
