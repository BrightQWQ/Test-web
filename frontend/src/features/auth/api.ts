import client from '@/shared/api/client'
import type { User, LoginPayload, RegisterPayload, UserCreatePayload } from './types'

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
