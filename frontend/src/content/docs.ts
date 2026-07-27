export type WebDocId = 'start' | 'account' | 'planner' | 'analytics' | 'agent' | 'plugin' | 'operations'

export interface WebDocEntry {
  id: WebDocId
  order: string
  title: string
  summary: string
  audience: 'all' | 'admin'
  keywords: string[]
}

// Web 文档只在这里登记。新增、改名或调整权限时，文档中心会自动同步导航和搜索。
export const webDocs: WebDocEntry[] = [
  { id: 'start', order: '01', title: '开始使用', summary: '从课程、计划到专注学习的最短路径', audience: 'all', keywords: ['首页', '课程', '选课', '入门'] },
  { id: 'account', order: '02', title: '账户与手机令牌', summary: '账号密码、邮箱验证码与高风险操作保护', audience: 'all', keywords: ['登录', '邮箱', '安全', '动态码'] },
  { id: 'planner', order: '03', title: '每日计划', summary: '布置任务、绑定课程并记录预计和实际时间', audience: 'all', keywords: ['任务', '课程', '视频', '时间'] },
  { id: 'analytics', order: '04', title: '学习数据', summary: '理解时长、完成率、按时率和统计口径', audience: 'all', keywords: ['统计', '专注', '进度', '完成率'] },
  { id: 'agent', order: '05', title: 'Agent 与 CLI', summary: 'API Key、命令行、OpenAPI 和 MCP 接入', audience: 'all', keywords: ['API', 'CLI', 'MCP', '第三方', '自动化'] },
  { id: 'plugin', order: '06', title: '课程插件开发', summary: '开发和接入第三方网课源插件', audience: 'admin', keywords: ['插件', '课程源', '开发', 'HLS'] },
  { id: 'operations', order: '07', title: '部署与运维', summary: 'Docker、健康检查、备份和公网访问开关', audience: 'admin', keywords: ['部署', 'Docker', '备份', '公网', 'cloudflared'] },
]
