import api from './index'
import type { ApiResponse, Chapter } from '@/types'

export const getChapters = async (courseId: string): Promise<Chapter[]> => {
  const res: any = await api.get(`/courses/${courseId}/chapters`)
  return res?.data?.items || []
}

export const getChapterVideoStreamUrl = (courseId: string, chapterId: string): string => {
  return `/api/v1/courses/${courseId}/stream?chapter_id=${chapterId}`
}

export interface SpriteInfo {
  url: string
  number: number
  column: number
}

export const getChapterHlsPlaylistUrl = (courseId: string, chapterId: string): string => {
  return `/api/v1/courses/${courseId}/chapters/${chapterId}/playlist`
}


export const getChapterSprite = async (chapterId: string): Promise<SpriteInfo | null> => {
  try {
    const res: ApiResponse<SpriteInfo> = await api.get(`/chapters/${chapterId}/sprite`)
    return res.data || null
  } catch {
    return null
  }
}
