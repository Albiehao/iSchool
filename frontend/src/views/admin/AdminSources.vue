<template>
  <div class="admin-sources page-container">
    <div class="page-header"><h1 class="page-title">课程源</h1></div>

    <div class="admin-card">
      <h3>可用课程源</h3>
      <p class="desc">
        平台为所有课程源提供统一编址。课程组绑定文件夹时<strong>只能使用统一编址路径</strong>，格式为 <code>/&lt;别名&gt;/&lt;子路径&gt;</code>。
        插件源同步后可在文件夹浏览器中像本地目录一样浏览课程目录。
      </p>
      <div class="table-container">
        <el-table :data="allSources" v-loading="loadingSources" stripe style="width: 100%" empty-text="暂无可用课程源">
          <el-table-column label="类型" width="90">
            <template #default="{ row }">
              <el-tag v-if="row.type === 'plugin'" type="success" size="small">插件</el-tag>
              <el-tag v-else-if="row.type === 'webdav'" type="warning" size="small">网络</el-tag>
              <el-tag v-else size="small">本地</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="alias" label="别名" width="100">
            <template #default="{ row }"><el-tag size="small">{{ row.alias }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="name" label="名称" width="160" />
          <el-table-column label="统一编址" width="180">
            <template #default="{ row }"><code>{{ row.unified_path }}</code></template>
          </el-table-column>
          <el-table-column prop="is_mounted" label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.is_mounted ? 'success' : 'danger'" size="small">{{ row.is_mounted ? '可用' : '不可用' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column v-if="allSources.some(s => s.type === 'plugin')" label="同步时间" width="160">
            <template #default="{ row }">
              <span v-if="row.type === 'plugin' && row.last_sync_at" class="text-mono">{{ formatDate(row.last_sync_at) }}</span>
              <span v-else-if="row.type === 'plugin' && !row.last_sync_at" class="text-muted">未同步</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- ── 插件源 ── -->
    <div class="admin-card">
      <div class="card-header-row">
        <h3>插件源</h3>
        <el-button type="primary" size="small" @click="openAddPlugin">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M7 2v10M2 7h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>添加插件源
        </el-button>
      </div>
      <p class="desc">配置三方网课平台（如启航教育 iqihang）的账号信息。同步后视频以文件夹结构呈现，统一编址为 <code>/&lt;别名&gt;/&lt;课程名&gt;</code>。</p>

      <div v-if="loadingBindings && !pluginBindings.length" v-loading="loadingBindings" style="height:60px" />
      <el-empty v-else-if="!pluginBindings.length && !loadingBindings" description="暂无插件源，点击上方按钮添加" />

      <div v-else class="plugin-list">
        <div v-for="b in pluginBindings" :key="b.id" class="plugin-item">
          <div class="plugin-main">
            <div class="plugin-header-row">
              <div class="plugin-title">
                <img v-if="b.logo_url" :src="b.logo_url" alt="" class="plugin-list-logo" @error="($event.target as HTMLImageElement).style.display='none'" />
                <svg v-else width="16" height="16" viewBox="0 0 16 16" fill="none" class="plugin-list-default-logo"><rect x="1" y="1" width="14" height="14" rx="3" stroke="currentColor" stroke-width="1.4"/><path d="M5 8l2 2 4-4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
                <span class="name">{{ b.plugin_name || b.plugin_key }}</span>
                <el-tag v-if="b.has_session" type="success" size="small">已登录</el-tag>
                <el-tag v-else type="danger" size="small">未登录</el-tag>
                <el-tag v-if="b.has_catalog" type="primary" size="small">已同步</el-tag>
                <el-tag v-if="b.last_error" type="danger" size="small">错误</el-tag>
              </div>
              <div class="plugin-actions">
                <el-button size="small" text @click="handleTestBinding(b)" :loading="testingId === b.id" :disabled="!b.username">测试登录</el-button>
                <el-button size="small" text type="primary" @click="handleSyncBinding(b)" :loading="syncingId === b.id" :disabled="!b.has_session">同步</el-button>
                <el-button size="small" text @click="openEditPlugin(b)">编辑</el-button>
                <el-popconfirm title="确定删除该插件源？" @confirm="handleDeleteBinding(b.id)">
                  <template #reference>
                    <el-button size="small" text type="danger">删除</el-button>
                  </template>
                </el-popconfirm>
              </div>
            </div>
            <div class="plugin-meta">
              <span class="meta-label">账号：</span><span>{{ b.username || '-' }}</span>
              <span class="dot">·</span>
              <span class="meta-label">别名：</span><span>{{ b.display_name || b.plugin_key }}</span>
              <span class="dot">·</span>
              <span class="meta-label">统一编址：</span><code>/{{ b.display_name || b.plugin_key }}</code>
              <span v-if="b.last_sync_at" class="dot">·</span>
              <span v-if="b.last_sync_at" class="meta-label">同步于：</span>
              <span v-if="b.last_sync_at">{{ formatDate(b.last_sync_at) }}</span>
            </div>
            <div v-if="b.last_error" class="plugin-error">{{ b.last_error }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- ── AList 网络存储 ── -->
    <div class="admin-card">
      <h3>AList 网络存储</h3>
      <p class="desc">网络存储统一编址为 <code>/&lt;别名&gt;</code>，通过 rclone 挂载。</p>
      <WebDAVSettings />
    </div>

    <!-- ── 本地存储 ── -->
    <div class="admin-card">
      <h3>本地存储</h3>
      <el-alert title="配置说明" type="info" :closable="false" show-icon class="config-alert">
        <template #default><p>本地存储需要在部署时配置。在 <code>docker-compose.yml</code> 的 volumes 中添加卷挂载，重启容器后自动注册。</p></template>
      </el-alert>
      <div class="table-container" style="margin-top: 12px">
        <el-table :data="localSources" v-loading="loadingLocal" stripe style="width: 100%">
          <el-table-column prop="alias" label="别名" width="100"><template #default="{ row }"><el-tag size="small">{{ row.alias }}</el-tag></template></el-table-column>
          <el-table-column prop="name" label="名称" width="140" />
          <el-table-column prop="path" label="容器内路径" />
          <el-table-column label="统一编址" width="130"><template #default="{ row }"><code>{{ row.unified_path }}</code></template></el-table-column>
          <el-table-column label="状态" width="90"><template #default="{ row }"><el-tag :type="row.is_mounted ? 'success' : 'danger'" size="small">{{ row.is_mounted ? '已挂载' : '未挂载' }}</el-tag></template></el-table-column>
          <el-table-column label="操作" width="120"><template #default="{ row }"><el-button size="small" text @click="handleEditLocal(row)">编辑</el-button><el-popconfirm title="确定删除？" @confirm="handleDeleteLocal(row.id)"><template #reference><el-button size="small" text type="danger">删除</el-button></template></el-popconfirm></template></el-table-column>
        </el-table>
      </div>
      <el-button class="add-btn" size="small" @click="showAddLocal = true">+ 添加本地路径</el-button>
    </div>

    <!-- ── 添加/编辑插件源对话框 ── -->
    <el-dialog v-model="showPluginDialog" :title="editingPlugin ? '编辑插件源' : '添加插件源'" width="520px" :close-on-click-modal="false" append-to-body>
      <el-form :model="pluginForm" label-width="110px" size="small" ref="pluginFormRef">
        <el-form-item label="插件类型" v-if="!editingPlugin" required>
          <el-select v-model="pluginForm.plugin_key" placeholder="选择三方网课平台" @change="onPluginKeyChange" style="width:100%" filterable>
            <el-option v-for="p in availablePlugins" :key="p.key" :value="p.key">
              <div class="plugin-option-item">
                <img v-if="p.logo_url" :src="p.logo_url" alt="" class="plugin-option-logo" @error="($event.target as HTMLImageElement).style.display='none'" />
                <svg v-else width="18" height="18" viewBox="0 0 18 18" fill="none" class="plugin-option-default-logo"><rect x="2" y="2" width="14" height="14" rx="3" stroke="currentColor" stroke-width="1.4"/><path d="M6 9l2 2 4-4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
                <div class="plugin-option-text">
                  <span class="plugin-option-name">{{ p.name }}</span>
                  <span v-if="p.description" class="plugin-option-desc">{{ p.description }}</span>
                </div>
              </div>
            </el-option>
          </el-select>
        </el-form-item>
        <el-form-item v-else label="插件类型">
          <el-input :model-value="editingPlugin.plugin_name || editingPlugin.plugin_key" disabled />
        </el-form-item>
        <el-form-item label="别名" required>
          <el-input v-model="pluginForm.display_name" placeholder="如 iqihang" :disabled="!!editingPlugin" />
          <span class="form-hint">统一编址路径别名，创建后不可修改。格式: /{{ pluginForm.display_name || '{别名}' }}/课程名</span>
        </el-form-item>
        <el-form-item label="账号" required>
          <el-input v-model="pluginForm.username" :placeholder="editingPlugin ? '留空则不修改' : '输入手机号/邮箱'" />
        </el-form-item>
        <el-form-item label="密码" required>
          <el-input v-model="pluginForm.password" type="password" show-password :placeholder="editingPlugin ? '留空则不修改' : '输入密码'" />
        </el-form-item>
        <template v-if="selectedPluginConfig">
          <el-form-item v-for="f in selectedPluginConfig.config_fields" :key="f.key" :label="f.label" v-bind="{ required: f.required }">
            <el-input v-if="f.type === 'text' || f.type === 'number'" v-model="pluginForm.config[f.key]" :placeholder="f.placeholder" />
            <el-input v-else-if="f.type === 'password'" v-model="pluginForm.config[f.key]" type="password" show-password :placeholder="f.placeholder" />
            <el-select v-else-if="f.type === 'select'" v-model="pluginForm.config[f.key]" style="width:100%">
              <el-option v-for="opt in (f.options || [])" :key="opt.value" :label="opt.label || opt.value" :value="opt.value" />
            </el-select>
            <el-switch v-else-if="f.type === 'boolean'" v-model="pluginForm.config[f.key]" />
            <span v-if="f.help_text" class="form-hint">{{ f.help_text }}</span>
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="showPluginDialog = false">取消</el-button>
        <el-button :loading="testingPlugin" :disabled="!canTestPlugin" @click="handleTestPluginBeforeSave">测试登录</el-button>
        <el-button type="primary" :loading="savingPlugin" @click="handleSavePlugin">保存</el-button>
      </template>
    </el-dialog>

    <!-- ── 本地存储编辑对话框 ── -->
    <el-dialog v-model="showAddLocal" title="添加本地存储" width="480px" append-to-body>
      <el-form :model="localForm" label-width="90px" size="small">
        <el-form-item label="别名" required><el-input v-model="localForm.alias" placeholder="如 F、data" /></el-form-item>
        <el-form-item label="容器内路径" required><el-input v-model="localForm.path" placeholder="如 /mnt/f" /><span class="form-hint">Docker volume mount 对应的容器内路径</span></el-form-item>
        <el-form-item label="描述"><el-input v-model="localForm.description" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showAddLocal = false">取消</el-button><el-button type="primary" :loading="savingLocal" @click="handleSaveLocal">保存</el-button></template>
    </el-dialog>

    <el-dialog v-model="showEditLocal" title="编辑本地存储" width="480px" append-to-body>
      <el-form :model="editForm" label-width="90px" size="small">
        <el-form-item label="别名" required><el-input v-model="editForm.alias" /></el-form-item>
        <el-form-item label="容器内路径" required><el-input v-model="editForm.path" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="editForm.description" /></el-form-item>
        <el-form-item label="启用"><el-switch v-model="editForm.is_enabled" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showEditLocal = false">取消</el-button><el-button type="primary" :loading="savingLocal" @click="handleUpdateLocal">保存</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import WebDAVSettings from '@/components/settings/WebDAVSettings.vue'
import api from '@/api/index'
import type { StorageSource, LocalStorageItem } from '@/types'
import {
  listPlugins as apiListPlugins,
  listBindings as apiListBindings,
  createBinding as apiCreateBinding,
  updateBinding as apiUpdateBinding,
  deleteBinding as apiDeleteBinding,
  testBinding as apiTestBinding,
  syncBinding as apiSyncBinding,
} from '@/api/plugins'
import type {
  PluginMeta,
  PluginBinding,
  PluginConfigField,
  PluginBindingCreate,
  PluginBindingUpdate,
  SyncResult,
} from '@/api/plugins'

// ── 可用课程源（三种类型统一） ──
const loadingSources = ref(false)
const allSources = ref<StorageSource[]>([])
const loadingLocal = ref(false)

async function loadSources() {
  loadingSources.value = true
  try {
    const res: any = await api.get('/storage-sources')
    const all: StorageSource[] = res?.data || []
    allSources.value = all
    localSources.value = all.filter(s => s.type === 'local')
  } catch {
    // ignore
  } finally {
    loadingSources.value = false
    loadingLocal.value = false
  }
}

// ── 插件源 ──
const loadingBindings = ref(false)
const pluginBindings = ref<PluginBinding[]>([])
const availablePlugins = ref<PluginMeta[]>([])
const testingId = ref<string | null>(null)
const syncingId = ref<string | null>(null)

async function loadPluginBindings() {
  loadingBindings.value = true
  try {
    const result = await apiListBindings()
    pluginBindings.value = result.items
  } catch {
    ElMessage.error('加载插件源失败')
  } finally {
    loadingBindings.value = false
  }
}

async function loadAvailablePlugins() {
  try {
    availablePlugins.value = await apiListPlugins()
  } catch {
    // ignore
  }
}

function handleTestBinding(b: PluginBinding) {
  if (!b.id) return
  testingId.value = b.id
  apiTestBinding(b.id)
    .then((res) => {
      if (res.success) {
        ElMessage.success('登录测试成功')
        loadPluginBindings()
      } else {
        ElMessage.error(res.message || '登录失败')
      }
    })
    .catch(() => ElMessage.error('测试登录请求失败'))
    .finally(() => { testingId.value = null })
}

function handleSyncBinding(b: PluginBinding) {
  if (!b.id) return
  syncingId.value = b.id
  apiSyncBinding(b.id)
    .then((res: SyncResult | null) => {
      if (!res) {
        ElMessage.error('同步失败：服务器未返回数据')
        return
      }
      ElMessage.success(`同步成功：${res.course_count} 门课程，${res.lesson_count} 个课时`)
      loadPluginBindings()
      loadSources()
    })
    .catch((e: any) => ElMessage.error(e?.response?.data?.detail || e?.message || '同步失败'))
    .finally(() => { syncingId.value = null })
}

function handleDeleteBinding(id: string) {
  apiDeleteBinding(id)
    .then(() => {
      ElMessage.success('已删除')
      loadPluginBindings()
      loadSources()
    })
    .catch(() => ElMessage.error('删除失败'))
}

// ── 插件对话框 ──
const showPluginDialog = ref(false)
const editingPlugin = ref<PluginBinding | null>(null)
const savingPlugin = ref(false)
const testingPlugin = ref(false)
const pluginFormRef = ref()
const pluginForm = ref<{
  plugin_key: string
  display_name: string
  username: string
  password: string
  config: Record<string, any>
}>({
  plugin_key: '',
  display_name: '',
  username: '',
  password: '',
  config: {},
})

const selectedPluginConfig = computed(() => {
  if (!pluginForm.value.plugin_key) return null
  return availablePlugins.value.find(p => p.key === pluginForm.value.plugin_key) || null
})

const canTestPlugin = computed(() => {
  return !editingPlugin.value
    ? pluginForm.value.plugin_key && pluginForm.value.username && pluginForm.value.password
    : pluginForm.value.username || pluginForm.value.password
})

function resetPluginForm() {
  pluginForm.value = { plugin_key: '', display_name: '', username: '', password: '', config: {} }
  editingPlugin.value = null
}

function openAddPlugin() {
  resetPluginForm()
  showPluginDialog.value = true
}

function openEditPlugin(b: PluginBinding) {
  editingPlugin.value = b
  pluginForm.value = {
    plugin_key: b.plugin_key,
    display_name: b.display_name || '',
    username: b.username || '',
    password: '',
    config: { ...(b.config || {}) },
  }
  // 如果有可用插件元数据，确保默认值
  const meta = availablePlugins.value.find(p => p.key === b.plugin_key)
  if (meta) {
    for (const f of meta.config_fields) {
      if (pluginForm.value.config[f.key] === undefined && f.default !== undefined) {
        pluginForm.value.config[f.key] = f.default
      }
    }
  }
  showPluginDialog.value = true
}

function onPluginKeyChange(key: string) {
  pluginForm.value.config = {}
  const meta = availablePlugins.value.find(p => p.key === key)
  if (meta) {
    for (const f of meta.config_fields) {
      if (f.default !== undefined) {
        pluginForm.value.config[f.key] = f.default
      }
    }
  }
}

async function handleTestPluginBeforeSave() {
  if (!pluginForm.value.username && !pluginForm.value.password) {
    ElMessage.warning('请先填写账号和密码')
    return
  }
  // 如果是编辑模式且没有修改账号密码，需要用已有 binding 的 id
  if (editingPlugin.value && !pluginForm.value.password && editingPlugin.value.has_session) {
    testingPlugin.value = true
    try {
      const res = await apiTestBinding(editingPlugin.value.id)
      if (res.success) ElMessage.success('登录测试成功')
      else ElMessage.error(res.message || '登录失败')
    } catch {
      ElMessage.error('测试失败')
    } finally {
      testingPlugin.value = false
    }
    return
  }
  // 新建或修改凭据 → 临时创建 binding 测试
  if (!pluginForm.value.username || !pluginForm.value.password) {
    ElMessage.warning('请填写账号和密码')
    return
  }
  // 无法直接测试未保存的绑定，引导用户先保存
  ElMessage.info('请先保存绑定，然后在列表中点击"测试登录"')
}

async function handleSavePlugin() {
  if (!pluginForm.value.plugin_key && !editingPlugin.value) {
    ElMessage.warning('请选择插件类型')
    return
  }
  if (!pluginForm.value.display_name) {
    ElMessage.warning('请填写别名')
    return
  }
  if (!pluginForm.value.username) {
    ElMessage.warning('请填写账号')
    return
  }

  savingPlugin.value = true
  try {
    if (editingPlugin.value) {
      const payload: PluginBindingUpdate = {
        display_name: pluginForm.value.display_name || null,
        username: pluginForm.value.username || null,
        config: pluginForm.value.config,
      }
      if (pluginForm.value.password) payload.password = pluginForm.value.password
      await apiUpdateBinding(editingPlugin.value.id, payload)
      ElMessage.success('已更新')
    } else {
      if (!pluginForm.value.password) {
        ElMessage.warning('请填写密码')
        return
      }
      const payload: PluginBindingCreate = {
        plugin_key: pluginForm.value.plugin_key,
        display_name: pluginForm.value.display_name,
        username: pluginForm.value.username,
        password: pluginForm.value.password,
        config: pluginForm.value.config,
        is_enabled: true,
      }
      await apiCreateBinding(payload)
      ElMessage.success('已添加')
    }
    showPluginDialog.value = false
    loadPluginBindings()
    loadSources()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '保存失败')
  } finally {
    savingPlugin.value = false
  }
}

