export interface AIAttachment {
  url: string
  type: string
}

export interface AIGenerationRequest {
  prompt: string
  system_prompt?: string
  attachments?: AIAttachment[]
}

export interface AIGenerationResponse {
  status: string
  job_id: string
  message: string
}

export interface AIGenerationResult {
  content: string
  model: string
}

export interface AIGenerationStatus {
  job_id: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  progress: number
  result?: AIGenerationResult
  error?: string
}

export interface LyriaGeneratePayload {
  song_name: string
  model: string
  output_format: string
  prompt: string
}

export interface LyriaStatusResponse {
  job_id: string
  status: string
  progress: number
  result?: { audio_url: string; text?: string }
  error?: string
}
