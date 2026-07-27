<template>
  <div class="plugin-doc page-container">
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">插件开发文档</h1>
        <p class="page-subtitle">构建兼容 iSchool 的网课源插件，轻松接入三方教学平台</p>
      </div>
      <el-button type="primary" size="small" @click="handleScrollToTop" v-show="showBackTop">
        <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M7 12V3M3 6l4-4 4 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
        回到顶部
      </el-button>
    </div>

    <!-- ── 概述 ── -->
    <section class="doc-section" id="overview">
      <div class="section-icon overview-icon">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><circle cx="10" cy="10" r="8" stroke="currentColor" stroke-width="1.5"/><path d="M10 6v4l2.5 2.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
      </div>
      <div class="section-content">
        <h2 class="section-title">概述</h2>
        <p class="section-desc">
          iSchool 插件框架允许开发者将任意三方网课平台（如启航教育、沪江网校等）
          无缝接入系统。插件接入后，用户可像浏览本地课程一样浏览、搜索、播放三方平台的视频。
        </p>

        <div class="feature-grid">
          <div class="feature-item">
            <span class="feature-dot auth" />
            <div><strong>账号托管</strong><span class="feature-desc">框架安全加密存储凭据，自动管理会话生命周期</span></div>
          </div>
          <div class="feature-item">
            <span class="feature-dot catalog" />
            <div><strong>目录同步</strong><span class="feature-desc">一键同步课程到本地，增量更新保持最新</span></div>
          </div>
          <div class="feature-item">
            <span class="feature-dot media" />
            <div><strong>媒体代理</strong><span class="feature-desc">自动防盗链代理、多码率 HLS Master Playlist</span></div>
          </div>
          <div class="feature-item">
            <span class="feature-dot config" />
            <div><strong>动态配置</strong><span class="feature-desc">前端自动渲染配置表单，支持清晰度等运行时切换</span></div>
          </div>
        </div>
      </div>
    </section>

    <!-- ── 四步核心流程 ── -->
    <section class="doc-section" id="core-flow">
      <div class="section-icon flow-icon">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M2 10h4l2-3 4 6 2-3h4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </div>
      <div class="section-content">
        <h2 class="section-title">核心流程（四步）</h2>
        <p class="section-desc">每个插件遵循统一的四步生命周期，框架自动管理编排与异常处理。</p>

        <div class="flow-steps">
          <div class="flow-step" v-for="(step, idx) in flowSteps" :key="idx">
            <div class="step-number">{{ idx + 1 }}</div>
            <div class="step-body">
              <div class="step-title">{{ step.title }}</div>
              <code class="step-method">{{ step.method }}</code>
              <p class="step-desc">{{ step.desc }}</p>
              <div class="step-note">{{ step.note }}</div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ── 快速开始 ── -->
    <section class="doc-section" id="quick-start">
      <div class="section-icon quickstart-icon">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M10 2v4M10 14v4M18 10h-4M6 10H2M15.5 4.5l-2.8 2.8M7.3 12.7l-2.8 2.8M15.5 15.5l-2.8-2.8M7.3 7.3L4.5 4.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
      </div>
      <div class="section-content">
        <h2 class="section-title">快速开始</h2>
        <p class="section-desc">创建一个插件只需 5 步。以下以接入一个真实三方网课平台为例。</p>

        <div class="step-guide">
          <div class="guide-step">
            <div class="guide-step-header">
              <span class="guide-step-badge">1</span>
              <h3>创建插件文件</h3>
            </div>
            <p>在 <code>backend/app/plugins/builtin/</code> 目录下创建 <code>my_plugin.py</code>，引入所需符号：</p>
            <code-block :code="codeImports" lang="python" />
          </div>

          <div class="guide-step">
            <div class="guide-step-header">
              <span class="guide-step-badge">2</span>
              <h3>声明元数据</h3>
            </div>
            <p>定义类属性 <code>metadata</code>，配置唯一标识、展示名、版本等信息：</p>
            <code-block :code="codeMetadata" lang="python" />
          </div>

          <div class="guide-step">
            <div class="guide-step-header">
              <span class="guide-step-badge">3</span>
              <h3>实现登录</h3>
            </div>
            <p>实现 <code>login()</code> 方法，向三方系统发送登录请求：</p>
            <code-block :code="codeLogin" lang="python" />
          </div>

          <div class="guide-step">
            <div class="guide-step-header">
              <span class="guide-step-badge">4</span>
              <h3>实现目录拉取</h3>
            </div>
            <p>实现 <code>fetch_catalog()</code> 方法，将三方系统的课程 JSON 转为统一格式：</p>
            <code-block :code="codeCatalog" lang="python" />
          </div>

          <div class="guide-step">
            <div class="guide-step-header">
              <span class="guide-step-badge">5</span>
              <h3>实现媒体解析</h3>
            </div>
            <p>实现 <code>resolve_media()</code> 方法，返回可播放的 m3u8 地址：</p>
            <code-block :code="codeMedia" lang="python" />
          </div>

          <div class="guide-step complete">
            <div class="guide-step-header">
              <span class="guide-step-badge done">✓</span>
              <h3>完成！注册插件</h3>
            </div>
            <p>使用 <code>@register_plugin</code> 装饰器注册，框架会自动发现：</p>
            <code-block :code="codeRegister" lang="python" />
            <p class="guide-result">重启后端后，插件会自动出现在"课程源 → 添加插件源"列表中。</p>
          </div>
        </div>
      </div>
    </section>

    <!-- ── ConfigField 配置字段 ── -->
    <section class="doc-section" id="config-fields">
      <div class="section-icon config-icon">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><circle cx="10" cy="10" r="3" stroke="currentColor" stroke-width="1.5"/><path d="M10 1v2M10 17v2M19 10h-2M3 10H1M16.5 3.5l-1.4 1.4M4.9 15.1l-1.4 1.4M16.5 16.5l-1.4-1.4M4.9 4.9L3.5 3.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
      </div>
      <div class="section-content">
        <h2 class="section-title">配置字段系统</h2>
        <p class="section-desc">
          通过 <code>ConfigField</code> 声明额外配置项，框架自动在管理界面渲染表单。
          账号（username）和密码（password）为内建字段，无需声明。
        </p>

        <code-block :code="codeConfigField" lang="python" />

        <div class="config-table">
          <div class="ct-header">
            <span class="ct-col-name">属性</span>
            <span class="ct-col-type">类型</span>
            <span class="ct-col-required">必填</span>
            <span class="ct-col-desc">说明</span>
          </div>
          <div class="ct-row" v-for="row in configFieldProps" :key="row.name">
            <span class="ct-col-name"><code>{{ row.name }}</code></span>
            <span class="ct-col-type"><code class="type-tag">{{ row.type }}</code></span>
            <span class="ct-col-required"><span :class="row.required ? 'tag-required' : 'tag-optional'">{{ row.required ? '是' : '否' }}</span></span>
            <span class="ct-col-desc">{{ row.desc }}</span>
          </div>
        </div>
      </div>
    </section>

    <!-- ── 清晰度选择标准 ── -->
    <section class="doc-section" id="quality-standard">
      <div class="section-icon quality-icon">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><rect x="2" y="4" width="16" height="12" rx="2" stroke="currentColor" stroke-width="1.5"/><path d="M7 8v4l3-2-3-2z" fill="currentColor"/><circle cx="13" cy="10" r="1" fill="currentColor"/><circle cx="15" cy="10" r="1" fill="currentColor"/></svg>
      </div>
      <div class="section-content">
        <h2 class="section-title">清晰度选择标准</h2>
        <p class="section-desc">
          所有支持多码率的<strong>必须</strong>声明 <code>key="quality"</code> 的 <code>ConfigField</code>，
          并在 <code>resolve_media</code> 中通过 <code>ctx.config.get("quality")</code> 读取当前选择的清晰度。
        </p>

        <div class="quality-card">
          <div class="quality-card-header">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M8 2L2 8l6 6 6-6-6-6z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M8 5v3l2 1" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>
            标准规范
          </div>
          <ol class="quality-rules">
            <li><strong>配置字段：</strong>使用 <code>type="select"</code>，<code>key="quality"</code>，<code>options</code> 列出可选清晰度。</li>
            <li><strong>读取方式：</strong>在 <code>resolve_media()</code> 中通过 <code>ctx.config.get("quality", "默认值")</code> 获取。</li>
            <li><strong>运行时切换：</strong>后端视频服务通过 <code>config_override</code> 传入清晰度参数，插件无需额外处理。</li>
            <li><strong>回归兼容：</strong>旧绑定未配置 quality 时，使用 <code>default</code> 值降级。</li>
          </ol>
        </div>

        <p class="section-desc" style="margin-top: 20px;">标准示例——声明清晰度配置字段：</p>
        <code-block :code="codeQualityField" lang="python" />
        <p class="section-desc" style="margin-top: 16px;">在 <code>resolve_media</code> 中读取：</p>
        <code-block :code="codeQualityRead" lang="python" />
      </div>
    </section>

    <!-- ── PluginContext API ── -->
    <section class="doc-section" id="plugin-context">
      <div class="section-icon api-icon">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M4 4h12v12H4V4z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M7 7h6M7 10h6M7 13h4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
      </div>
      <div class="section-content">
        <h2 class="section-title">PluginContext API</h2>
        <p class="section-desc">
          <code>PluginContext</code> 是插件的运行上下文，内置 HTTP 客户端、配置访问和日志功能。
          框架每次调用请求插件前都会创建一个新的上下文，用完自动关闭。
        </p>

        <div class="api-methods">
          <div class="api-method" v-for="method in apiMethods" :key="method.signature">
            <div class="api-signature">
              <code>{{ method.signature }}</code>
              <el-tag v-if="method.tag" :type="method.tagType || 'info'" size="small">{{ method.tag }}</el-tag>
            </div>
            <p class="api-desc">{{ method.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- ── 数据契约 ── -->
    <section class="doc-section" id="data-contracts">
      <div class="section-icon contract-icon">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M5 3h10v14H5V3z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M8 7h4M8 10h4M8 13h2" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
      </div>
      <div class="section-content">
        <h2 class="section-title">数据契约</h2>
        <p class="section-desc">插件与框架之间通过 Pydantic 模型交换数据，以下是核心数据契约：</p>

        <div class="contract-grid">
          <div class="contract-card" v-for="ct in contracts" :key="ct.name">
            <div class="contract-name">{{ ct.name }}</div>
            <div class="contract-desc">{{ ct.desc }}</div>
          </div>
        </div>
      </div>
    </section>

    <!-- ── 完整示例 ── -->
    <section class="doc-section" id="full-example">
      <div class="section-icon example-icon">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M2 4h16v12H2V4z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M6 2v4M14 2v4M2 8h16" stroke="currentColor" stroke-width="1.5"/></svg>
      </div>
      <div class="section-content">
        <h2 class="section-title">完整示例插件</h2>
        <p class="section-desc">
          项目中内置了 <code>example_plugin.py</code> 示例插件，包含完整的四步实现和假数据展示。
          可直接将其作为模板，替换真实 API 调用即可投入使用。
          <el-button type="primary" link size="small" @click="showExample = !showExample">
            {{ showExample ? '收起代码' : '展开完整代码' }}
          </el-button>
        </p>

        <Transition name="fade">
          <div v-if="showExample" class="example-block">
            <code-block :code="codeFullExample" lang="python" />
          </div>
        </Transition>
      </div>
    </section>

    <!-- ── 最佳实践 ── -->
    <section class="doc-section" id="best-practice">
      <div class="section-icon tips-icon">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><circle cx="10" cy="10" r="7" stroke="currentColor" stroke-width="1.5"/><path d="M10 7v4M10 13v.01" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
      </div>
      <div class="section-content">
        <h2 class="section-title">最佳实践</h2>

        <div class="tips-list">
          <div class="tip-item">
            <div class="tip-marker do">DO</div>
            <div class="tip-body">
              <strong>保持插件无状态</strong>
              <p>不要把 token 或 session 存到 <code>self</code> 上。框架会缓存 <code>AuthSession</code> 并在过期前复用，无状态设计确保缓存机制正常工作。</p>
            </div>
          </div>
          <div class="tip-item">
            <div class="tip-marker do">DO</div>
            <div class="tip-body">
              <strong>使用 ctx 提供的 HTTP 客户端</strong>
              <p>框架的 <code>ctx.http</code> 已配置超时、重定向和 User-Agent，且由框架统一管理连接池生命周期，无需自行创建 <code>requests.Session</code>。</p>
            </div>
          </div>
          <div class="tip-item">
            <div class="tip-marker do">DO</div>
            <div class="tip-body">
              <strong>使用规范的异常类型</strong>
              <p>登录失败抛 <code>PluginAuthError</code>、目录拉取失败抛 <code>CatalogFetchError</code>、媒体解析失败抛 <code>MediaResolveError</code>。框架据此向上层呈现友好的错误信息。</p>
            </div>
          </div>
          <div class="tip-item">
            <div class="tip-marker do">DO</div>
            <div class="tip-body">
              <strong>声明清晰的 ConfigField 选项</strong>
              <p>为 <code>help_text</code> 和 <code>placeholder</code> 提供中文说明，前端管理员界面会直接展示这些提示。</p>
            </div>
          </div>
          <div class="tip-item">
            <div class="tip-marker dont">DON'T</div>
            <div class="tip-body">
              <strong>不要硬编码插件检查</strong>
              <p>框架层（如 <code>video_service.py</code>）不应出现 <code>binding.plugin_key == "ixuecheng"</code> 这种分支。所有差异行为应封装在插件内部。</p>
            </div>
          </div>
          <div class="tip-item">
            <div class="tip-marker dont">DON'T</div>
            <div class="tip-body">
              <strong>不要将敏感信息写入 media_ref</strong>
              <p><code>media_ref</code> 会随目录缓存持久化存储，仅放置解析媒体所需的引用 ID。敏感 token 应通过 <code>session</code> 传递。</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>

  <!-- 目录导航 -->
  <nav class="doc-toc" v-show="showToc">
    <div class="toc-title">目录</div>
    <a v-for="item in tocItems" :key="item.id" :href="'#' + item.id" class="toc-item" :class="{ active: activeToc === item.id }" @click.prevent="scrollTo(item.id)">{{ item.label }}</a>
  </nav>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import CodeBlock from './CodeBlock.vue'

const showExample = ref(false)
const showBackTop = ref(false)
const showToc = ref(false)
const activeToc = ref('')

const flowSteps = [
  { title: '登录', method: 'login(ctx, credentials) → AuthSession', desc: '使用账号密码向三方系统发起登录请求，获取访问令牌。', note: '框架自动缓存会话，过期后自动重登，无需在插件内维护登录状态。' },
  { title: '拉取目录', method: 'fetch_catalog(ctx, session) → RemoteCatalog', desc: '请求课程列表接口，解析 JSON 为统一格式的 RemoteCatalog。', note: '使用 RemoteLesson.media_ref 存放解析媒体所需的引用信息（如 videoId），框架不解释其内容。' },
  { title: '解析媒体', method: 'resolve_media(ctx, session, lesson) → MediaSource', desc: '根据 media_ref 中的信息，获取具体课时的 m3u8/mp4 播放地址。', note: '支持多码率的插件应在此处根据 ctx.config.quality 选择对应分辨率。' },
  { title: '获取播放列表', method: 'fetch_playlist(ctx, media) → str（可选重写）', desc: '请求 m3u8 地址获取播放列表文本。框架提供默认实现。', note: '若三方系统需要额外签名或解密，可重写此方法。' },
]

const configFieldProps = [
  { name: 'key', type: 'str', required: true, desc: '字段键名，最终出现在 config 字典中，如 "quality"' },
  { name: 'label', type: 'str', required: true, desc: '表单显示名，如 "视频清晰度"' },
  { name: 'type', type: 'str', required: false, desc: '字段类型：text / password / url / number / boolean / select' },
  { name: 'required', type: 'bool', required: false, desc: '是否必填，默认为 true' },
  { name: 'default', type: 'any', required: false, desc: '默认值，未配置时使用' },
  { name: 'placeholder', type: 'str', required: false, desc: '输入框占位提示文本' },
  { name: 'help_text', type: 'str', required: false, desc: '字段说明，显示在表单下方' },
  { name: 'options', type: 'list', required: false, desc: '仅 type=select 时有效，格式 [{label, value}]' },
]

const apiMethods = [
  { signature: 'ctx.get(path, **kwargs) → Response', desc: '发起 GET 请求。path 为相对路径时自动拼接到 base_url。', tag: '常用' },
  { signature: 'ctx.post(path, **kwargs) → Response', desc: '发起 POST 请求。支持 json=、data=、headers= 等 httpx 参数。', tag: '常用' },
  { signature: 'ctx.request(method, path, **kwargs) → Response', desc: '通用请求方法，用于 GET/POST 以外的 HTTP 方法。', tag: '' },
  { signature: 'ctx.url(path) → str', desc: '将相对路径拼接到 base_url；已是绝对 URL 则原样返回。', tag: '工具' },
  { signature: 'ctx.apply_session(cookies, headers)', desc: '将会话的 cookie 和 header 设置到当前 HTTP 客户端，后续请求自动携带。', tag: '' },
  { signature: 'ctx.config → dict', desc: '插件的运行时配置字典，包含用户绑定时填写的自定义配置项（如 quality）。', tag: '配置', tagType: 'warning' },
]

const contracts = [
  { name: 'PluginCredentials', desc: '登录凭据，包含 username / password / base_url / config' },
  { name: 'AuthSession', desc: '登录会话，包含 token / cookies / headers / expires_at / raw' },
  { name: 'RemoteLesson', desc: '远端课时，包含 external_id / title / order / duration / media_ref / extra' },
  { name: 'RemoteCourse', desc: '远端课程，包含 external_id / title / description / cover_url / lessons / extra' },
  { name: 'RemoteCatalog', desc: '课程目录，包含 courses 列表和 lesson_count 属性' },
  { name: 'MediaSource', desc: '可播放媒体，包含 kind(m3u8|mp4) / url / headers / extra' },
]

const tocItems = [
  { id: 'overview', label: '概述' },
  { id: 'core-flow', label: '核心流程' },
  { id: 'quick-start', label: '快速开始' },
  { id: 'config-fields', label: '配置字段' },
  { id: 'quality-standard', label: '清晰度标准' },
  { id: 'plugin-context', label: 'PluginContext' },
  { id: 'data-contracts', label: '数据契约' },
  { id: 'full-example', label: '完整示例' },
  { id: 'best-practice', label: '最佳实践' },
]

const codeImports = `from app.plugins import (
    AuthSession, CatalogFetchError, ConfigField,
    CoursePlugin, MediaResolveError, MediaSource,
    PluginAuthError, PluginContext,
    PluginCredentials, PluginMetadata,
    RemoteCatalog, RemoteCourse, RemoteLesson,
    register_plugin,
)`

const codeMetadata = `@register_plugin
class MyLmsPlugin(CoursePlugin):

    metadata = PluginMetadata(
        key="my_lms",                     # 唯一标识 [a-z0-9_]
        name="我的网校",
        version="1.0.0",
        author="Your Name",
        description="接入我的网校平台",
        homepage=None,
        logo_url=None,  # 提供平台图标 URL，不提供则使用默认图标
        requires_credentials=True,
        default_base_url="https://my-lms.example.com",
        config_fields=[],
    )`

const codeLogin = `def login(self, ctx, credentials):
    resp = ctx.post("/api/login", json={
        "username": credentials.username,
        "password": credentials.password,
    })
    resp.raise_for_status()
    data = resp.json()
    if data.get("code") != 0:
        raise PluginAuthError(data.get("msg", "登录失败"))
    return AuthSession(
        token=data["data"]["token"],
        headers={"Authorization": f"Bearer {data['data']['token']}"},
        expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
    )`

const codeCatalog = `def fetch_catalog(self, ctx, session):
    resp = ctx.get("/api/courses")
    resp.raise_for_status()
    data = resp.json()
    courses = []
    for c in data["courses"]:
        lessons = [
            RemoteLesson(
                external_id=le["id"],
                title=le["title"],
                order=idx,
                media_ref={"video_id": le["videoId"]},
            )
            for idx, le in enumerate(c["lessons"])
        ]
        courses.append(RemoteCourse(
            external_id=c["id"],
            title=c["title"],
            lessons=lessons,
        ))
    return RemoteCatalog(courses=courses)`

const codeMedia = `def resolve_media(self, ctx, session, lesson):
    video_id = lesson.media_ref.get("video_id")
    if not video_id:
        raise MediaResolveError("缺少 video_id")
    quality = ctx.config.get("quality", "hd")
    resp = ctx.get("/api/play", params={
        "videoId": video_id,
        "quality": quality,
    })
    resp.raise_for_status()
    m3u8_url = resp.json()["data"]["url"]
    return MediaSource(
        kind="m3u8",
        url=m3u8_url,
    )`

const codeRegister = `# 在文件末尾无额外操作——@register_plugin 已注册
# 框架通过 discover_builtin() 自动发现并注册所有带装饰器的插件`

const codeConfigField = `ConfigField(
    key="quality",              # 配置键
    label="视频清晰度",          # 前端显示名
    type="select",              # 控件类型
    required=False,             # 非必填
    default="1",                # 默认值
    help_text="选择拉取的视频清晰度",  # 帮助提示
    options=[
        {"label": "480p (标清)", "value": "1"},
        {"label": "720p (高清)", "value": "2"},
        {"label": "1080p (超清)", "value": "3"},
    ],
)`

const codeQualityField = `metadata = PluginMetadata(
    key="my_lms",
    name="我的网校",
    ...
    logo_url=None,  # 不提供使用默认图标
    config_fields=[
        ConfigField(
            key="quality",
            label="视频清晰度",
            type="select",
            required=False,
            default="1",
            help_text="选择拉取的视频清晰度，较高的清晰度需要更好的网络带宽",
            options=[
                {"label": "480p (标清)", "value": "1"},
                {"label": "720p (高清)", "value": "2"},
                {"label": "1080p (超清)", "value": "3"},
            ],
        ),
    ],
)`

const codeQualityRead = `def resolve_media(self, ctx, session, lesson):
    # 读取用户选择的清晰度（标准方式）
    quality = ctx.config.get("quality", "1")

    # 根据清晰度获取对应 m3u8 地址
    resp = ctx.get("/api/play", params={
        "videoId": lesson.media_ref["video_id"],
        "quality": quality,
    })
    ...`

const codeFullExample = `"""示例插件（Demo LMS）—— 可运行的模板"""

from datetime import datetime, timedelta, timezone
from app.plugins import (
    AuthSession, CatalogFetchError, ConfigField,
    CoursePlugin, MediaResolveError, MediaSource,
    PluginAuthError, PluginContext,
    PluginCredentials, PluginMetadata,
    RemoteCatalog, RemoteCourse, RemoteLesson,
    register_plugin,
)

# ── 假数据 ────────────────────────────────────────
_FAKE_DB = {
    "demo": {
        "courses": [
            {
                "id": "c-101",
                "title": "Python 入门",
                "lessons": [
                    {"id": "l-1001", "title": "第1讲 环境搭建",
                     "video": "v-1001", "dur": 720.0},
                    {"id": "l-1002", "title": "第2讲 变量与类型",
                     "video": "v-1002", "dur": 810.0},
                ],
            },
        ]
    }
}

@register_plugin
class DemoLmsPlugin(CoursePlugin):

    metadata = PluginMetadata(
        key="demo_lms",
        name="示例网课系统",
        version="1.0.0",
        author="iSchool",
        description="演示插件框架的示例插件",
        requires_credentials=True,
        default_base_url="https://demo-lms.example.com",
        config_fields=[
            ConfigField(
                key="quality",
                label="视频清晰度",
                type="select",
                required=False,
                default="hd",
                help_text="选择拉取的清晰度",
                options=[
                    {"label": "高清", "value": "hd"},
                    {"label": "标清", "value": "sd"},
                ],
            ),
        ],
    )

    def login(self, ctx, credentials):
        if credentials.username not in _FAKE_DB:
            raise PluginAuthError("账号或密码错误")
        token = f"demo-token-{credentials.username}"
        return AuthSession(
            token=token,
            headers={"Authorization": f"Bearer {token}"},
            expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
        )

    def fetch_catalog(self, ctx, session):
        record = _FAKE_DB.get(session.raw.get("username"))
        if not record:
            raise CatalogFetchError("会话无效")
        courses = []
        for c in record["courses"]:
            lessons = [
                RemoteLesson(
                    external_id=le["id"],
                    title=le["title"],
                    order=idx,
                    duration=le.get("dur"),
                    media_ref={"video_id": le["video"]},
                )
                for idx, le in enumerate(c["lessons"])
            ]
            courses.append(RemoteCourse(
                external_id=c["id"],
                title=c["title"],
                lessons=lessons,
            ))
        return RemoteCatalog(courses=courses)

    def resolve_media(self, ctx, session, lesson):
        video_id = lesson.media_ref.get("video_id")
        if not video_id:
            raise MediaResolveError("缺少 video_id")
        quality = ctx.config.get("quality", "hd")
        m3u8_url = f"https://example.com/vod/{video_id}_{quality}.m3u8"
        return MediaSource(
            kind="m3u8",
            url=m3u8_url,
            headers={"Authorization": f"Bearer {session.token}"},
        )`

function handleScrollToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function scrollTo(id: string) {
  const el = document.getElementById(id)
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

let observer: IntersectionObserver | null = null

onMounted(() => {
  observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          activeToc.value = entry.target.id
        }
      }
    },
    { rootMargin: '-80px 0px -60% 0px', threshold: 0 }
  )
  for (const item of tocItems) {
    const el = document.getElementById(item.id)
    if (el) observer.observe(el)
  }
  showToc.value = window.innerWidth >= 1200

  window.addEventListener('scroll', () => {
    showBackTop.value = window.scrollY > 600
  })
})

