import api from './index'
import type { ApiResponse, Subject } from '@/types'

export const getSubjects = async (): Promise<Subject[]> => {
  const res: any = await api.get('/subjects')
  return res?.data?.items || []
}

export const createSubject = async (data: { name: string; description?: string; sort_order?: number }): Promise<Subject> => {
  const res: any = await api.post('/subjects', data)
  return res?.data
}

export const updateSubject = async (id: string, data: { name?: string; description?: string; sort_order?: number }): Promise<Subject> => {
  const res: any = await api.put(`/subjects/${id}`, data)
  return res?.data
}

export const deleteSubject = async (id: string): Promise<void> => {
  await api.delete(`/subjects/${id}`)
}
