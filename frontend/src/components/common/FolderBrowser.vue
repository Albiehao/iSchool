<template>
  <el-dialog v-model="visible" title="选择视频文件夹" width="600px" :close-on-click-modal="false" append-to-body @close="handleClose">
    <div class="current-path">
      <span class="label">当前路径：</span>
      <span class="path">{{ displayPath || '选择存储源' }}</span>
    </div>
    <div class="folder-browser">
      <div v-if="parentPath" class="folder-item parent" @click="navigateTo(parentPath)">
        <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M7 11V3M3 7l4-4 4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <span class="folder-name">.. 返回上级</span>
      </div>
      <div v-if="loading" class="loading">
        <el-icon class="is-loading"><Loading /></el-icon><span>加载中...</span>
      </div>
      <div v-else class="folder-list">
        <div v-for="item in folders" :key="item.path" class="folder-item" @click="navigateTo(item.path)">
          <svg v-if="item.type === 'folder'" width="18" height="18" viewBox="0 0 18 18" fill="none"><path d="M3 5.5h5l2 2h5v6H3v-8z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg>
          <svg v-else width="18" height="18" viewBox="0 0 18 18" fill="none"><rect x="3" y="4" width="12" height="10" rx="1.5" stroke="currentColor" stroke-width="1.3"/></svg>
          <span class="folder-name">{{ item.name }}</span>
        </div>
        <div v-if="folders.length === 0 && !loading" class="empty">
          {{ displayPath ? '此文件夹下没有子文件夹' : '暂无可用存储源，请先在后台管理中添加' }}
        </div>
      </div>
    </div>
    <div class="manual-input">
      <el-input v-model="manualPath" placeholder="输入统一编址路径，如 /F/movies" clearable @keyup.enter="handleManualInput">
        <template #prepend>路径</template>
        <template #append><el-button @click="handleManualInput">跳转</el-button></template>
      </el-input>
      <span class="input-hint">格式: /&lt;别名&gt;/&lt;子路径&gt;</span>
    </div>
    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button type="primary" @click="confirmSelection" :disabled="!selectedPath">选择此文件夹</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { Loading } from '@element-plus/icons-vue'
import { browseFolder } from '@/api/courses'
import type { FolderItem } from '@/types'

const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{ (e: 'update:modelValue', value: boolean): void; (e: 'select', path: string): void }>()

const visible = ref(props.modelValue)
const currentPath = ref('')
const parentPath = ref('')
const folders = ref<FolderItem[]>([])
const loading = ref(false)
const selectedPath = ref('')
const manualPath = ref('')
const displayPath = ref('')

watch(() => props.modelValue, (val) => { visible.value = val; if (val) loadInitialData() })
watch(visible, (val) => emit('update:modelValue', val))

const loadInitialData = async () => {
  currentPath.value = ''; parentPath.value = ''; selectedPath.value = ''; displayPath.value = ''; manualPath.value = ''
  await loadFolders()
}

const loadFolders = async (path?: string) => {
  loading.value = true
  try {
    const result = await browseFolder(path)
    currentPath.value = result.current_path; parentPath.value = result.parent_path
    folders.value = result.items; displayPath.value = path || ''
  } catch { folders.value = [] }
  finally { loading.value = false }
}

const navigateTo = (path: string) => { selectedPath.value = path; loadFolders(path) }

const handleManualInput = () => { if (manualPath.value) { selectedPath.value = manualPath.value; loadFolders(manualPath.value) } }

const confirmSelection = () => { if (selectedPath.value) { emit('select', selectedPath.value); visible.value = false } }
const handleClose = () => { visible.value = false }
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.current-path { background: $bg-color; padding: 10px 15px; border-radius: $border-radius-sm; margin-bottom: 15px;
  .label { color: $text-secondary; font-size: $font-size-xs; }
  .path { color: $text-primary; font-weight: $font-weight-medium; word-break: break-all; }
}

.folder-browser { max-height: 340px; overflow-y: auto; border: 1px solid $border-color; border-radius: $border-radius-base; padding: 10px; }
.folder-list { display: flex; flex-direction: column; gap: 3px; }

.folder-item {
  display: flex; align-items: center; gap: 8px; padding: 8px 12px; border-radius: $border-radius-sm; cursor: pointer; transition: background-color 0.2s;
  &:hover { background: $bg-color; }
  &.parent { color: $text-regular; }
  svg { width: 18px; height: 18px; color: $primary-color; flex-shrink: 0; }
  .folder-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: $text-primary; font-size: $font-size-sm; }
}

.loading { display: flex; align-items: center; justify-content: center; gap: 8px; padding: $spacing-xl; color: $text-secondary; }
.empty { text-align: center; padding: $spacing-xl; color: $text-secondary; font-size: $font-size-sm; }
.manual-input { margin-top: 15px; }
.input-hint { display: block; font-size: 12px; color: $text-placeholder; margin-top: 4px; }
</style>
