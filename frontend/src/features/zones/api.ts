import client from '@/shared/api/client'
import type { Zone } from './types'

export const zoneApi = {
  list: () => client.get<Zone[]>('/zones'),
  create: (data: Partial<Zone>) => client.post<Zone>('/zones', data),
  update: (id: number, data: Partial<Zone>) => client.put<Zone>(`/zones/${id}`, data),
  delete: (id: number) => client.delete(`/zones/${id}`),
}