onUnmounted(() => {
  observer?.disconnect()
})
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.plugin-doc {
  max-width: 960px;
  padding-bottom: 80px;
}

.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 32px;
  gap: 16px;
}

.page-header-left {
  flex: 1;
}

.page-subtitle {
  margin: 6px 0 0;
  font-size: $font-size-base;
  color: $text-secondary;
  line-height: 1.6;
}

// ─── 文档区块 ────────────────────────────────────
.doc-section {
  display: flex;
  gap: 16px;
  margin-bottom: 40px;
  scroll-margin-top: 80px;
}

.section-icon {
  width: 40px;
  height: 40px;
  border-radius: $border-radius-base;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2px;

  &.overview-icon { background: $primary-soft; color: $primary-color; }
  &.flow-icon { background: rgba($primary-color, 0.1); color: $primary-color; }
  &.quickstart-icon { background: rgba($success-color, 0.1); color: $success-color; }
  &.config-icon { background: rgba($warning-color, 0.12); color: $warning-color; }
  &.quality-icon { background: $primary-soft; color: $primary-color; }
  &.api-icon { background: rgba($primary-color, 0.08); color: $primary-color; }
  &.contract-icon { background: rgba($primary-color, 0.1); color: $primary-color; }
  &.example-icon { background: rgba($success-color, 0.1); color: $success-color; }
  &.tips-icon { background: rgba($danger-color, 0.1); color: $danger-color; }
}

