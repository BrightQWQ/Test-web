import { isFileValue, isVideoEditorValue, fullUrl } from './valueHelpers'

export function formatDate(date: string | Date): string {
  const d = typeof date === 'string' ? new Date(date) : date
  return d.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

function formatCell(v: any): string {
  if (v === null || v === undefined) return ''
  if (typeof v === 'boolean') return v ? '是' : '否'
  if (typeof v === 'string') return v
  if (typeof v === 'number') return String(v)
  if (Array.isArray(v)) return v.map(formatCell).join(', ')
  if (typeof v === 'object') {
    if (isFileValue(v) && v.type?.startsWith('video/')) {
      return fullUrl(v.url)
    }
    if (isVideoEditorValue(v) && v.video?.type?.startsWith('video/')) {
      return fullUrl(v.video.url)
    }
    return JSON.stringify(v)
  }
  return String(v)
}

/** 判断值是否为空（空字符串、null、undefined、空数组） */
function isEmptyValue(v: any): boolean {
  if (v === null || v === undefined || v === '') return true
  if (Array.isArray(v) && v.length === 0) return true
  return false
}

export function exportToCSV(data: Record<string, any>[], filename: string) {
  if (data.length === 0) return

  // 收集所有出现过的非空字段名，过滤函数和空值
  const allKeys = new Set<string>()
  const cleaned = data.map((row) => {
    const clean: Record<string, string> = {}
    for (const [k, v] of Object.entries(row)) {
      if (typeof v === 'function') continue
      if (isEmptyValue(v)) continue
      allKeys.add(k)
      clean[k] = formatCell(v)
    }
    return clean
  })

  const headers = Array.from(allKeys)
  const rows = cleaned.map((row) =>
    headers
      .map((h) => {
        const str = (row[h] ?? '').replace(/"/g, '""')
        return `"${str}"`
      })
      .join(',')
  )

  const bom = '﻿'
  const csv = [bom + headers.join(','), ...rows].join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = filename
  link.click()
  URL.revokeObjectURL(link.href)
}