// ── 本地存储 ──
const showAddLocal = ref(false)
const showEditLocal = ref(false)
const savingLocal = ref(false)
const localSources = ref<StorageSource[]>([])
const localForm = ref({ alias: '', path: '', description: '' })
const editForm = ref<LocalStorageItem>({ id: '', alias: '', path: '', description: '', is_enabled: true, created_at: null, updated_at: null })

async function handleSaveLocal() {
  if (!localForm.value.alias || !localForm.value.path) { ElMessage.warning('请填写别名和路径'); return }
  savingLocal.value = true
  try { await api.post('/local-storage', localForm.value); ElMessage.success('已添加'); showAddLocal.value = false; localForm.value = { alias: '', path: '', description: '' }; loadSources() }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '添加失败') }
  finally { savingLocal.value = false }
}

function handleEditLocal(row: StorageSource) {
  editForm.value = { id: row.id, alias: row.alias, path: row.path, description: row.description || '', is_enabled: true, created_at: null, updated_at: null }
  showEditLocal.value = true
}

async function handleUpdateLocal() {
  savingLocal.value = true
  try { await api.put(`/local-storage/${editForm.value.id}`, { alias: editForm.value.alias, path: editForm.value.path, description: editForm.value.description, is_enabled: editForm.value.is_enabled }); ElMessage.success('已更新'); showEditLocal.value = false; loadSources() }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '更新失败') }
  finally { savingLocal.value = false }
}

