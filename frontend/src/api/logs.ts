import api from './index'

export interface LogItem {
  id: string
  level: string
  category: string
  message: string
  detail?: any
  user_id?: string
  created_at: string
}

export interface LogListResult {
  items: LogItem[]
  total: number
  page: number
  page_size: number
}

export interface LogFilters {
  categories: string[]
  levels: string[]
}

export const getLogs = async (
  page: number = 1,
  pageSize: number = 50,
  level?: string,
  category?: string,
): Promise<LogListResult> => {
  const params: any = { page, page_size: pageSize }
  if (level) params.level = level
  if (category) params.category = category
  const res = await api.get('/logs', { params })
  return res.data?.data || { items: [], total: 0, page, page_size: pageSize }
}

export const getLogFilters = async (): Promise<LogFilters> => {
  const res = await api.get('/logs/filters')
  return res.data?.data || { categories: [], levels: [] }
}

export const clearLogs = async (beforeDays: number = 30): Promise<void> => {
  await api.delete('/logs', { params: { before_days: beforeDays } })
}
