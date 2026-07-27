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

/**
 * 按真实经过秒数提交专注记录。recordId 让网络重试保持幂等。
 */
export const submitFocusSeconds = async (
  subjectId: string,
  focusSeconds: number,
  recordId: string,
): Promise<void> => {
  await api.post('/mobile/sync', {
    record_id: recordId,
    subject_id: subjectId,
    focus_seconds: focusSeconds,
  })
}