async function handleDeleteLocal(id: string) {
  try { await api.delete(`/local-storage/${id}`); ElMessage.success('已删除'); loadSources() }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '删除失败') }
}

// ── 工具 ──
function formatDate(ts: string | null | undefined): string {
  if (!ts) return '-'
  try {
    return new Date(ts).toLocaleString('zh-CN', { hour12: false })
  } catch {
    return String(ts)
  }
}

// ── 初始化 ──
onMounted(() => {
  loadSources()
  loadPluginBindings()
  loadAvailablePlugins()
})
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.card-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
  h3 { margin: 0; }
}

.plugin-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 12px;
}

.plugin-item {
  background: $bg-color;
  border: 1px solid $border-color;
  border-radius: $border-radius-base;
  padding: 14px 16px;
  transition: border-color 0.2s;
  &:hover { border-color: $primary-color; }
}

.plugin-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}

.plugin-title {
  display: flex;
  align-items: center;
  gap: 6px;
  .name { font-weight: $font-weight-medium; font-size: $font-size-sm; color: $text-primary; }
}

.plugin-actions {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.plugin-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 6px;
  font-size: $font-size-xs;
  color: $text-secondary;
  .meta-label { color: $text-placeholder; }
  .dot { color: $border-color; margin: 0 4px; }
  code { font-size: $font-size-xs; background: $bg-color; padding: 1px 4px; border-radius: 2px; }
}

