export interface Course {
  id: string
  name: string
  description?: string | null
  subject_id?: string | null
  category_id?: string | null
  subject?: SubjectBrief | null
  category?: CategoryBrief | null
  chapters?: Chapter[] | null
  chapter_count?: number | null
  total_duration?: number | null
  cover_image: string | null
  thumbnail_path: string | null
  sort_order: number
  course_group_id: string | null
  uploader_id?: string | null
  uploader_name?: string | null
  created_at: string
  updated_at: string
  progress?: Progress | null
}

export interface CourseDetail extends Course {
  progress: Progress | null
}

// ─── 播放页数据 ────────────────────────────────

export interface ChapterProgressBrief {
  last_position: number
  progress_percent: number
  is_completed: boolean
  last_played_at: string | null
}

export interface ChapterWithProgress {
  id: string
  name: string
  file_name: string
  file_path: string
  duration: number
  sort_order: number
  progress?: ChapterProgressBrief | null
  thumbnail_url?: string | null
}

export interface FolderWithChapters {
  id: string
  label: string
  folder_path?: string | null
  sort_order: number
  chapters: ChapterWithProgress[]
}

export interface CoursePlayerData {
  course: CourseDetail
  folders: FolderWithChapters[]
}

export interface SubjectBrief {
  id: string
  name: string
}

export interface CategoryBrief {
  id: string
  name: string
}

export interface Subject {
  id: string
  name: string
  description: string | null
  sort_order: number
  created_at: string
  updated_at: string
}

export interface Category {
  id: string
  name: string
  description: string | null
  sort_order: number
  created_at: string
  updated_at: string
}

export interface Chapter {
  id: string
  course_id: string
  folder_id?: string | null
  name: string
  file_path: string
  file_name: string
  duration: number
  file_size: number
  sort_order: number
  created_at: string
}

export interface Progress {
  id: string
  course_id: string
  chapter_id?: string | null
  is_completed: boolean
  progress_percent: number
  last_position: number
  last_played_at: string | null
  completed_at: string | null
}

export interface ProgressUpdate {
  position: number
  is_completed: boolean
  chapter_id?: string | null
  played_seconds?: number
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface ScanResult {
  total_scanned: number
  new_added: number
  updated: number
  deleted: number
  errors: string[]
}

export interface Stats {
  total_courses: number
  completed_courses: number
  in_progress_courses: number
  not_started_courses: number
  total_duration: number
  completed_duration: number
  completion_rate: number
}

export interface SystemConfig {
  video_folder_path: string
}

export interface CourseNote {
  id: string
  course_id: string
  chapter_id: string | null
  timestamp: number
  content: string
  note_type: 'note' | 'screenshot'
  screenshot_path: string | null
  created_at: string | null
  updated_at: string | null
}

export interface NoteCreate {
  course_id: string
  chapter_id?: string | null
  timestamp: number
  content: string
  note_type?: string
}

export interface NoteUpdate {
  content?: string
  timestamp?: number
}

export interface ApiResponse<T> {
  code: number
  message: string
  data: T
}

export interface CourseListParams {
  page?: number
  page_size?: number
  folder_name?: string | null
  search?: string | null
  sort_by?: string
  sort_order?: 'asc' | 'desc'
  course_group_id?: string | null
}

export interface FolderItem {
  name: string
  path: string
  type: 'drive' | 'folder' | 'file'
}

export interface FolderBrowseResult {
  current_path: string
  parent_path: string
  items: FolderItem[]
}

export interface CourseGroup {
  id: string
  name: string
  description: string | null
  folder_path: string | null
  cover_image: string | null
  course_count: number
  total_duration: number
  sort_order: number
  is_active: boolean
  category_id: string | null
  category_name: string | null
  uploader_id: string | null
  uploader_name: string | null
  created_at: string
  updated_at: string
}

export interface CourseGroupCategory {
  id: string
  name: string
  description: string | null
  sort_order: number
  created_at: string
  updated_at: string
}

export interface CourseGroupCreate {
  name: string
  description?: string | null
  folder_path?: string | null
  sort_order?: number
  category_id?: string | null
}

export interface CourseGroupUpdate {
  name?: string
  description?: string | null
  sort_order?: number
  is_active?: boolean
  category_id?: string | null
  course_ids?: string[]
}

export interface CourseGroupListParams {
  page?: number
  page_size?: number
  search?: string | null
  is_active?: boolean | null
}

export interface CourseFolder {
  id: string
  course_id?: string | null
  folder_path: string
  label: string | null
  sort_order: number
  created_at?: string | null
}

export interface WebDAVSource {
  id: string
  name: string
  display_name: string | null
  url: string
  vendor: string
  username: string | null
  has_password: boolean
  read_only: boolean
  is_enabled: boolean
  last_mount_error: string | null
  mount_point: string
  is_mounted: boolean
  process_alive: boolean
  created_at: string
  updated_at: string
}

export interface WebDAVSourceCreate {
  name: string
  display_name?: string | null
  url: string
  vendor?: string
  username?: string | null
  password?: string | null
  read_only?: boolean
  is_enabled?: boolean
}

export interface WebDAVSourceUpdate {
  display_name?: string | null
  url?: string
  vendor?: string
  username?: string | null
  password?: string | null
  read_only?: boolean
  is_enabled?: boolean
}

export interface WebDAVTestPayload {
  source_id?: string | null
  url: string
  vendor?: string
  username?: string | null
  password?: string | null
}

export interface WebDAVTestResult {
  success: boolean
  message: string
  entries: string[]
}

export interface UserInfo {
  id: string
  username: string
  display_name: string | null
  avatar_url: string | null
  email: string | null
  email_verified: boolean
  role: 'admin' | 'user'
  is_active: boolean
  totp_enabled: boolean
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: UserInfo
}

export interface LoginRequest {
  email: string
  code: string
}

export interface PasswordLoginRequest {
  username: string
  password: string
}

export interface UserCreate {
  username: string
  password: string
  display_name?: string | null
  role?: string
}

export interface UserUpdate {
  display_name?: string | null
  password?: string | null
  role?: string | null
  is_active?: boolean | null
}

export interface UserResponse {
  id: string
  username: string
  display_name: string | null
  avatar_url: string | null
  role: string
  totp_enabled: boolean
  is_active: boolean
  created_at: string | null
  updated_at: string | null
}

export interface ChangePasswordRequest {
  old_password: string
  new_password: string
  totp_code: string
}

export interface SendCodeRequest {
  email: string
}

export interface RegisterRequest {
  username: string
  password: string
  email: string
  code: string
  display_name?: string | null
}

export interface StorageSource {
  type: 'local' | 'webdav' | 'plugin'
  id: string
  alias: string
  name: string
  path: string
  unified_path: string
  is_mounted: boolean
  description?: string
  url?: string
  vendor?: string
  plugin_key?: string
  has_catalog?: boolean
  last_error?: string | null
  last_sync_at?: string | null
}

export interface LocalStorageItem {
  id: string
  alias: string
  path: string
  description: string | null
  is_enabled: boolean
  created_at: string | null
  updated_at: string | null
}



export interface LearningStats {
  total_courses: number
  completed_count: number
  in_progress_count: number
  completion_rate: number
  total_minutes: number
  active_days: number
  streak: number
  heatmap: Record<string, number>
  recent_courses: RecentCourse[]
}

export interface RecentCourse {
  id: string
  course_id: string
  course_name?: string
  group_name?: string
  chapter_name?: string | null
  chapter_id?: string | null
  cover_image?: string | null
  chapter_thumb_url?: string | null
  progress_percent: number
  is_completed: boolean
  last_played_at: string | null
}
