import api from './index'
import type { Course, CourseDetail, PaginatedResponse, ScanResult, CourseListParams, ApiResponse, FolderItem, FolderBrowseResult, CourseFolder } from '@/types'

export interface FolderApiResult {
  items: CourseFolder[]
  total: number
}

export interface AddFolderResult {
  code: number
  message: string
  data: CourseFolder
  scan_errors?: string[] | null
}

export interface BatchAddFolderResult {
  code: number
  message: string
  data: {
    added: CourseFolder[]
    errors: string[]
  }
  scan_pending?: boolean
}

export const getCourses = async (params: CourseListParams): Promise<PaginatedResponse<Course>> => {
  const response: ApiResponse<PaginatedResponse<Course>> = await api.get('/courses', { params })
  return response.data
}

export const getCourseDetail = async (courseId: string): Promise<CourseDetail> => {
  const response: ApiResponse<CourseDetail> = await api.get(`/courses/${courseId}`)
  return response.data
}

export const scanCourses = async (folderPath?: string): Promise<ScanResult> => {
  const response: ApiResponse<ScanResult> = await api.post('/courses/scan', { folder_path: folderPath })
  return response.data
}

export const getVideoStreamUrl = (courseId: string): string => {
  return `/api/v1/courses/${courseId}/stream`
}

export const discoverVideoFolders = async (): Promise<Array<{ path: string; description: string }>> => {
  const response: ApiResponse<Array<{ path: string; description: string }>> = await api.get('/discover-folders')
  return response.data
}

export const browseFolder = async (path?: string): Promise<FolderBrowseResult> => {
  const response: ApiResponse<FolderBrowseResult> = await api.get('/browse-folder', { params: { path: path || '' } })
  return response.data
}

export const getLearningStats = async (): Promise<any> => {
  return await api.get('/courses/stats') as any
}

/** 学科分布统计 */
export const getSubjectStats = async (): Promise<any> => {
  return await api.get('/courses/subject-stats')
}

/** 每周学习趋势 */
export const getWeeklyTrend = async (): Promise<any> => {
  return await api.get('/courses/weekly-trend')
}

export const getLearningProgress = async (): Promise<any> => {
  return await api.get('/courses/progress') as any
}

export const getFolders = async (): Promise<string[]> => {
  const response: ApiResponse<string[]> = await api.get('/folders')
  return response.data
}

// ─── 课程文件夹管理 ────────────────

export const getCourseFolders = async (courseId: string): Promise<FolderApiResult> => {
  const response: ApiResponse<FolderApiResult> = await api.get(`/courses/${courseId}/folders`)
  return response.data
}

export const addCourseFolder = async (courseId: string, data: { folder_path: string; label?: string | null; sort_order?: number }): Promise<AddFolderResult> => {
  const response: AddFolderResult = await api.post(`/courses/${courseId}/folders`, data)
  return response
}

export const addCourseFoldersBatch = async (courseId: string, folders: Array<{ folder_path: string; label?: string | null; sort_order?: number }>): Promise<BatchAddFolderResult> => {
  const response: BatchAddFolderResult = await api.post(`/courses/${courseId}/folders/batch`, { folders })
  return response
}

export const removeCourseFolder = async (courseId: string, folderId: string): Promise<{ code: number; message: string }> => {
  return await api.delete(`/courses/${courseId}/folders/${folderId}`)
}

export const updateCourse = async (courseId: string, data: { name?: string; description?: string | null; subject_id?: string | null; category_id?: string | null; cover_image?: string | null; sort_order?: number; course_group_id?: string | null }): Promise<Course> => {
  const response: ApiResponse<Course> = await api.put(`/courses/${courseId}`, data)
  return response.data
}

export const createCourse = async (data: { name: string; description?: string | null; subject_id?: string | null; category_id?: string | null; course_group_id?: string | null; sort_order?: number }): Promise<Course> => {
  const response: ApiResponse<Course> = await api.post('/courses', data)
  return response.data
}

export const deleteCourse = async (courseId: string): Promise<void> => {
  await api.delete(`/courses/${courseId}`)
}

export const uploadCourseCover = async (courseId: string, file: File): Promise<{ cover_image: string }> => {
  const formData = new FormData()
  formData.append('file', file)
  const res = await api.post(`/courses/${courseId}/cover`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }) as any
  return res?.data || res
}