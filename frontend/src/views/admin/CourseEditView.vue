<template>
  <div class="course-edit-view page-container">
    <div class="page-header">
      <div class="header-left">
        <el-button text @click="router.back()">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M9 3L5 7l4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>返回
        </el-button>
        <h2>{{ course?.name || '课程管理' }}</h2>
      </div>
      <div class="header-actions">
        <el-button type="primary" :loading="saving" @click="saveCourse">保存课程</el-button>
        <el-popconfirm title="确定删除此课程？所有章节数据将被清除" @confirm="handleDelete">
          <template #reference>
            <el-button type="danger" plain>删除课程</el-button>
          </template>
        </el-popconfirm>
      </div>
    </div>

    <div v-loading="loading" class="edit-body">
      <div class="edit-grid">
        <!-- 基本信息 -->
        <div class="section">
          <h3 class="section-title">基本信息</h3>
          <el-form :model="form" label-width="80px">
            <el-form-item label="课程名称">
              <el-input v-model="form.name" placeholder="输入课程名称" />
            </el-form-item>
            <el-form-item label="课程描述">
              <el-input v-model="form.description" type="textarea" :rows="3" placeholder="可选" />
            </el-form-item>
            <el-form-item label="科目">
              <el-select v-model="form.subject_id" placeholder="选择科目" clearable>
                <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="分类">
              <el-select v-model="form.category_id" placeholder="选择分类" clearable>
                <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="排序">
              <el-input-number v-model="form.sort_order" :min="0" />
            </el-form-item>
          </el-form>
        </div>

        <!-- 课程封面 -->
        <div class="section cover-section">
          <h3 class="section-title">课程封面</h3>
          <div class="cover-upload-wrap">
            <div class="cover-preview" @click="triggerCoverUpload">
              <img v-if="course?.cover_image" :src="course.cover_image" class="cover-img" />
              <div v-else class="cover-placeholder">
                <svg width="32" height="32" viewBox="0 0 32 32" fill="none"><rect x="4" y="6" width="24" height="20" rx="2" stroke="currentColor" stroke-width="1.5"/><circle cx="12" cy="14" r="2" stroke="currentColor" stroke-width="1.5"/><path d="M4 22l6-6 4 4 4-4 6 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
                <span>点击上传封面</span>
              </div>
              <div class="cover-overlay">
                <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M10 4v12M4 10h12" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
                <span>更换封面</span>
              </div>
            </div>
            <div class="cover-hint">
              <p>建议尺寸：16:9 比例</p>
              <el-button v-if="course?.cover_image" size="small" text type="danger" @click="handleRemoveCover">移除封面</el-button>
            </div>
          </div>
          <input ref="coverFileInput" type="file" accept="image/*" style="display:none" @change="handleCoverFileChange" />
        </div>

        <!-- 文件夹管理 -->
        <div class="section">
          <div class="section-header">
            <h3 class="section-title">关联文件夹</h3>
            <el-button size="small" @click="showAddFolderDialog">
              <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:4px"><path d="M6 2v8M2 6h8" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>添加文件夹
            </el-button>
          </div>
          <div v-if="folders.length === 0" class="empty-folders">
            <p>暂未关联任何文件夹</p>
            <p class="hint">添加文件夹后系统将自动扫描其中的视频文件创建章节</p>
          </div>
          <div v-else class="folder-list">
            <div v-for="folder in folders" :key="folder.id" class="folder-card">
              <div class="folder-icon">
                <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M3 6.5h5.5l1.5 1.5H17v7H3v-8.5z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg>
              </div>
              <div class="folder-info">
                <span class="folder-label">{{ folder.label || folder.folder_path.split('/').pop() || folder.folder_path }}</span>
                <span class="folder-path">{{ folder.folder_path }}</span>
              </div>
              <el-button text type="danger" :loading="removingId === folder.id" @click="handleRemoveFolder(folder)">
                <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M3 4h8M5.5 4V3a1 1 0 011-1h1a1 1 0 011 1v1M10.5 4v6a1 1 0 01-1 1h-5a1 1 0 01-1-1V4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/></svg>
              </el-button>
            </div>
          </div>
        </div>
      </div>

      <!-- 章节统计 -->
      <div class="section stats-section">
        <h3 class="section-title">章节统计</h3>
        <div class="stats-grid">
          <div class="stat-item">
            <span class="stat-value">{{ chapterCount }}</span>
            <span class="stat-label">章节数</span>
          </div>
          <div class="stat-item">
            <span class="stat-value">{{ formatDuration(totalDuration) }}</span>
            <span class="stat-label">总时长</span>
          </div>
          <div class="stat-item">
            <span class="stat-value">{{ folders.length }}</span>
            <span class="stat-label">文件夹数</span>
          </div>
        </div>
      </div>

      <!-- 章节列表（按文件夹分组）+ 拖拽排序 -->
      <div class="section chapter-list-section" v-if="chapters.length > 0">
        <div class="section-header">
          <h3 class="section-title">章节列表</h3>
          <div class="section-header-actions">
            <el-button size="small" :loading="smartSorting" @click="smartSort">
              <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:4px"><path d="M2 3h8M2 6h6M2 9h4" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
              智能排序
            </el-button>
            <el-button size="small" :loading="reordering" @click="saveOrder" :disabled="!hasOrderChanged">
              <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:4px"><path d="M2 6h8M6 2v8" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
              保存排序
            </el-button>
            <el-button size="small" @click="generateAllSprites" :loading="batchSpriteLoading">
              <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:4px"><path d="M6 2v8M2 6h8" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
              批量雪碧图
            </el-button>
          </div>
        </div>

        <div class="chapter-groups">
          <div v-for="group in chapterGroups" :key="group.folderId" class="folder-group">
            <div class="folder-group-header">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M2 4.5h5l1.5 1.5H14v7H2v-8.5z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg>
              <span class="folder-group-label">{{ group.label }}</span>
              <span class="folder-group-count">{{ group.chapters.length }} 个视频</span>
            </div>
            <div class="chapter-list-inner">
              <div
                v-for="(ch, idx) in group.chapters" :key="ch.id"
                class="chapter-row"
                :class="{ 'drag-over': dragOverId === ch.id, 'dragging': dragId === ch.id }"
                :draggable="!spriteLoading[ch.id]"
                @dragstart="onDragStart(ch, group.folderId, $event)"
                @dragover.prevent="onDragOver(ch, group.folderId, $event)"
                @dragleave="onDragLeave"
                @drop.prevent="onDrop(ch, group.folderId, $event)"
                @dragend="onDragEnd"
              >
                <div class="ch-drag-handle">
                  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="5" cy="3.5" r="1.2" fill="currentColor"/><circle cx="9.5" cy="3.5" r="1.2" fill="currentColor"/><circle cx="5" cy="7" r="1.2" fill="currentColor"/><circle cx="9.5" cy="7" r="1.2" fill="currentColor"/><circle cx="5" cy="10.5" r="1.2" fill="currentColor"/><circle cx="9.5" cy="10.5" r="1.2" fill="currentColor"/></svg>
                </div>
                <div class="ch-order">{{ getGlobalOrder(ch) }}</div>
                <div class="ch-info">
                  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="5" stroke="currentColor" stroke-width="1.2"/><path d="M6 4.5v5l4-2.5-4-2.5z" fill="currentColor"/></svg>
                  <span class="ch-name" :title="ch.name">{{ ch.name }}</span>
                  <span class="ch-duration" v-if="ch.duration">{{ formatDuration(ch.duration) }}</span>
                  <el-tag v-if="ch.file_path?.startsWith('plugin:')" size="small" type="warning" effect="plain">插件</el-tag>
                </div>
                <div class="ch-actions">
                  <el-button size="small" :loading="spriteLoading[ch.id]" @click="generateSprite(ch)">
                    <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:3px"><rect x="2" y="2" width="8" height="8" rx="1" stroke="currentColor" stroke-width="1.1"/><path d="M4 6l1.5 1.5L8 4.5" stroke="currentColor" stroke-width="1.1" stroke-linecap="round"/></svg>
                    雪碧图
                  </el-button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 添加文件夹对话框 -->
    <el-dialog v-model="addFolderVisible" title="添加文件夹" width="560px">
      <div class="add-folder-content">
        <p class="dialog-desc">选择一个视频文件夹关联到此课程，系统将自动扫描并创建章节。</p>
        <div class="folder-browser">
          <div class="browser-toolbar">
            <el-checkbox v-if="browseItems.some(i => i.type === 'folder')" v-model="selectAllChecked" size="small" @change="toggleSelectAll" style="margin-right:6px;flex-shrink:0" />
            <el-breadcrumb separator="/">
              <el-breadcrumb-item v-for="(seg, i) in currentBreadcrumbs" :key="i">
                <a href="#" @click.prevent="navigateToBreadcrumb(i)">{{ seg.label }}</a>
              </el-breadcrumb-item>
            </el-breadcrumb>
          </div>
          <div class="browser-list" v-loading="browsing">
            <div v-for="item in browseItems" :key="item.path"
              class="browser-item"
              :class="{ disabled: item.type === 'file' || !isVideoFolder(item), selected: isSelected(item) }"
              @click="handleBrowseItem(item)">
              <el-checkbox v-if="item.type === 'folder'" :checked="isSelected(item)" size="small" @click.stop="toggleSelectFolder(item)" style="margin-right:2px;flex-shrink:0" />
              <svg v-if="item.type === 'drive'" width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="6" stroke="currentColor" stroke-width="1.3"/><path d="M8 2v12M2 8h12" stroke="currentColor" stroke-width="1.2" opacity="0.3"/></svg>
              <svg v-else-if="item.type === 'folder'" width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M2 4.5h5l1.5 1.5H14v7H2v-8.5z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg>
              <svg v-else width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M4 6h8v6H4V6z" stroke="currentColor" stroke-width="1.3"/><path d="M5 3h6l1 2H4l1-2z" stroke="currentColor" stroke-width="1.2" opacity="0.5"/></svg>
              <span class="item-name">{{ item.name }}</span>
              <span v-if="item.type === 'folder'" class="item-select" @click.stop="selectFolder(item)">选择</span>
            </div>
            <div v-if="selectedFolderPaths.size > 0" class="batch-bar">
              <span class="batch-info">已选 {{ selectedFolderPaths.size }} 个文件夹</span>
              <el-button type="primary" size="small" :loading="batchAdding" @click="batchAddFolders">批量添加</el-button>
            </div>
            <el-empty v-if="browseItems.length === 0 && !browsing" description="此目录为空" />
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/index'
import { getCourseDetail, getCourseFolders, addCourseFolder, removeCourseFolder, updateCourse, deleteCourse, browseFolder, addCourseFoldersBatch, uploadCourseCover } from '@/api/courses'
import { getSubjects } from '@/api/subjects'
import { getCategories } from '@/api/categories'
import type { Course, CourseFolder, Subject, Category, FolderItem, FolderBrowseResult } from '@/types'

