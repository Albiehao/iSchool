import api from './index'

export interface VocabRecord {
  id: string
  date: string
  minutes: number
  new_words: number
  review_words: number
  created_at: string
  updated_at: string
}

export interface VocabStats {
  total_minutes: number
  total_new_words: number
  total_review_words: number
  records_count: number
  records: VocabRecord[]
}

/** 获取单词背诵记录 */
export const getVocabRecords = async (params?: {
  date?: string
  start_date?: string
  end_date?: string
}): Promise<VocabStats> => {
  const res: any = await api.get('/vocab-study', { params })
  return res?.data || { total_minutes: 0, total_new_words: 0, total_review_words: 0, records_count: 0, records: [] }
}

/** 创建/更新单词背诵记录 */
export const saveVocabRecord = async (data: {
  date?: string
  minutes: number
  new_words: number
  review_words: number
}): Promise<VocabRecord> => {
  const res: any = await api.post('/vocab-study', data)
  return res?.data
}

/** 删除单词背诵记录 */
export const deleteVocabRecord = async (id: string): Promise<void> => {
  await api.delete(`/vocab-study/${id}`)
}
