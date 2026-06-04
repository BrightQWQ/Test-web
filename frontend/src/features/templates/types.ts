export interface TestTemplate {
  id: number
  name: string
  description: string | null
  schema: Record<string, any>
  ui_schema: Record<string, any> | null
  preset_media: { url: string; type: string; filename: string } | null
  version: number
  created_by: number
  created_at: string
  updated_at: string | null
}
