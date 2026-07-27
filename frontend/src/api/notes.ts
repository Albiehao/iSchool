import api from './index'
import type { CourseNote, NoteCreate, NoteUpdate, ApiResponse } from '@/types'

export const getNotes = async (courseId: string, chapterId?: string): Promise<CourseNote[]> => {
  const params: Record<string, string> = {}
  if (chapterId) params.chapter_id = chapterId
  const response: ApiResponse<CourseNote[]> = await api.get(`/courses/${courseId}/notes`, { params })
  return response.data
}

export const createNote = async (courseId: string, data: NoteCreate): Promise<CourseNote> => {
  const response: ApiResponse<CourseNote> = await api.post(`/courses/${courseId}/notes`, data)
  return response.data
}

export const updateNote = async (noteId: string, data: NoteUpdate): Promise<CourseNote> => {
  const response: ApiResponse<CourseNote> = await api.put(`/notes/${noteId}`, data)
  return response.data
}

export const deleteNote = async (noteId: string): Promise<void> => {
  await api.delete(`/notes/${noteId}`)
}

export const takeScreenshot = async (courseId: string, timestamp: number, blob?: Blob, chapterId?: string, content?: string): Promise<CourseNote> => {
  const formData = new FormData()
  formData.append('timestamp', String(timestamp))
  if (blob) formData.append('file', blob, `screenshot_${timestamp}.jpg`)
  if (chapterId) formData.append('chapter_id', chapterId)
  if (content) formData.append('content', content)
  const result: ApiResponse<CourseNote> = await api.post(`/courses/${courseId}/screenshot`, formData)
  return result.data
}

export const getScreenshotUrl = (noteId: string): string => {
  return `/api/v1/screenshots/${noteId}`
}