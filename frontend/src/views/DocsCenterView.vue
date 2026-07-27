<template>
  <div class="docs-page">
    <section class="docs-hero">
      <div>
        <span class="eyebrow">ISCHOOL KNOWLEDGE BASE</span>
        <h1>所有说明，一个入口。</h1>
        <p>功能用法、认证安全、Agent 接入和系统运维统一维护，不再到不同页面寻找零散教程。</p>
      </div>
    </section>

    <div class="docs-shell">
      <aside class="docs-sidebar">
        <label class="search-box">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="7" cy="7" r="4.5" stroke="currentColor"/><path d="m10.5 10.5 3 3" stroke="currentColor" stroke-linecap="round"/></svg>
          <input v-model="query" placeholder="搜索文档" />
        </label>
        <nav class="docs-nav">
          <button v-for="doc in filteredDocs" :key="doc.id" :class="{ active: activeId === doc.id }" @click="selectDoc(doc.id)">
            <span>{{ doc.order }}</span><div><strong>{{ doc.title }}</strong><small>{{ doc.summary }}</small></div>
          </button>
          <p v-if="!filteredDocs.length" class="empty-search">没有匹配的文档</p>
        </nav>
        <div class="source-note"><i />现行 Web 文档<br><small>与当前功能和接口保持一致</small></div>
      </aside>

      <main class="doc-reader">
        <header class="reader-header">
          <span>{{ activeDoc.order }} / GUIDE</span>
          <h2>{{ activeDoc.title }}</h2>
          <p>{{ activeDoc.summary }}</p>
        </header>

        <template v-if="activeId === 'start'">
          <DocBlock title="推荐流程">
            <div class="step-grid">
              <button @click="router.push('/select-courses')"><b>1</b><strong>选择课程</strong><span>加入需要学习的课程组或课程</span></button>
              <button @click="router.push('/tasks')"><b>2</b><strong>安排任务</strong><span>绑定课程、视频和预计完成时间</span></button>
              <button @click="router.push('/timer')"><b>3</b><strong>开始学习</strong><span>课程播放与专注计时自动进入统计</span></button>
              <button @click="router.push('/review-stats')"><b>4</b><strong>查看反馈</strong><span>用完成率和学习趋势调整计划</span></button>
            </div>
          </DocBlock>
          <DocBlock title="任务在哪里">
            <p>首页提供常用功能入口；“学习中心”汇总正在学习的课程；“每日计划”负责当天的学习安排；“学习数据”负责复盘。</p>
          </DocBlock>
        </template>

        <template v-else-if="activeId === 'account'">
          <DocBlock title="绑定手机令牌">
            <ol><li>进入个人中心，选择“扫码绑定手机令牌”。</li><li>使用任意兼容 TOTP 的身份验证器扫描二维码。</li><li>输入 6 位动态码完成启用，并离线保存恢复码。</li></ol>
          </DocBlock>
          <DocBlock title="登录与安全操作">
            <p>日常登录使用已绑定邮箱收到的 6 位验证码，不需要输入密码或手机令牌。修改密码、换绑邮箱时必须同时验证当前密码和手机令牌动态码。</p>
            <div class="callout warning"><strong>不要截图保存绑定二维码</strong><span>绑定二维码包含长期 TOTP 密钥；恢复码也只能由本人离线保管。</span></div>
          </DocBlock>
        </template>

        <template v-else-if="activeId === 'planner'">
          <DocBlock title="两种任务">
            <div class="compare-grid"><div><b>普通任务</b><p>适合阅读、整理笔记等事项，可以不绑定课程。</p></div><div><b>课程任务</b><p>至少绑定一门课程，也可继续绑定具体视频。</p></div></div>
          </DocBlock>
          <DocBlock title="时间与状态">
            <p>计划开始时间和预计用时用于安排；点击“开始”记录实际起点；完成时填写实际用时和完成质量。系统据此计算按时率和估时准确度。</p>
            <div class="flow-line"><span>未开始</span><i>→</i><span>进行中</span><i>→</i><span>已完成</span></div>
          </DocBlock>
          <button class="primary-action" @click="router.push('/tasks')">打开每日计划</button>
        </template>

        <template v-else-if="activeId === 'analytics'">
          <DocBlock title="统计口径">
            <ul><li>学习时长来自视频活动和专注活动；两者在同一天重叠时取较大值，避免重复累计。</li><li>完成率 = 已完成任务数 / 任务总数。</li><li>按时率只统计设置了预计完成时间的任务。</li><li>估时准确度比较预计用时与实际填报用时。</li></ul>
          </DocBlock>
          <div class="metric-strip"><div><span>时间</span><strong>视频 / 专注</strong></div><div><span>执行</span><strong>完成 / 按时</strong></div><div><span>进度</span><strong>章节 / 课程</strong></div></div>
          <button class="primary-action" @click="router.push('/review-stats')">打开学习数据</button>
        </template>

        <template v-else-if="activeId === 'agent'">
          <DocBlock title="交给 AI 自动安装">
            <p>复制下面的安装提示词发给 Codex、Claude Code 或其他本地 Agent。它会识别操作系统、下载 CLI、配置 MCP 并执行连通性验证。</p>
            <div class="install-panel">
              <div><span>AI INSTALL PROMPT</span><strong>无需手动拼接命令</strong><small>API Key 到最后一步再提供，不会写进项目仓库。</small></div>
              <button class="primary-action" @click="copyInstallPrompt">复制安装提示词</button>
            </div>
            <CodeSnippet :code="installPrompt" @copy="copyText" />
          </DocBlock>
          <DocBlock title="开发下载地址">
            <div class="download-list">
              <a :href="cliDownloadUrl" download><span>CLI</span><div><strong>ischool_cli.py</strong><small>{{ cliDownloadUrl }}</small></div></a>
              <a :href="mcpDownloadUrl" download><span>MCP</span><div><strong>配置模板</strong><small>{{ mcpDownloadUrl }}</small></div></a>
              <a :href="openApiUrl" target="_blank" rel="noopener"><span>API</span><div><strong>OpenAPI 规范</strong><small>{{ openApiUrl }}</small></div></a>
            </div>
          </DocBlock>
          <DocBlock title="接入步骤">
            <ol><li>在“每日计划 → Agent 接入”创建 API Key，明文只显示一次。</li><li>下载 CLI，并用下方命令配置站点地址和 Key。</li><li>直接运行 CLI，或将其注册为 MCP stdio server。</li></ol>
            <CodeSnippet :code="configCommand" @copy="copyText" />
          </DocBlock>
          <DocBlock title="常用命令">
            <CodeSnippet :code="cliCommands" @copy="copyText" />
          </DocBlock>
          <DocBlock title="MCP 配置">
            <CodeSnippet :code="mcpConfig" @copy="copyText" />
          </DocBlock>
          <div class="action-row"><button class="primary-action" @click="downloadFile('/api/v1/tasks/cli/download', 'ischool_cli.py')">下载 CLI</button><button class="secondary-action" @click="downloadFile('/api/v1/tasks/cli/mcp-config', 'ischool_mcp.json')">下载 MCP 模板</button><button class="secondary-action" @click="openOpenApi">查看 OpenAPI</button></div>
        </template>

        <template v-else-if="activeId === 'plugin'">
          <DocBlock title="插件开发专区">
            <p>插件开发文档包含生命周期、契约模型、认证会话、媒体代理、配置字段和完整示例。该部分仅管理员可见。</p>
            <button class="primary-action" @click="router.push('/docs/plugin')">进入插件开发文档</button>
          </DocBlock>
        </template>

        <template v-else>
          <DocBlock title="本地服务">
            <CodeSnippet code="docker compose up -d postgres backend frontend nginx-alist\ndocker compose ps\nInvoke-WebRequest http://localhost:8080/health" @copy="copyText" />
          </DocBlock>
          <DocBlock title="公网访问">
            <div class="callout safe"><strong>公网默认关闭</strong><span>临时开启使用 cloudflared；使用后立即停止。常规本地启动不会启动隧道。</span></div>
            <CodeSnippet code="docker compose up -d cloudflared\ndocker compose logs --tail 80 cloudflared\ndocker compose stop cloudflared" @copy="copyText" />
          </DocBlock>
          <DocBlock title="维护原则"><ul><li>部署前备份 PostgreSQL，并检查后端迁移日志。</li><li>不要把 .env、API Key、TOTP 密钥或证书私钥写入文档。</li><li>运行后端测试、前端生产构建和健康检查后再发布。</li></ul></DocBlock>
        </template>
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, defineComponent, h, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { webDocs, type WebDocId } from '@/content/docs'

