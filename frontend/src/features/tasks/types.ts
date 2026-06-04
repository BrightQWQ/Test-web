import type { Zone } from '@/features/zones/types'
import type { TestTemplate } from '@/features/templates/types'

export interface TestTask {
  id: number
  title: string
  description: string | null
  template_id: number
  zone_id: number | null
  status: 'draft' | 'published' | 'closed'
  assignees: number[]
  repeatable: boolean
  deadline: string | null
  created_by: number
  created_at: string
  updated_at: string | null
  template?: TestTemplate
  zone?: Zone
}