const router = useRouter()
const route = useRoute()
const courseId = computed(() => route.params.id as string)

const course = ref<Course | null>(null)
const loading = ref(true)
const saving = ref(false)
const subjects = ref<Subject[]>([])
const categories = ref<Category[]>([])

const form = reactive({
  name: '',
  description: '',
  subject_id: null as string | null,
  category_id: null as string | null,
  sort_order: 0
})

const coverFileInput = ref<HTMLInputElement | null>(null)
const coverUploading = ref(false)

const folders = ref<CourseFolder[]>([])
const chapterCount = ref(0)
const totalDuration = ref(0)
const removingId = ref<string | null>(null)

// 章节列表 + 雪碧图
interface ChapterBrief {
  id: string
  name: string
  duration: number
  file_path: string | null
  sort_order: number
  folder_id?: string | null
}
const chapters = ref<ChapterBrief[]>([])
const spriteLoading = ref<Record<string, boolean>>({})
const batchSpriteLoading = ref(false)

// 拖拽排序状态
const dragId = ref<string | null>(null)
const dragOverId = ref<string | null>(null)
const dragSourceGroup = ref<string | null>(null)
const localChapters = ref<ChapterBrief[]>([])  // 排序后的副本
const reordering = ref(false)
const smartSorting = ref(false)

