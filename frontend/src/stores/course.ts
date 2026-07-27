import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Course, CourseDetail, PaginatedResponse, ScanResult } from '@/types'
import * as courseApi from '@/api/courses'

export const useCourseStore = defineStore('course', () => {
  const courses = ref<Course[]>([])
  const currentCourse = ref<CourseDetail | null>(null)
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(12)
  const folderName = ref<string | null>(null)
  const search = ref<string | null>(null)
  const loading = ref(false)
  const scanLoading = ref(false)

  const totalPages = computed(() => Math.ceil(total.value / pageSize.value))
  const completedCount = computed(() => courses.value.filter(c => c.progress?.is_completed).length)

  const fetchCourses = async () => {
    loading.value = true
    try {
      const response: PaginatedResponse<Course> = await courseApi.getCourses({
        page: page.value, page_size: pageSize.value, folder_name: folderName.value, search: search.value
      })
      courses.value = response.items
      total.value = response.total
    } finally { loading.value = false }
  }

  const fetchCourseDetail = async (id: string) => {
    loading.value = true
    try { currentCourse.value = await courseApi.getCourseDetail(id) }
    finally { loading.value = false }
  }

  const setPage = (newPage: number) => { page.value = newPage; fetchCourses() }
  const setFolder = (folder: string | null) => { folderName.value = folder; page.value = 1; fetchCourses() }
  const setSearch = (keyword: string | null) => { search.value = keyword; page.value = 1; fetchCourses() }

  const triggerScan = async (folderPath?: string): Promise<ScanResult> => {
    scanLoading.value = true
    try {
      const result = await courseApi.scanCourses(folderPath)
      await fetchCourses()
      return result
    } finally { scanLoading.value = false }
  }

  return { courses, currentCourse, total, page, pageSize, folderName, search, loading, scanLoading, totalPages, completedCount, fetchCourses, fetchCourseDetail, setPage, setFolder, setSearch, triggerScan }
})