.section-content {
  flex: 1;
  min-width: 0;
}

.section-content .section-title {
  margin: 0 0 10px;
  font-family: $font-display;
  font-size: $font-size-xl;
  font-weight: $font-weight-medium;
  color: $text-primary;
  letter-spacing: -0.01em;
}

.section-desc {
  font-size: $font-size-base;
  color: $text-regular;
  line-height: 1.7;
  margin: 0 0 16px;

  code {
    font-family: $font-mono;
    font-size: 13px;
    background: rgba(0, 0, 0, 0.04);
    padding: 1px 6px;
    border-radius: 4px;
    color: $primary-dark;
  }

  strong {
    color: $text-primary;
    font-weight: $font-weight-bold;
  }
}

// ─── 特性网格 ────────────────────────────────────
.feature-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;
  margin-top: 16px;
}

.feature-item {
  @include glass(0.6, 10px);
  border-radius: $border-radius-base;
  padding: 14px 16px;
  display: flex;
  gap: 10px;
  align-items: flex-start;

  strong {
    display: block;
    font-size: $font-size-sm;
    color: $text-primary;
    margin-bottom: 3px;
  }
}

.feature-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
  margin-top: 5px;

  &.auth { background: $primary-color; }
  &.catalog { background: $primary-color; }
  &.media { background: $success-color; }
  &.config { background: $warning-color; }
}

