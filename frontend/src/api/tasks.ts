import apiClient from './index'

export interface DailyTask {
  id: string
  date: string
  content: string
  task_type: string
  priority: string
  subject_id: string | null
  subject_name: string | null
  course_id: string | null
  course_name: string | null
  chapter_id: string | null
  chapter_name: string | null
  estimated_minutes: number
  actual_minutes: number
  status: string
  completion_quality: string | null
  is_overtime: boolean | null
  sort_order: number
  parent_id: string | null
  planned_start_at: string | null
  planned_end_at: string | null
  actual_start_at: string | null
  actual_end_at: string | null
  completed_at: string | null
  notes: string | null
  study_record: string | null
  created_at: string | null
  updated_at: string | null
}

export interface CheckinStats {
  date: string
  total_tasks: number
  completed_tasks: number
  completion_rate: number
  total_estimated_minutes: number
  total_actual_minutes: number
}

export interface ApiKeyItem {
  id: string
  name: string
  prefix: string
  last_used_at: string | null
  is_active: boolean
  created_at: string | null
}

export interface ApiKeyCreated {
  id: string
  name: string
  plain_key: string
  prefix: string
  created_at: string | null
}

export interface CourseWithChapters {
  id: string
  name: string
  subject_id: string | null
  subject_name: string | null
  chapters: { id: string; name: string; duration: number }[]
}

export interface TextbookItem {
  id: string
  book_name: string
  subject_id: string | null
  subject_name: string | null
  teacher: string | null
}

export interface ChapterWithProgress {
  id: string
  name: string
  duration: number
  is_completed: boolean
  progress_percent: number
}

export interface LearningAnalytics {
  range: { from: string; to: string }
  summary: {
    study_minutes: number
    active_days: number
    streak_days: number
    tasks_total: number
    tasks_completed: number
    completion_rate: number
    planned_minutes: number
    reported_task_minutes: number
    on_time_rate: number | null
    estimate_accuracy: number | null
    completed_chapters: number
    total_chapters: number
  }
  daily: Array<{
    date: string
    study_minutes: number
    watched_minutes: number
    focus_minutes: number
    tasks_total: number
    tasks_completed: number
    completion_rate: number
  }>
  subjects: Array<{
    subject_id: string
    subject_name: string
    minutes: number
    percentage: number
  }>
  quality: Record<'仓促' | '正好' | '轻松', number>
}


// 获取任务列表
export function fetchTasks(params: { date?: string; from?: string; to?: string; status?: string }) {
  return apiClient.get('/tasks', { params }).then(r => r.data)
}

// 创建任务
export function createTask(data: {
  date: string
  content: string
  task_type?: string
  priority?: string
  subject_id?: string | null
  course_id?: string | null
  chapter_id?: string | null
  estimated_minutes?: number
  planned_start_at?: string | null
  planned_end_at?: string | null
}) {
  return apiClient.post('/tasks', data).then(r => r.data)
}

// 更新任务
export function updateTask(id: string, data: any) {
  return apiClient.put('/tasks/'+id, data).then(r => r.data)
}

// 更新任务状态
export function updateTaskStatus(id: string, data: { status: string; completion_quality?: string; actual_minutes?: number }) {
  return apiClient.patch('/tasks/'+id+'/status', data).then(r => r.data)
}

// 删除任务
export function deleteTask(id: string) {
  return apiClient.delete('/tasks/'+id).then(r => r.data)
}

// 批量排序
export function reorderTasks(items: { id: string; sort_order: number }[]) {
  return apiClient.put('/tasks/reorder', { items }).then(r => r.data)
}

// 获取范围任务
export function fetchTasksRange(from: string, to: string) {
  return apiClient.get('/tasks/range', { params: { from, to } }).then(r => r.data)
}

// 获取打卡统计
export function fetchCheckin(date: string) {
  return apiClient.get('/tasks/checkin', { params: { date } }).then(r => r.data)
}

export function fetchLearningAnalytics(from?: string, to?: string) {
  return apiClient.get('/tasks/analytics', { params: { from, to } }).then(r => r.data as LearningAnalytics)
}

// 获取课程列表（含章节树），可按学科过滤
export function fetchTaskCourses(subjectId?: string | null) {
  return apiClient.get('/tasks/courses', { params: { subject_id: subjectId } }).then(r => r.data)
}

// 获取 API Key 列表
export function fetchApiKeys() {
  return apiClient.get('/tasks/api-keys').then(r => r.data)
}

// 创建 API Key
export function createApiKey(name: string) {
  return apiClient.post('/tasks/api-keys', { name }).then(r => r.data)
}

// 删除 API Key
export function deleteApiKey(id: string) {
  return apiClient.delete('/tasks/api-keys/'+id).then(r => r.data)
}

// 获取书本列表（级联选择器用）
export function fetchTaskTextbooks(subjectId?: string | null) {
  return apiClient.get('/tasks/textbooks', { params: { subject_id: subjectId } }).then(r => r.data)
}

// 获取未完成视频列表
export function fetchUnfinishedVideos(courseId: string) {
  return apiClient.get('/tasks/unfinished-videos', { params: { course_id: courseId } }).then(r => r.data)
}
