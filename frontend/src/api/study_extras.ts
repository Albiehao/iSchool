import apiClient from './index'

// ── 作息表 ──────────────────────────────────────────

export interface ScheduleItem {
  id: string
  time_slot: string
  activity: string
  duration_hours: number
  note: string | null
  tag: string | null
  sort_order: number
}

export function fetchSchedules() {
  return apiClient.get('/study-extras/schedules').then(r => r.data)
}
export function createSchedule(data: Partial<ScheduleItem>) {
  return apiClient.post('/study-extras/schedules', data).then(r => r.data)
}
export function updateSchedule(id: string, data: Partial<ScheduleItem>) {
  return apiClient.put('/study-extras/schedules/' + id, data).then(r => r.data)
}
export function deleteSchedule(id: string) {
  return apiClient.delete('/study-extras/schedules/' + id).then(r => r.data)
}

// ── 书本 ────────────────────────────────────────────

export interface TextbookItem {
  id: string
  teacher: string | null
  book_name: string
  subject_id: string | null
  subject_name: string | null
  note: string | null
  sort_order: number
}

export function fetchTextbooks() {
  return apiClient.get('/study-extras/textbooks').then(r => r.data)
}
export function createTextbook(data: Partial<TextbookItem>) {
  return apiClient.post('/study-extras/textbooks', data).then(r => r.data)
}
export function updateTextbook(id: string, data: Partial<TextbookItem>) {
  return apiClient.put('/study-extras/textbooks/' + id, data).then(r => r.data)
}
export function deleteTextbook(id: string) {
  return apiClient.delete('/study-extras/textbooks/' + id).then(r => r.data)
}

// ── 复习统计 ──────────────────────────────────────

export interface ReviewStatItem {
  id: string
  date: string
  new_words: number
  review_words: number
  study_minutes: number
  note: string | null
  efficiency: number | null
}

export function fetchReviewStats(params?: { date?: string; from?: string; to?: string }) {
  return apiClient.get('/study-extras/review-stats', { params }).then(r => r.data)
}
export function createReviewStat(data: Partial<ReviewStatItem>) {
  return apiClient.post('/study-extras/review-stats', data).then(r => r.data)
}
export function updateReviewStat(id: string, data: Partial<ReviewStatItem>) {
  return apiClient.put('/study-extras/review-stats/' + id, data).then(r => r.data)
}
export function deleteReviewStat(id: string) {
  return apiClient.delete('/study-extras/review-stats/' + id).then(r => r.data)
}

// ── 长期规划 ──────────────────────────────────────

export interface PlanItem {
  id: string
  milestone: string
  subject_id: string | null
  subject_name: string | null
  start_date: string | null
  end_date: string | null
  status: string
  priority: string
  note: string | null
}

export function fetchPlans() {
  return apiClient.get('/study-extras/plans').then(r => r.data)
}
export function createPlan(data: Partial<PlanItem>) {
  return apiClient.post('/study-extras/plans', data).then(r => r.data)
}
export function updatePlan(id: string, data: Partial<PlanItem>) {
  return apiClient.put('/study-extras/plans/' + id, data).then(r => r.data)
}
export function deletePlan(id: string) {
  return apiClient.delete('/study-extras/plans/' + id).then(r => r.data)
}

// ── 考前冲刺 ──────────────────────────────────────

export interface SprintItem {
  id: string
  content: string
  note: string | null
  sort_order: number
}

export function fetchSprints() {
  return apiClient.get('/study-extras/sprints').then(r => r.data)
}
export function createSprint(data: Partial<SprintItem>) {
  return apiClient.post('/study-extras/sprints', data).then(r => r.data)
}
export function updateSprint(id: string, data: Partial<SprintItem>) {
  return apiClient.put('/study-extras/sprints/' + id, data).then(r => r.data)
}
export function deleteSprint(id: string) {
  return apiClient.delete('/study-extras/sprints/' + id).then(r => r.data)
}