// 按文件夹分组
interface ChapterGroup {
  folderId: string
  label: string
  chapters: ChapterBrief[]
}
const chapterGroups = computed<ChapterGroup[]>(() => {
  const source = localChapters.value.length > 0 ? localChapters.value : chapters.value
  const map = new Map<string, ChapterBrief[]>()
  const order: string[] = []
  // 先建文件夹分组
  for (const f of folders.value) {
    map.set(f.id, [])
    order.push(f.id)
  }
  // 未分组
  map.set('__ungrouped__', [])
  order.push('__ungrouped__')
  // 分配章节
  for (const ch of source) {
    const key = ch.folder_id || '__ungrouped__'
    if (!map.has(key)) {
      map.set(key, [])
      if (!order.includes(key)) order.push(key)
    }
    map.get(key)!.push(ch)
  }
  return order.filter(fid => (map.get(fid)?.length || 0) > 0).map(fid => {
    const folder = folders.value.find(f => f.id === fid)
    return {
      folderId: fid,
      label: fid === '__ungrouped__' ? '未分组' : (folder?.label || folder?.folder_path?.split('/').pop() || '文件夹'),
      chapters: map.get(fid) || [],
    }
  })
})

function getGlobalOrder(ch: ChapterBrief): number {
  const idx = (localChapters.value.length > 0 ? localChapters.value : chapters.value).indexOf(ch)
  return idx + 1
}