const DocBlock = defineComponent({ props: { title: { type: String, required: true } }, setup(props, { slots }) { return () => h('section', { class: 'doc-block' }, [h('h3', props.title), slots.default?.()]) } })
const CodeSnippet = defineComponent({ props: { code: { type: String, required: true } }, emits: ['copy'], setup(props, { emit }) { return () => h('div', { class: 'code-snippet' }, [h('pre', props.code), h('button', { onClick: () => emit('copy', props.code) }, '复制')]) } })

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const query = ref('')
const visibleDocs = computed(() => webDocs.filter(doc => doc.audience === 'all' || auth.isAdmin))
const filteredDocs = computed(() => {
  const term = query.value.trim().toLowerCase()
  if (!term) return visibleDocs.value
  return visibleDocs.value.filter(doc => [doc.title, doc.summary, ...doc.keywords].join(' ').toLowerCase().includes(term))
})
const requestedId = computed(() => String(route.query.section || 'start') as WebDocId)
const activeId = computed<WebDocId>(() => visibleDocs.value.some(doc => doc.id === requestedId.value) ? requestedId.value : 'start')
const activeDoc = computed(() => visibleDocs.value.find(doc => doc.id === activeId.value) || visibleDocs.value[0])
const baseUrl = computed(() => `${window.location.origin}/api/v1/public`)
const cliDownloadUrl = computed(() => `${window.location.origin}/api/v1/tasks/cli/download`)
const mcpDownloadUrl = computed(() => `${window.location.origin}/api/v1/tasks/cli/mcp-config`)
const openApiUrl = computed(() => `${window.location.origin}/api/v1/public/openapi.json`)
const configCommand = computed(() => `python ischool_cli.py config set --url ${baseUrl.value} --key <api-key>`)
const cliCommands = `python ischool_cli.py task list --json\npython ischool_cli.py task create --date 2026-07-23 --content "复习高数" --type generic --minutes 45\npython ischool_cli.py task start <task-id>\npython ischool_cli.py task complete <task-id> --quality 正好 --minutes 42\npython ischool_cli.py analytics --json`
const mcpConfig = computed(() => JSON.stringify({ mcpServers: { ischool: { command: 'python', args: ['/absolute/path/to/ischool_cli.py', 'mcp'], env: { ISCHOOL_API_KEY: '<api-key>', ISCHOOL_BASE_URL: baseUrl.value } } } }, null, 2))
const installPrompt = computed(() => `请帮我在当前电脑安装并配置 iSchool Agent CLI 与 MCP，按以下要求执行：

站点 API：${baseUrl.value}
CLI 下载：${cliDownloadUrl.value}
MCP 模板：${mcpDownloadUrl.value}
OpenAPI：${openApiUrl.value}

1. 识别当前操作系统，确认 Python 3.10 或更高版本可用；不要安装不必要的第三方依赖。
2. 在用户级工具目录创建 ischool 文件夹，不要放进当前项目仓库；下载 ischool_cli.py，并保留下载来源记录。
3. 运行 “python ischool_cli.py --help” 验证文件可执行，再配置 base URL 为 ${baseUrl.value}。
4. 识别当前 Agent 客户端使用的 MCP 配置文件。修改前先备份，合并名为 ischool 的 stdio server，不得覆盖其他 server。
5. 到需要 API Key 时暂停并告诉我：在 iSchool 的“每日计划 → Agent 接入”创建密钥。密钥不得回显到日志、写入项目文件或提交 Git；优先放到客户端私有环境变量配置。
6. 配置完成后，用 subjects、task list --json 和 analytics --json 做只读连通性测试。未经我确认，不创建、修改或删除学习任务。
7. 最后汇报安装路径、修改过的配置文件、备份位置、验证结果和卸载方法。`)