.plugin-error {
  margin-top: 6px;
  padding: 6px 10px;
  background: rgba($danger-color, 0.06);
  border-radius: $border-radius-sm;
  font-size: $font-size-xs;
  color: $danger-color;
  line-height: 1.4;
}

.add-btn { margin-top: 12px; }
.form-hint { display: block; font-size: 12px; color: $text-secondary; margin-top: 2px; }
.text-mono { font-family: $font-mono; font-size: $font-size-xs; }
.text-muted { color: $text-placeholder; font-size: $font-size-xs; }

// ── 插件 logo ──
.plugin-list-logo,
.plugin-list-default-logo {
  width: 20px;
  height: 20px;
  border-radius: 4px;
  object-fit: contain;
  flex-shrink: 0;
}
.plugin-list-default-logo { color: $text-placeholder; }

.plugin-option-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 2px 0;
}
.plugin-option-logo,
.plugin-option-default-logo {
  width: 20px;
  height: 20px;
  border-radius: 4px;
  object-fit: contain;
  flex-shrink: 0;
}
.plugin-option-default-logo { color: $text-placeholder; }
.plugin-option-text { display: flex; flex-direction: column; min-width: 0; }
.plugin-option-name { font-size: 13px; color: $text-primary; }
.plugin-option-desc { font-size: 11px; color: $text-placeholder; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