// ── 拖拽 ──
function onDragStart(ch: ChapterBrief, groupId: string, e: DragEvent) {
  dragId.value = ch.id
  dragSourceGroup.value = groupId
  if (e.dataTransfer) e.dataTransfer.effectAllowed = 'move'
  // 初始化 localChapters
  if (localChapters.value.length === 0) localChapters.value = [...chapters.value]
}

function onDragOver(ch: ChapterBrief, groupId: string, e: DragEvent) {
  if (dragId.value && dragId.value !== ch.id && dragSourceGroup.value === groupId) {
    dragOverId.value = ch.id
    if (e.dataTransfer) e.dataTransfer.dropEffect = 'move'
  }
}

function onDragLeave() { dragOverId.value = null }

function onDrop(ch: ChapterBrief, groupId: string, e: DragEvent) {
  dragOverId.value = null
  if (!dragId.value || dragSourceGroup.value !== groupId) { dragId.value = null; return }
  // 在同组内移动
  if (localChapters.value.length === 0) localChapters.value = [...chapters.value]
  const fromIdx = localChapters.value.findIndex(c => c.id === dragId.value)
  const toIdx = localChapters.value.findIndex(c => c.id === ch.id)
  if (fromIdx >= 0 && toIdx >= 0 && fromIdx !== toIdx) {
    const [moved] = localChapters.value.splice(fromIdx, 1)
    const newToIdx = localChapters.value.findIndex(c => c.id === ch.id)
    if (newToIdx >= 0) localChapters.value.splice(newToIdx, 0, moved)
    else localChapters.value.push(moved)
  }
  dragId.value = null
}

function onDragEnd() { dragId.value = null; dragOverId.value = null; dragSourceGroup.value = null }

const hasOrderChanged = computed(() => {
  if (localChapters.value.length === 0) return false
  if (localChapters.value.length !== chapters.value.length) return true
  return localChapters.value.some((c, i) => c.id !== chapters.value[i].id)
})

