import api from './index'
import type { ApiResponse, CourseGroupCategory } from '@/types'

export const getCourseGroupCategories = async (): Promise<CourseGroupCategory[]> => {
  const res: any = await api.get('/course-group-categories')
  return res?.data?.items || []
}

export const getCourseGroupCategory = async (id: string): Promise<CourseGroupCategory> => {
  const res: any = await api.get(`/course-group-categories/${id}`)
  return res?.data
}

export const createCourseGroupCategory = async (data: { name: string; description?: string; sort_order?: number }): Promise<CourseGroupCategory> => {
  const res: any = await api.post('/course-group-categories', data)
  return res?.data
}

export const updateCourseGroupCategory = async (id: string, data: { name?: string; description?: string; sort_order?: number }): Promise<CourseGroupCategory> => {
  const res: any = await api.put(`/course-group-categories/${id}`, data)
  return res?.data
}

export const deleteCourseGroupCategory = async (id: string): Promise<void> => {
  await api.delete(`/course-group-categories/${id}`)
}
