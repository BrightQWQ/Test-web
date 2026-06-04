import client from '@/shared/api/client'
import type { TestTemplate } from './types'

export const templateApi = {
  list: () => client.get<TestTemplate[]>('/templates'),
  get: (id: number) => client.get<TestTemplate>(`/templates/${id}`),
  create: (data: Partial<TestTemplate>) => client.post<TestTemplate>('/templates', data),
  update: (id: number, data: Partial<TestTemplate>) =>
    client.put<TestTemplate>(`/templates/${id}`, data),
  delete: (id: number) => client.delete(`/templates/${id}`),
}
