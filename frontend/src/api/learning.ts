import api from './index'

/**
 * 发送学习心跳：表示用户正在观看视频
 * 每 60s 上报一次，后端据此统计实际学习时长
 */
export const sendHeartbeat = async (subjectId: string): Promise<void> => {
  await api.post('/learning/heartbeat', { subject_id: subjectId })
}

/**
 * 上报专注时间增量（视线检测的实际看屏秒数）
 */
export const reportFocusDelta = async (focusSeconds: number): Promise<void> => {
  await api.post('/learning/focus', { focus_seconds: focusSeconds })
}

/**
 * 获取今日专注时间（秒）
 */
export const getTodayFocus = async (): Promise<{ focus_seconds: number }> => {
  const res: any = await api.get('/learning/focus')
  return res?.data || { focus_seconds: 0 }
}

/**
 * 获取最近 7 天的专注时间分布
 */
export const getWeeklyFocus = async (): Promise<{ date: string; weekday: string; label: string; focus_seconds: number }[]> => {
  const res: any = await api.get('/learning/focus/weekly')
  return res?.data || []
}
