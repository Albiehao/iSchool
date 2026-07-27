import api from './index'
import type { Course, CourseGroup, CourseGroupCreate, CourseGroupUpdate, CourseGroupListParams, ApiResponse, PaginatedResponse } from '@/types'

export const getCourseGroups = async (params: CourseGroupListParams): Promise<PaginatedResponse<CourseGroup>> => {
  const response: ApiResponse<PaginatedResponse<CourseGroup>> = await api.get('/course-groups', { params })
  return response.data
}

export const getCourseGroup = async (groupId: string): Promise<CourseGroup> => {
  const response: ApiResponse<CourseGroup> = await api.get(`/course-groups/${groupId}`)
  return response.data
}

export const getGroupCourses = async (groupId: string): Promise<Course[]> => {
  const response: ApiResponse<PaginatedResponse<Course> | Course[]> = await api.get(`/course-groups/${groupId}/courses`, {
    params: { page: 1, page_size: 9999 }
  })
  const data = response.data as any
  return (data && data.items) ? data.items : (Array.isArray(data) ? data : [])
}

export const createCourseGroup = async (data: CourseGroupCreate): Promise<CourseGroup> => {
  const response: ApiResponse<CourseGroup> = await api.post('/course-groups', data)
  return response.data
}

export const updateCourseGroup = async (groupId: string, data: CourseGroupUpdate): Promise<CourseGroup> => {
  const response: ApiResponse<CourseGroup> = await api.put(`/course-groups/${groupId}`, data)
  return response.data
}

export const deleteCourseGroup = async (groupId: string, deleteCourses: boolean = false): Promise<void> => {
  await api.delete(`/course-groups/${groupId}`, { params: { delete_courses: deleteCourses } })
}

export const scanCourseGroup = async (groupId: string) => {
  const response = await api.post(`/course-groups/${groupId}/scan`)
  return response.data
}

export const refreshCourseGroupStats = async (groupId: string): Promise<CourseGroup> => {
  const response: ApiResponse<CourseGroup> = await api.post(`/course-groups/${groupId}/refresh`)
  return response.data
}

export const getCoursesByGroup = async (groupId: string, params: { page?: number; page_size?: number; search?: string | null }): Promise<PaginatedResponse<Course>> => {
  const response: ApiResponse<PaginatedResponse<Course>> = await api.get(`/course-groups/${groupId}/courses`, { params })
  return response.data
}

export const getCoursesFoldersByGroup = async (groupId: string): Promise<Array<{ name: string; count: number }>> => {
  const response: ApiResponse<Array<{ name: string; count: number }>> = await api.get(`/course-groups/${groupId}/folders`)
  return response.data
}

export const uploadGroupCover = async (groupId: string, file: File): Promise<{ cover_image: string }> => {
  const formData = new FormData()
  formData.append('file', file)
  const response: ApiResponse<{ cover_image: string }> = await api.post(`/course-groups/${groupId}/cover`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
  return response.data
}

// ── 用户自建课程组 ──

export const getMyCourseGroups = async (): Promise<CourseGroup[]> => {
  const response: ApiResponse<CourseGroup[]> = await api.get('/course-groups/my')
  return response.data || []
}

export const addCourseToGroup = async (groupId: string, courseId: string): Promise<void> => {
  await api.post(`/course-groups/${groupId}/add-course/${courseId}`)
}

export const removeCourseFromGroup = async (groupId: string, courseId: string): Promise<void> => {
  await api.delete(`/course-groups/${groupId}/remove-course/${courseId}`)
}