// ── 智能排序（按名称自然排序） ──
function smartSort() {
  smartSorting.value = true
  const collator = new Intl.Collator('zh-CN', { numeric: true, sensitivity: 'base' })
  const sorted = [...chapters.value].sort((a, b) => {
    // 先按文件夹分组
    const fa = a.folder_id || '__ungrouped__'
    const fb = b.folder_id || '__ungrouped__'
    if (fa !== fb) return collator.compare(fa, fb)
    // 同文件夹内按名称自然排序
    return collator.compare(a.name, b.name)
  })
  localChapters.value = sorted
  smartSorting.value = false
  if (hasOrderChanged.value) {
    ElMessage.info('排序已调整，点击「保存排序」生效')
  } else {
    ElMessage.info('当前顺序已是最优')
  }
}

async function saveOrder() {
  if (!hasOrderChanged.value) return
  reordering.value = true
  try {
    const order = (localChapters.value.length > 0 ? localChapters.value : chapters.value)
      .map((ch, i) => ({ id: ch.id, sort_order: i }))
    await api.put(`/courses/${courseId.value}/chapters/reorder`, { chapters: order })
    ElMessage.success('排序已保存')
    // 同步到 chapters
    chapters.value = [...localChapters.value]
    localChapters.value = []
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '保存排序失败')
    localChapters.value = []
  } finally {
    reordering.value = false
  }
}

// 添加文件夹对话框
const addFolderVisible = ref(false)
const browsing = ref(false)
const browseItems = ref<FolderItem[]>([])
const currentPath = ref('')
const selectedFolderPaths = ref<Set<string>>(new Set())
const selectAllChecked = ref(false)
const batchAdding = ref(false)
const currentBreadcrumbs = computed(() => {
  const parts: Array<{ label: string; path: string }> = [{ label: '根目录', path: '' }]
  if (currentPath.value) {
    const segs = currentPath.value.replace(/\\/g, '/').split('/').filter(Boolean)
    let acc = ''
    for (const seg of segs) {
      acc += '/' + seg
      parts.push({ label: seg, path: acc })
    }
  }
  return parts
})

const loadCourse = async () => {
  try {
    const detail = await getCourseDetail(courseId.value)
    course.value = detail as Course
    form.name = detail.name
    form.description = detail.description || ''
    form.subject_id = detail.subject_id || null
    form.category_id = detail.category_id || null
    form.sort_order = detail.sort_order || 0
    chapterCount.value = detail.chapter_count ?? 0
    totalDuration.value = detail.total_duration ?? 0
    chapters.value = (detail as any).chapters || []
  } catch {
    ElMessage.error('课程不存在')
    router.back()
  }
}

const loadFolders = async () => {
  try {
    const result = await getCourseFolders(courseId.value)
    folders.value = result.items || []
  } catch {
    // ignore
  }
}

const loadSubjects = async () => {
  try { subjects.value = await getSubjects() } catch {}
}

// ── 雪碧图生成 ──
async function generateSprite(ch: ChapterBrief) {
  spriteLoading.value[ch.id] = true
  try {
    const res: any = await api.post('/scan-tasks/generate-sprite', {
      chapter_id: ch.id,
      course_id: courseId.value,
      chapter_name: ch.name,
    })
    ElMessage.success(`雪碧图任务已提交: ${ch.name}`)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '提交失败')
  } finally {
    spriteLoading.value[ch.id] = false
  }
}

async function generateAllSprites() {
  batchSpriteLoading.value = true
  let count = 0
  for (const ch of chapters.value) {
    try {
      spriteLoading.value[ch.id] = true
      await api.post('/scan-tasks/generate-sprite', {
        chapter_id: ch.id,
        course_id: courseId.value,
        chapter_name: ch.name,
      })
      count++
    } catch {
      // continue
    } finally {
      spriteLoading.value[ch.id] = false
    }
  }
  batchSpriteLoading.value = false
  ElMessage.success(`已提交 ${count}/${chapters.value.length} 个雪碧图生成任务`)
}

const loadCategories = async () => {
  try { categories.value = await getCategories() } catch {}
}

