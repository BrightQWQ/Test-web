/** 判断是否为文件字段值 */
export function isFileValue(value: any): boolean {
  return value && typeof value === 'object' && value.url && value.type
}

/** 判断是否为视频剪辑字段值 */
export function isVideoEditorValue(value: any): boolean {
  return value && typeof value === 'object' && value.video && value.video.url && value.video.type
}

/** 判断是否为 AI 对话数据（支持单条对象或数组） */
export function isAIResponse(value: any): boolean {
  if (!value || typeof value !== 'object') return false
  if (Array.isArray(value)) {
    return value.length > 0 && value.every(
      (item) => item && typeof item === 'object' && 'prompt' in item && 'response' in item
    )
  }
  return 'prompt' in value && 'response' in value
}

/** 统一转为数组格式 */
export function aiMessages(value: any): { prompt: string; response: string; model: string }[] {
  if (Array.isArray(value)) return value
  if (value && 'prompt' in value) return [value]
  return []
}

/** 判断是否为 chat 格式消息 */
export function isChatMessages(value: any): boolean {
  return Array.isArray(value) && value.length > 0 && value.every(
    (item) => item && typeof item === 'object' && 'user' in item && 'ai' in item
  )
}

/** 判断是否为 Lyria 生成结果 */
export function isLyriaValue(value: any): boolean {
  return value && typeof value === 'object' && !Array.isArray(value) && (
    'song_name' in value || 'model' in value || 'output_format' in value || 'prompt' in value || 'audio_url' in value || 'versions' in value
  )
}

/** 相对 URL 转完整 URL */
export function fullUrl(url: string): string {
  if (!url) return ''
  return url.startsWith('http') ? url : window.location.origin + url
}

/** 根据 MIME 类型返回文件图标 */
export function fileIcon(type: string): string {
  if (!type) return '📄'
  if (type.startsWith('audio/')) return '🔊'
  if (type.startsWith('video/')) return '🎬'
  if (type.startsWith('image/')) return '🖼️'
  return '📄'
}

/** 秒数转 mm:ss */
export function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

/** 简单值格式化 */
export function formatSimpleValue(value: any): string {
  if (value === null || value === undefined) return ''
  if (typeof value === 'string') return value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) return value.map(formatSimpleValue).join(', ')
  return JSON.stringify(value)
}

/** 卡片预览：将字段值格式化为短文本 */
export function formatPreviewValue(value: any): string {
  if (value === null || value === undefined) return '-'
  if (typeof value === 'string') {
    return value.length > 20 ? value.slice(0, 20) + '...' : value
  }
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) {
    if (value.length === 0) return '[]'
    return `[${value.length} 项]`
  }
  if (typeof value === 'object') {
    if (value.url) return value.filename || '文件'
    if (value.response) return value.response.slice(0, 20) + '...'
    return `{${Object.keys(value).length} 个字段}`
  }
  return String(value)
}
