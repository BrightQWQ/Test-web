import client from '@/shared/api/client'
import type { AIGenerationRequest, AIGenerationResponse, AIGenerationStatus, LyriaGeneratePayload, LyriaStatusResponse } from './types'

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
