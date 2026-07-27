import api from './index'
import type { ApiResponse } from '@/types'

export interface PluginMeta {
  key: string
  name: string
  version: string
  author: string | null
  description: string | null
  homepage: string | null
  logo_url: string | null
  requires_credentials: boolean
  default_base_url: string | null
  config_fields: PluginConfigField[]
}

export interface PluginConfigField {
  key: string
  label: string
  type: string
  required: boolean
  default: any
  placeholder: string | null
  help_text: string | null
  options: { label: string; value: string }[] | null
}

export interface PluginBinding {
  id: string
  plugin_key: string
  plugin_name: string | null
  logo_url: string | null
  display_name: string | null
  base_url: string | null
  username: string | null
  has_password: boolean
  config: Record<string, any>
  is_enabled: boolean
  has_session: boolean
  has_catalog: boolean
  session_expires_at: string | null
  last_error: string | null
  last_sync_at: string | null
  created_at: string
  updated_at: string
}

export interface PluginBindingCreate {
  plugin_key: string
  display_name?: string | null
  base_url?: string | null
  username?: string | null
  password?: string | null
  config?: Record<string, any>
  is_enabled?: boolean
}

export interface PluginBindingUpdate {
  display_name?: string | null
  base_url?: string | null
  username?: string | null
  password?: string | null
  config?: Record<string, any>
  is_enabled?: boolean | null
}

export interface SyncResult {
  binding_id: string
  course_count: number
  lesson_count: number
  courses: any[]
}

// ── 插件元数据 ──────────────────────────────────────────────

export const listPlugins = async (): Promise<PluginMeta[]> => {
  const response: ApiResponse<{ items: PluginMeta[]; total: number }> = await api.get('/plugins')
  return response.data.items
}

// ── 绑定 CRUD ───────────────────────────────────────────────

export const listBindings = async (): Promise<{ items: PluginBinding[]; total: number }> => {
  const response: ApiResponse<{ items: PluginBinding[]; total: number }> = await api.get('/plugin-bindings')
  return response.data
}

export const getBinding = async (id: string): Promise<PluginBinding> => {
  const response: ApiResponse<PluginBinding> = await api.get(`/plugin-bindings/${id}`)
  return response.data
}

export const createBinding = async (data: PluginBindingCreate): Promise<PluginBinding> => {
  const response: ApiResponse<PluginBinding> = await api.post('/plugin-bindings', data)
  return response.data
}

export const updateBinding = async (id: string, data: PluginBindingUpdate): Promise<PluginBinding> => {
  const response: ApiResponse<PluginBinding> = await api.put(`/plugin-bindings/${id}`, data)
  return response.data
}

export const deleteBinding = async (id: string): Promise<void> => {
  await api.delete(`/plugin-bindings/${id}`)
}

// ── 操作 ─────────────────────────────────────────────────────

export const testBinding = async (id: string): Promise<{ success: boolean; message: string }> => {
  const response: ApiResponse<{ success: boolean; message: string }> = await api.post(`/plugin-bindings/${id}/test`)
  return response.data
}

export const syncBinding = async (id: string): Promise<SyncResult> => {
  const response: ApiResponse<SyncResult> = await api.post(`/plugin-bindings/${id}/sync`)
  return response.data
}