.feature-desc {
  display: block;
  font-size: 12px;
  color: $text-secondary;
  line-height: 1.5;
}

// ─── 流程步骤 ────────────────────────────────────
.flow-steps {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin-top: 16px;
}

.flow-step {
  display: flex;
  gap: 14px;
  align-items: flex-start;
  @include glass(0.55, 10px);
  border-radius: $border-radius-base;
  padding: 16px 18px;
}

.step-number {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: $primary-color;
  color: #fff;
  font-size: 13px;
  font-weight: $font-weight-bold;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 1px;
}

.step-body {
  flex: 1;
  min-width: 0;
}

.step-title {
  font-size: $font-size-base;
  font-weight: $font-weight-bold;
  color: $text-primary;
  margin-bottom: 4px;
}

.step-method {
  display: inline-block;
  font-family: $font-mono;
  font-size: 12.5px;
  background: rgba(201, 100, 66, 0.08);
  color: $primary-dark;
  padding: 2px 8px;
  border-radius: 4px;
  margin-bottom: 6px;
}

.step-desc {
  font-size: $font-size-sm;
  color: $text-regular;
  line-height: 1.6;
  margin: 0;
}

.step-note {
  font-size: 12px;
  color: $text-secondary;
  margin-top: 6px;
  padding: 6px 10px;
  background: rgba(0, 0, 0, 0.02);
  border-radius: 4px;
  border-left: 2px solid $primary-color;
}