const saveCourse = async () => {
  saving.value = true
  try {
    await updateCourse(courseId.value, {
      name: form.name,
      description: form.description || null,
      subject_id: form.subject_id,
      category_id: form.category_id,
      sort_order: form.sort_order
    })
    ElMessage.success('课程已更新')
    loadCourse()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

const triggerCoverUpload = () => {
  coverFileInput.value?.click()
}

const handleCoverFileChange = async (e: Event) => {
  const input = e.target as HTMLInputElement
  if (!input.files?.length) return
  const file = input.files[0]
  if (!file.type.startsWith('image/')) {
    ElMessage.warning('请选择图片文件')
    return
  }
  coverUploading.value = true
  try {
    const result = await uploadCourseCover(courseId.value, file)
    const url = result?.cover_image
    if (course.value) {
      course.value.cover_image = url
    }
    ElMessage.success('封面上传成功')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '封面上传失败')
  } finally {
    coverUploading.value = false
    input.value = ''
  }
}

const handleRemoveCover = async () => {
  try {
    await updateCourse(courseId.value, { cover_image: null })
    if (course.value) {
      course.value.cover_image = null
    }
    ElMessage.success('封面已移除')
  } catch {
    ElMessage.error('移除封面失败')
  }
}

const handleDelete = async () => {
  try {
    await deleteCourse(courseId.value)
    ElMessage.success('课程已删除')
    router.push('/admin/courses')
  } catch {
    ElMessage.error('删除失败')
  }
}

const handleRemoveFolder = async (folder: CourseFolder) => {
  try {
    await ElMessageBox.confirm(
      `确定移除文件夹「${folder.label || folder.folder_path}」？章节将同步删除。`,
      '移除确认',
      { confirmButtonText: '移除', cancelButtonText: '取消', type: 'warning' }
    )
    removingId.value = folder.id
    const result = await removeCourseFolder(courseId.value, folder.id)
    ElMessage.success(result.message || '已移除')
    await loadFolders()
    await loadCourse()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('移除失败')
  } finally {
    removingId.value = null
  }
}

// ─── 文件夹浏览器 ────────

const showAddFolderDialog = async () => {
  addFolderVisible.value = true
  currentPath.value = ''
  selectedFolderPaths.value = new Set()
  selectAllChecked.value = false
  await browseCurrentPath()
}

const browseCurrentPath = async () => {
  browsing.value = true
  try {
    const result = await browseFolder(currentPath.value || undefined)
    browseItems.value = result.items
  } catch {
    browseItems.value = []
  } finally {
    browsing.value = false
  }
}

const navigateToBreadcrumb = async (index: number) => {
  const crumbs = currentBreadcrumbs.value
  currentPath.value = crumbs[index].path
  selectedFolderPaths.value = new Set()
  selectAllChecked.value = false
  await browseCurrentPath()
}

const handleBrowseItem = async (item: FolderItem) => {
  if (item.type === 'file') return
  currentPath.value = item.path
  selectedFolderPaths.value = new Set()
  selectAllChecked.value = false
  await browseCurrentPath()
}

const isVideoFolder = (item: FolderItem) => {
  return item.type === 'drive' || item.type === 'folder'
}

const selectFolder = async (item: FolderItem) => {
  if (item.type === 'file') return
  try {
    await addCourseFolder(courseId.value, {
      folder_path: item.path,
      label: item.name,
      sort_order: folders.value.length
    })
    addFolderVisible.value = false
    ElMessage.success('文件夹已添加，正在后台扫描视频...')
    loadFolders()
    loadCourse()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '添加失败')
  }
}

// ─── 批量选择 ────────

const isSelected = (item: FolderItem) => selectedFolderPaths.value.has(item.path)

const toggleSelectFolder = (item: FolderItem) => {
  const s = new Set(selectedFolderPaths.value)
  if (s.has(item.path)) s.delete(item.path)
  else s.add(item.path)
  selectedFolderPaths.value = s
  selectAllChecked.value = browseItems.value.filter(i => i.type === 'folder').every(i => s.has(i.path))
}

