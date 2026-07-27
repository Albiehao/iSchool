import api from './index'
import type { WebDAVSource, WebDAVSourceCreate, WebDAVSourceUpdate, WebDAVTestPayload, WebDAVTestResult, ApiResponse } from '@/types'

export const listWebDAVSources = async (): Promise<{ items: WebDAVSource[]; total: number }> => {
  const response: ApiResponse<{ items: WebDAVSource[]; total: number }> = await api.get('/webdav-sources')
  return response.data
}

export const getWebDAVSource = async (id: string): Promise<WebDAVSource> => {
  const response: ApiResponse<WebDAVSource> = await api.get(`/webdav-sources/${id}`)
  return response.data
}

export const createWebDAVSource = async (data: WebDAVSourceCreate): Promise<WebDAVSource> => {
  const response: ApiResponse<WebDAVSource> = await api.post('/webdav-sources', data)
  return response.data
}

export const updateWebDAVSource = async (id: string, data: WebDAVSourceUpdate): Promise<WebDAVSource> => {
  const response: ApiResponse<WebDAVSource> = await api.put(`/webdav-sources/${id}`, data)
  return response.data
}

export const deleteWebDAVSource = async (id: string): Promise<void> => {
  await api.delete(`/webdav-sources/${id}`)
}

export const mountWebDAVSource = async (id: string): Promise<WebDAVSource> => {
  const response: ApiResponse<WebDAVSource> = await api.post(`/webdav-sources/${id}/mount`)
  return response.data
}

export const unmountWebDAVSource = async (id: string): Promise<WebDAVSource> => {
  const response: ApiResponse<WebDAVSource> = await api.post(`/webdav-sources/${id}/unmount`)
  return response.data
}

export const testWebDAVConnection = async (payload: WebDAVTestPayload): Promise<WebDAVTestResult> => {
  const response: ApiResponse<WebDAVTestResult> = await api.post('/webdav-sources/test', payload)
  return response.data
}