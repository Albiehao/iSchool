import api from './index'
import type { Progress, ProgressUpdate, ApiResponse } from '@/types'

export const getProgress = async (courseId: string, chapterId?: string): Promise<Progress> => {
  const params = chapterId ? { chapter_id: chapterId } : {}
  const response: ApiResponse<Progress> = await api.get(`/courses/${courseId}/progress`, { params })
  return response.data
}

export const updateProgress = async (courseId: string, data: ProgressUpdate): Promise<Progress> => {
  const response: ApiResponse<Progress> = await api.put(`/courses/${courseId}/progress`, data)
  return response.data
}

export const markCompleted = async (courseId: string, chapterId?: string): Promise<Progress> => {
  const params = chapterId ? { chapter_id: chapterId } : {}
  const response: ApiResponse<Progress> = await api.post(`/courses/${courseId}/complete`, null, { params })
  return response.data
}