// ─── 分步指南 ────────────────────────────────────
.guide-step {
  margin-bottom: 28px;
}

.guide-step-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;

  h3 {
    margin: 0;
    font-size: $font-size-base;
    font-weight: $font-weight-bold;
    color: $text-primary;
  }
}

.guide-step-badge {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: $primary-soft;
  color: $primary-color;
  font-size: 12px;
  font-weight: $font-weight-bold;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  &.done {
    background: rgba($success-color, 0.1);
    color: $success-color;
    font-size: 11px;
  }
}

.guide-step p {
  font-size: $font-size-sm;
  color: $text-regular;
  line-height: 1.6;
  margin: 0 0 10px;

  code {
    font-family: $font-mono;
    font-size: 12.5px;
    background: rgba(0, 0, 0, 0.04);
    padding: 1px 5px;
    border-radius: 3px;
    color: $primary-dark;
  }
}

.guide-result {
  margin-top: 12px !important;
  padding: 10px 14px;
  background: rgba($success-color, 0.06);
  border-radius: $border-radius-base;
  border: 1px solid rgba($success-color, 0.12);
  color: $success-color !important;
  font-weight: $font-weight-medium;
}

// ─── 配置表格 ────────────────────────────────────
.config-table {
  @include glass(0.55, 10px);
  border-radius: $border-radius-base;
  overflow: hidden;
  margin-top: 16px;
}

