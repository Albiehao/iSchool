import api from './index'
import type { CoursePlayerData, ApiResponse } from '@/types'

export const getCoursePlayerData = async (courseId: string): Promise<CoursePlayerData> => {
  const response: ApiResponse<CoursePlayerData> = await api.get(`/courses/${courseId}/player-data`)
  return response.data
}
