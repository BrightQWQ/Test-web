export interface User {
  id: number
  email: string
  name: string
  role: 'admin' | 'tester' | 'viewer'
  created_at: string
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