.ct-header {
  display: grid;
  grid-template-columns: 120px 80px 60px 1fr;
  gap: 0;
  padding: 10px 16px;
  background: rgba(0, 0, 0, 0.02);
  font-size: 12px;
  font-weight: $font-weight-bold;
  color: $text-secondary;
  letter-spacing: 0.03em;
  border-bottom: 1px solid $border-color;
}

.ct-row {
  display: grid;
  grid-template-columns: 120px 80px 60px 1fr;
  gap: 0;
  padding: 9px 16px;
  font-size: 13px;
  color: $text-regular;
  border-bottom: 1px solid $border-glass;

  &:last-child { border-bottom: none; }
}

.ct-col-name code {
  font-family: $font-mono;
  font-size: 12.5px;
  color: $primary-dark;
}

.type-tag {
  font-family: $font-mono;
  font-size: 11px;
  background: rgba(59, 130, 246, 0.08);
  color: $primary-color;
  padding: 1px 6px;
  border-radius: 3px;
}

.tag-required {
  font-size: 11px;
  color: $primary-color;
  background: $primary-soft;
  padding: 1px 8px;
  border-radius: 3px;
}

.tag-optional {
  font-size: 11px;
  color: $text-secondary;
  background: rgba(0, 0, 0, 0.03);
  padding: 1px 8px;
  border-radius: 3px;
}

