import api from './index'
import type { Subject } from '@/types'

/**
 * 获取可选学习科目列表（计时器选择用）
 */
export const getStudySubjects = async (): Promise<Subject[]> => {
  const res: any = await api.get('/study/subjects')
  return res?.data?.items || []
}

/**
 * 提交计时完成的学习时长
 */
export const submitStudyMinutes = async (subjectId: string, minutes: number): Promise<void> => {
  await api.post('/study/timer', { subject_id: subjectId, minutes })
}
