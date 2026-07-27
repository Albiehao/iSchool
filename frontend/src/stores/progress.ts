import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Stats } from '@/types'
import * as progressApi from '@/api/progress'

export const useProgressStore = defineStore('progress', () => {
  const loading = ref(false)

  const updateProgress = async (courseId: string, position: number, isCompleted: boolean = false) => {
    return await progressApi.updateProgress(courseId, {
      position,
      is_completed: isCompleted
    })
  }

  const markCompleted = async (courseId: string) => {
    return await progressApi.markCompleted(courseId)
  }

  return {
    loading,
    updateProgress,
    markCompleted
  }
})
