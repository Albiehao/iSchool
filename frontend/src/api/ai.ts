import api from './index'

export interface ChatResult {
  reply: string
  thread_id: string
}

export interface ChatMessage {
  role: 'user' | 'ai'
  content: string
}

/** 读取当前课程的对话历史 */
export const getChatHistory = async (courseId: string): Promise<ChatMessage[]> => {
  const res: any = await api.get('/ai/chat/history', { params: { course_id: courseId } })
  return res?.data?.messages || []
}

/** 保存当前课程的对话历史 */
export const saveChatHistory = async (courseId: string, messages: ChatMessage[]): Promise<void> => {
  await api.post('/ai/chat/history', { course_id: courseId, messages })
}

export interface StreamCallbacks {
  onContent: (text: string) => void
  onEnd: (threadId: string) => void
  onError: (err: string) => void
}

/**
 * 流式 AI 对话（后端代理 SSE，解决 CORS）
 */
export const sendChatMessageStream = async (
  message: string,
  callbacks: StreamCallbacks,
  threadId?: string,
  agentSlug?: string,
): Promise<void> => {
  const token = localStorage.getItem('ischool_access_token')
  const baseUrl = window.location.origin

  try {
    const response = await fetch(`${baseUrl}/api/v1/ai/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify({ message, thread_id: threadId || null, agent_slug: agentSlug || null }),
    })

    if (!response.ok) {
      const err = await response.text()
      callbacks.onError(err || '请求失败')
      return
    }

    const reader = response.body?.getReader()
    if (!reader) { callbacks.onError('无法读取响应'); return }

    const decoder = new TextDecoder()
    let buffer = ''
    let lastThreadId = threadId || ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            if (data.type === 'content') {
              callbacks.onContent(data.content)
            } else if (data.type === 'end') {
              lastThreadId = data.thread_id || lastThreadId
              callbacks.onEnd(lastThreadId)
              return
            }
          } catch { /* skip */ }
        }
      }
    }
    callbacks.onEnd(lastThreadId)
  } catch (e: any) {
    callbacks.onError(e.message || '网络错误')
  }
}