// ─── 清晰度卡片 ──────────────────────────────────
.quality-card {
  @include glass(0.6, 12px);
  border-radius: $border-radius-base;
  padding: 18px 20px;
  margin-top: 16px;
  border: 1px solid rgba(201, 100, 66, 0.1);
}

.quality-card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: $font-size-base;
  font-weight: $font-weight-bold;
  color: $primary-color;
  margin-bottom: 12px;
}

.quality-rules {
  margin: 0;
  padding-left: 20px;
  display: flex;
  flex-direction: column;
  gap: 8px;

  li {
    font-size: $font-size-sm;
    color: $text-regular;
    line-height: 1.6;

    strong {
      color: $text-primary;
    }
  }
}

// ─── API 方法 ────────────────────────────────────
.api-methods {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 16px;
}

.api-method {
  @include glass(0.5, 8px);
  border-radius: $border-radius-base;
  padding: 14px 16px;
}

.api-signature {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;

  code {
    font-family: $font-mono;
    font-size: 13px;
    color: $primary-dark;
    background: rgba(201, 100, 66, 0.06);
    padding: 2px 8px;
    border-radius: 4px;
  }
}

.api-desc {
  font-size: $font-size-sm;
  color: $text-secondary;
  line-height: 1.6;
  margin: 0;
}

