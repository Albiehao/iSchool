import api from './index'
import type { ApiResponse } from '@/types'

export interface SelectableGroup {
  id: string
  name: string
  cover_image?: string | null
  course_count: number
  is_enrolled: boolean
  uploader_id?: string | null
  courses: SelectableCourse[]
}

export interface SelectableCourse {
  id: string
  name: string
  description?: string | null
  cover_image?: string | null
  chapter_count: number
  chapters: { id: string; name: string; duration: number; sort_order: number }[]
  is_enrolled?: boolean
  group_id?: string | null
}

export interface SelectableData {
  groups: SelectableGroup[]
  standalone_courses: SelectableCourse[]
}

export interface MyCourseItem {
  id: string
  name: string
  description?: string | null
  cover_image?: string | null
  course_group_id?: string | null
  group_name?: string | null
  group_cover_image?: string | null
  chapter_count: number
  progress_percent: number
  is_completed: boolean
  last_played_at: string | null
  enrollment_type?: 'group' | 'individual'
}

export interface RecentGroupItem {
  id: string
  name: string
  cover_image?: string | null
  course_count: number
  course_id: string
  chapter_name?: string | null
  progress_percent: number
  last_played_at: string | null
}

// ── 单课程选课 ──

export const enrollCourse = async (courseId: string): Promise<void> => {
  await api.post(`/enrollments/course/${courseId}`)
}

export const unenrollCourse = async (courseId: string): Promise<void> => {
  await api.delete(`/enrollments/course/${courseId}`)
}

// ── 课程组选课 ──

export const enrollGroup = async (groupId: string): Promise<void> => {
  await api.post(`/enrollments/group/${groupId}`)
}

export const unenrollGroup = async (groupId: string): Promise<void> => {
  await api.delete(`/enrollments/group/${groupId}`)
}

export const checkGroupEnrollment = async (groupId: string): Promise<boolean> => {
  const res: ApiResponse<{ enrolled: boolean }> = await api.get(`/enrollments/group/${groupId}`)
  return res.data?.enrolled ?? false
}

// ── 通用 ──

export const checkEnrollment = async (courseId: string): Promise<boolean> => {
  const res: ApiResponse<{ enrolled: boolean }> = await api.get(`/enrollments/check/${courseId}`)
  return res.data?.enrolled ?? false
}

export const getMyCourses = async (): Promise<MyCourseItem[]> => {
  const res: ApiResponse<MyCourseItem[]> = await api.get('/my-courses')
  return res.data || []
}

export const getSelectableCourses = async (): Promise<SelectableData> => {
  const res: ApiResponse<SelectableData> = await api.get('/courses/selectable')
  return res.data || { groups: [], standalone_courses: [] }
}

export const getRecentCourseGroups = async (): Promise<RecentGroupItem[]> => {
  const res: ApiResponse<RecentGroupItem[]> = await api.get('/courses/recent-groups')
  return res.data || []
}
