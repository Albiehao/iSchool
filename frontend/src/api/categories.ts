import api from './index'
import type { ApiResponse, Category } from '@/types'

export const getCategories = async (): Promise<Category[]> => {
  const res: any = await api.get('/course-categories')
  return res?.data?.items || []
}

export const createCategory = async (data: { name: string; description?: string; sort_order?: number }): Promise<Category> => {
  const res: any = await api.post('/course-categories', data)
  return res?.data
}

export const updateCategory = async (id: string, data: { name?: string; description?: string; sort_order?: number }): Promise<Category> => {
  const res: any = await api.put(`/course-categories/${id}`, data)
  return res?.data
}

export const deleteCategory = async (id: string): Promise<void> => {
  await api.delete(`/course-categories/${id}`)
}
