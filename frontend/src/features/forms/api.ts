import client from '@/shared/api/client'
import type { UploadResponse, DashboardStats } from './types'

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