watch(visibleDocs, () => { if (!visibleDocs.value.some(doc => doc.id === requestedId.value)) selectDoc('start') })
function selectDoc(id: WebDocId) { router.replace({ path: '/docs', query: { section: id } }) }
async function copyText(text: string) { try { await navigator.clipboard.writeText(text); ElMessage.success('已复制') } catch { ElMessage.error('复制失败') } }
async function copyInstallPrompt() { await copyText(installPrompt.value) }
async function downloadFile(url: string, filename: string) {
  try { const response = await fetch(url); if (!response.ok) throw new Error(); const blob = await response.blob(); const link = document.createElement('a'); link.href = URL.createObjectURL(blob); link.download = filename; link.click(); URL.revokeObjectURL(link.href); ElMessage.success(`已下载 ${filename}`) } catch { ElMessage.error('下载失败') }
}
function openOpenApi() { window.open('/api/v1/public/openapi.json', '_blank', 'noopener') }
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;
.docs-page { max-width: 1180px; margin: 0 auto; padding: 18px 20px 56px; color: $text-primary; }
.docs-hero { padding: 26px 28px; border: 1px solid #dedbd2; border-left: 4px solid #245346; border-radius: 4px; background: rgba(250,249,245,.72); }
.eyebrow { font-size: 10px; letter-spacing: .18em; color: #99714f; }
.docs-hero h1 { margin: 10px 0 8px; font: 500 clamp(30px, 4vw, 42px)/1.08 $font-display; }
.docs-hero p { max-width: 760px; margin: 0; color: $text-secondary; line-height: 1.7; }
.docs-shell { min-width: 0; display: grid; grid-template-columns: 260px minmax(0, 1fr); gap: 28px; margin-top: 24px; align-items: start; }
.docs-sidebar { min-width: 0; position: sticky; top: 78px; padding: 12px; border: 1px solid #dedbd2; border-radius: 4px; background: rgba(250,249,245,.72); }
.search-box { height: 40px; display: flex; align-items: center; gap: 9px; padding: 0 10px; border: 1px solid #e1ded5; border-radius: 3px; color: $text-placeholder; background: rgba(255,255,255,.55); }.search-box input { width: 100%; border: 0; outline: 0; color: $text-primary; background: transparent; font: inherit; }
.docs-nav { display: grid; gap: 2px; margin-top: 10px; }.docs-nav button { width: 100%; display: grid; grid-template-columns: 28px 1fr; gap: 8px; padding: 10px; border: 0; border-radius: 2px; text-align: left; color: $text-secondary; background: transparent; cursor: pointer; }.docs-nav button:hover { background: rgba(255,255,255,.65); }.docs-nav button.active { color: $primary-dark; background: #f3eee6; box-shadow: inset 2px 0 #c96442; }.docs-nav button > span { padding-top: 2px; font: 11px $font-mono; color: $text-placeholder; }.docs-nav strong,.docs-nav small { display: block; }.docs-nav strong { font-size: 13px; }.docs-nav small { margin-top: 3px; overflow: hidden; font-size: 11px; color: $text-placeholder; text-overflow: ellipsis; white-space: nowrap; }
.source-note { margin: 16px 4px 2px; padding-top: 14px; border-top: 1px solid $border-light; font-size: 11px; color: $text-secondary; line-height: 1.6; }.source-note i { display: inline-block; width: 7px; height: 7px; margin-right: 7px; border-radius: 50%; background: #2fa36a; box-shadow: 0 0 0 4px rgba(47,163,106,.1); }.source-note small { color: $text-placeholder; }
.empty-search { padding: 20px 8px; text-align: center; color: $text-placeholder; }
.doc-reader { min-width: 0; min-height: 650px; padding: 10px 0 44px; }.reader-header { padding: 12px 0 24px; border-bottom: 1px solid rgba(49,48,44,.12); }.reader-header > span { font: 11px $font-mono; letter-spacing: .15em; color: $primary-color; }.reader-header h2 { margin: 9px 0 6px; font: 500 clamp(30px, 4vw, 44px)/1.1 $font-display; }.reader-header p { margin: 0; color: $text-secondary; }
.doc-block { margin-top: 34px; }.doc-block :deep(h3) { margin: 0 0 14px; font: 500 22px $font-display; }.doc-block p,.doc-block li { color: $text-regular; line-height: 1.85; }.doc-block ol,.doc-block ul { padding-left: 22px; }
.step-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }.step-grid button { min-height: 112px; padding: 18px; border: 1px solid #dedbd2; border-radius: 4px; text-align: left; background: rgba(255,255,255,.45); cursor: pointer; }.step-grid button:hover { border-color: #b8b3a9; background: rgba(255,255,255,.75); }.step-grid b { display: block; width: 24px; height: 24px; margin-bottom: 14px; border-radius: 3px; text-align: center; font: 11px/24px $font-mono; color: #fff; background: #245346; }.step-grid strong,.step-grid span { display: block; }.step-grid span { margin-top: 5px; font-size: 12px; color: $text-placeholder; }
.compare-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }.compare-grid > div { padding: 18px; border: 1px solid #dedbd2; border-radius: 4px; background: rgba(255,255,255,.45); }.compare-grid p { margin-bottom: 0; font-size: 13px; }
.flow-line { display: flex; align-items: center; gap: 10px; margin-top: 20px; }.flow-line span { padding: 8px 12px; border-radius: 3px; color: #245346; background: #e6f0eb; }.flow-line i { color: $text-placeholder; font-style: normal; }
.callout { display: grid; gap: 5px; margin-top: 18px; padding: 15px 16px; border-radius: 3px; }.callout.warning { color: #7b432f; background: #fff0e4; border-left: 3px solid #d97954; }.callout.safe { color: #245346; background: #e6f0eb; border-left: 3px solid #3b8c69; }.callout span { font-size: 12px; line-height: 1.7; opacity: .8; }
.metric-strip { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 30px 0; }.metric-strip div { padding: 16px; border-radius: 3px; color: #f6efe4; background: #245346; }.metric-strip span,.metric-strip strong { display: block; }.metric-strip span { font-size: 11px; opacity: .6; }.metric-strip strong { margin-top: 8px; font: 500 17px $font-display; }
.code-snippet { position: relative; margin-top: 14px; border-radius: 4px; overflow: hidden; background: #1c2824; }.code-snippet :deep(pre) { margin: 0; padding: 18px 72px 18px 18px; overflow-x: auto; color: #e9decf; font: 12px/1.8 $font-mono; white-space: pre-wrap; }.code-snippet :deep(button) { position: absolute; top: 10px; right: 10px; padding: 5px 9px; border: 1px solid rgba(255,255,255,.14); border-radius: 3px; color: rgba(255,255,255,.72); background: rgba(255,255,255,.08); cursor: pointer; }
.install-panel { display: flex; align-items: center; justify-content: space-between; gap: 18px; padding: 16px; border: 1px solid #d8d4ca; border-left: 3px solid #245346; background: rgba(255,255,255,.42); }.install-panel span,.install-panel strong,.install-panel small { display: block; }.install-panel span { color: #99714f; font: 10px $font-mono; letter-spacing: .12em; }.install-panel strong { margin-top: 5px; }.install-panel small { margin-top: 3px; color: $text-placeholder; }
.download-list { display: grid; border-top: 1px solid #dedbd2; }.download-list a { display: grid; grid-template-columns: 48px 1fr; gap: 12px; align-items: center; padding: 14px 4px; border-bottom: 1px solid #dedbd2; color: $text-primary; text-decoration: none; }.download-list a:hover strong { color: $primary-color; }.download-list > a > span { color: #99714f; font: 10px $font-mono; letter-spacing: .08em; }.download-list strong,.download-list small { display: block; }.download-list small { margin-top: 3px; overflow: hidden; color: $text-placeholder; font: 11px $font-mono; text-overflow: ellipsis; white-space: nowrap; }
.primary-action,.secondary-action { padding: 10px 16px; border-radius: 4px; font: 13px $font-family; cursor: pointer; }.primary-action { border: 0; color: #fff; background: #b85e3f; }.secondary-action { border: 1px solid #d5d1c7; color: $text-regular; background: rgba(255,255,255,.55); }.action-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 28px; }
@media (max-width: 860px) { .docs-page { padding: 8px 12px 90px; }.docs-hero { padding: 24px 22px; }.docs-shell { width: 100%; grid-template-columns: minmax(0, 1fr); gap: 10px; }.docs-sidebar { width: 100%; box-sizing: border-box; position: static; padding: 10px; overflow: hidden; }.docs-nav { min-width: 0; max-width: 100%; display: flex; overflow-x: auto; padding-bottom: 4px; }.docs-nav button { min-width: 155px; grid-template-columns: 22px 1fr; }.source-note { display: none; }.doc-reader { width: 100%; box-sizing: border-box; padding: 12px 8px 30px; }.step-grid,.compare-grid { grid-template-columns: 1fr; } }
@media (max-width: 520px) { .docs-hero h1 { font-size: 32px; }.docs-hero p { font-size: 13px; }.metric-strip { grid-template-columns: 1fr; }.flow-line { gap: 6px; }.flow-line span { padding: 7px 9px; font-size: 12px; }.install-panel { align-items: flex-start; flex-direction: column; }.download-list a { grid-template-columns: 38px minmax(0, 1fr); } }
</style>