const toggleSelectAll = (checked: boolean) => {
  const s = new Set<string>()
  if (checked) {
    browseItems.value.filter(i => i.type === 'folder').forEach(i => s.add(i.path))
  }
  selectedFolderPaths.value = s
}

const batchAddFolders = async () => {
  if (selectedFolderPaths.value.size === 0) return
  batchAdding.value = true
  try {
    const items = browseItems.value.filter(i => selectedFolderPaths.value.has(i.path))
    const result = await addCourseFoldersBatch(courseId.value, items.map(i => ({
      folder_path: i.path,
      label: i.name,
      sort_order: folders.value.length
    })))
    addFolderVisible.value = false
    const msg = result.message || `成功添加 ${result.data.added.length} 个文件夹`
    if (result.data.errors?.length) {
      ElMessage.warning(msg + `，${result.data.errors.length} 个失败`)
    } else {
      ElMessage.success(msg)
    }
    loadFolders()
    loadCourse()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '批量添加失败')
  } finally {
    batchAdding.value = false
    selectedFolderPaths.value = new Set()
  }
}

const formatDuration = (seconds: number): string => {
  if (!seconds) return '0秒'
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  return h > 0 ? `${h}小时${m}分钟` : `${m}分钟`
}

onMounted(async () => {
  await Promise.all([
    loadCourse(),
    loadFolders(),
    loadSubjects(),
    loadCategories()
  ])
  loading.value = false
})
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.course-edit-view {
  width: 100%;
  max-width: 1000px;
  margin: 0 auto;
  padding: $spacing-xxl $spacing-xl;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;

  h2 {
    margin: 0;
    font-size: 20px;
    font-family: $font-display;
    font-weight: $font-weight-medium;
    color: $text-primary;
    letter-spacing: -0.01em;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.header-actions {
  display: flex;
  gap: 10px;
  flex-shrink: 0;
}

.edit-body {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.edit-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;

  @media (max-width: 768px) {
    grid-template-columns: 1fr;
  }
}

.section {
  @include glass(0.68, 12px);
  border-radius: $border-radius-lg;
  padding: 20px 24px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-title {
  margin: 0 0 16px;
  font-size: 14px;
  font-weight: $font-weight-bold;
  color: $text-primary;

  .section-header & {
    margin: 0;
  }
}

.empty-folders {
  text-align: center;
  padding: 24px 0;
  color: $text-secondary;

  p {
    margin: 0 0 4px;
    font-size: 13px;
  }

  .hint {
    font-size: 12px;
    opacity: 0.7;
  }
}

.folder-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.folder-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: $border-radius-base;
  background: rgba(0, 0, 0, 0.03);
  transition: background $duration-base;

  &:hover {
    background: rgba(0, 0, 0, 0.06);
  }

  .folder-icon {
    color: $primary-color;
    flex-shrink: 0;
    display: flex;
    align-items: center;
  }

  .folder-info {
    flex: 1;
    min-width: 0;

    .folder-label {
      display: block;
      font-size: 13px;
      font-weight: $font-weight-medium;
      color: $text-primary;
      line-height: 1.4;
    }

    .folder-path {
      display: block;
      font-size: 11.5px;
      color: $text-secondary;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-family: monospace;
    }
  }
}

.stats-section {
  margin-top: 0;
}

.chapter-list-section {
  .section-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
  .section-header-actions { display: flex; gap: 8px; }
}

.chapter-groups { display: flex; flex-direction: column; gap: 12px; }

.folder-group {
  border: 1px solid rgba(0,0,0,0.06); border-radius: 8px; overflow: hidden;
}

.folder-group-header {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 14px; background: #f5f4ed; border-bottom: 1px solid rgba(0,0,0,0.04);
  svg { color: $primary-color; flex-shrink: 0; }
}

.folder-group-label { font-size: 13px; font-weight: 600; color: $text-primary; }
.folder-group-count { font-size: 12px; color: $text-placeholder; margin-left: auto; }

.chapter-list-inner { display: flex; flex-direction: column; }

.chapter-row {
  display: flex; align-items: center; gap: 8px;
  padding: 7px 14px 7px 6px;
  background: #fff; border-bottom: 1px solid rgba(0,0,0,0.03);
  transition: background 0.12s;
  cursor: default;
  &:last-child { border-bottom: none; }
  &:hover { background: #faf9f5; }
  &.dragging { opacity: 0.4; }
  &.drag-over { background: rgba(201,100,66,0.08); }
}

.ch-drag-handle {
  cursor: grab; color: $text-placeholder; flex-shrink: 0; padding: 4px;
  display: flex; align-items: center;
  &:active { cursor: grabbing; }
  &:hover { color: $text-secondary; }
}

.ch-order {
  width: 22px; text-align: center;
  font-size: 11px; color: $text-placeholder; font-variant-numeric: tabular-nums; flex-shrink: 0;
}

.ch-info { display: flex; align-items: center; gap: 8px; flex: 1; min-width: 0; color: $text-secondary; svg { flex-shrink: 0; color: $text-placeholder; } }
.ch-name { font-size: 13px; color: $text-primary; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ch-duration { font-size: 12px; color: $text-placeholder; white-space: nowrap; }
.ch-actions { flex-shrink: 0; }

.stats-grid {
  display: flex;
  gap: 24px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;

  .stat-value {
    font-size: 22px;
    font-weight: $font-weight-bold;
    color: $text-primary;
    font-variant-numeric: tabular-nums;
  }

  .stat-label {
    font-size: 12px;
    color: $text-secondary;
  }
}

// ─── 添加文件夹对话框 ────────

.add-folder-content {
  .dialog-desc {
    margin: -4px 0 16px;
    font-size: 13px;
    color: $text-secondary;
    line-height: 1.5;
  }
}

.folder-browser {
  border: 1px solid $border-light;
  border-radius: $border-radius-base;
  overflow: hidden;
}

.browser-toolbar {
  padding: 8px 12px;
  background: rgba(0, 0, 0, 0.03);
  border-bottom: 1px solid $border-light;
}

.browser-list {
  max-height: 320px;
  overflow-y: auto;
  padding: 4px 0;
}

.cover-section {
  .cover-upload-wrap {
    display: flex;
    gap: 16px;
    align-items: flex-start;
  }

  .cover-preview {
    width: 240px;
    height: 135px;
    border-radius: $border-radius-base;
    overflow: hidden;
    cursor: pointer;
    position: relative;
    background: $bg-muted;
    border: 1px dashed $border-color;
    transition: border-color $duration-base;

    &:hover {
      border-color: $primary-color;
      .cover-overlay {
        opacity: 1;
      }
    }
  }

  .cover-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }

  .cover-placeholder {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100%;
    color: $text-placeholder;
    gap: 8px;
    font-size: 12px;
  }

  .cover-overlay {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    background: rgba(0,0,0,0.5);
    color: #fff;
    font-size: 12px;
    opacity: 0;
    transition: opacity $duration-base;
  }

  .cover-hint {
    p {
      font-size: 12px;
      color: $text-secondary;
      margin: 0 0 8px;
    }
  }
}

.batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-top: 1px solid $border-light;
  background: $primary-soft;
  .batch-info { font-size: 12px; color: $primary-color; font-weight: $font-weight-medium; }
}

.browser-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  cursor: pointer;
  color: $text-primary;
  font-size: 13px;
  transition: background $duration-base;

  &:hover {
    background: rgba(0, 0, 0, 0.04);
  }

  &.disabled {
    opacity: 0.45;
    cursor: default;
  }

  &.selected {
    background: $primary-soft;
  }

  .item-name {
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .item-select {
    font-size: 11.5px;
    color: $primary-color;
    font-weight: $font-weight-medium;
    padding: 2px 8px;
    border-radius: $border-radius-sm;
    background: $primary-soft;
    flex-shrink: 0;

    &:hover {
      background: $primary-color;
      color: #fff;
    }
  }
}
</style>