// ─── 数据契约 ────────────────────────────────────
.contract-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
  margin-top: 16px;
}

.contract-card {
  @include glass(0.55, 10px);
  border-radius: $border-radius-base;
  padding: 14px 16px;
}

.contract-name {
  font-family: $font-mono;
  font-size: 13px;
  font-weight: $font-weight-bold;
  color: $primary-dark;
  margin-bottom: 4px;
}

.contract-desc {
  font-size: 12px;
  color: $text-secondary;
  line-height: 1.5;
}

// ─── 示例代码 ────────────────────────────────────
.example-block {
  margin-top: 16px;
}

// ─── 最佳实践 ────────────────────────────────────
.tips-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 16px;
}

.tip-item {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  @include glass(0.5, 8px);
  border-radius: $border-radius-base;
  padding: 14px 16px;
}

.tip-marker {
  font-size: 11px;
  font-weight: $font-weight-bold;
  padding: 2px 8px;
  border-radius: 4px;
  flex-shrink: 0;
  margin-top: 1px;

  &.do {
    background: rgba($success-color, 0.1);
    color: $success-color;
  }

  &.dont {
    background: rgba($danger-color, 0.08);
    color: $danger-color;
  }
}

.tip-body {
  flex: 1;
  min-width: 0;

  strong {
    display: block;
    font-size: $font-size-sm;
    color: $text-primary;
    margin-bottom: 2px;
  }

  p {
    font-size: 12.5px;
    color: $text-secondary;
    line-height: 1.6;
    margin: 0;

    code {
      font-family: $font-mono;
      font-size: 12px;
      background: rgba(0, 0, 0, 0.04);
      padding: 1px 5px;
      border-radius: 3px;
      color: $primary-dark;
    }
  }
}

// ─── 目录导航 ────────────────────────────────────
.doc-toc {
  position: fixed;
  right: max(calc((100vw - 960px) / 2 - 240px), 16px);
  top: 80px;
  width: 180px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.toc-title {
  font-size: 11px;
  font-weight: $font-weight-bold;
  color: $text-secondary;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  margin-bottom: 8px;
}

.toc-item {
  font-size: 12.5px;
  color: $text-placeholder;
  text-decoration: none;
  padding: 3px 8px;
  border-radius: 4px;
  transition: all $duration-fast $ease-spring;
  line-height: 1.5;

  &:hover { color: $text-secondary; background: rgba(0, 0, 0, 0.02); }
  &.active { color: $primary-color; background: $primary-soft; }
}

// ─── 过渡动画 ────────────────────────────────────
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.25s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

// ─── 响应式 ───────────────────────────────────────
@media (max-width: 1200px) {
  .doc-toc { display: none; }
}

@media (max-width: 768px) {
  .plugin-doc { padding: 16px; }
  .page-header { flex-direction: column; }
  .doc-section { flex-direction: column; gap: 10px; }
  .section-icon { width: 32px; height: 32px; svg { width: 16px; height: 16px; } }
  .ct-header, .ct-row { grid-template-columns: 80px 60px 40px 1fr; font-size: 12px; gap: 4px; }
  .feature-grid { grid-template-columns: 1fr; }
  .contract-grid { grid-template-columns: 1fr; }
}
</style>
