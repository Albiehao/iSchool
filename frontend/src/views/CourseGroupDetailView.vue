<template>
  <div class="group-detail-view page-container">
    <div class="page-header">
      <div class="header-left">
        <el-button text @click="router.back()">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M9 3L5 7l4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>返回
        </el-button>
        <h2>{{ group?.name || '加载中...' }}</h2>
      </div>
      <div class="header-actions">
        <el-button v-if="isGroupOwner" @click="showCreateCourseDialog = true">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M7 2v10M2 7h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>创建课程
        </el-button>
        <el-button v-if="isGroupOwner" @click="openSelectCourse">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M3 4h8v8H3V4z" stroke="currentColor" stroke-width="1.4"/><path d="M5 7l1.5 1.5L9 6" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>选择课程
        </el-button>
        <el-button @click="handleScan">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M1.5 7h11M4.5 3H3v2M9.5 3H11v2M4.5 11H3V9M9.5 11H11V9" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/><circle cx="7" cy="7" r="2" stroke="currentColor" stroke-width="1.2"/></svg>扫描
        </el-button>
        <el-dropdown v-if="isGroupOwner" trigger="click">
          <el-button :icon="MoreFilled" circle />
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="showEditDialog">
                <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:6px"><path d="M2 8.5V10h1.5l5.9-5.9-1.5-1.5L2 8.5z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/><path d="M7 3l2 2" stroke="currentColor" stroke-width="1.2"/></svg>编辑
              </el-dropdown-item>
              <el-dropdown-item @click="handleDelete">
                <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:6px"><path d="M2 3h8M4.5 3V2a1 1 0 011-1h1a1 1 0 011 1v1M9.5 3v7a1 1 0 01-1 1h-5a1 1 0 01-1-1V3" stroke="#b53333" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/></svg><span style="color:#b53333">删除</span>
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <div v-if="group" class="group-info">
      <div class="group-header-card">
        <div class="group-cover-section">
          <img v-if="group.cover_image" :src="group.cover_image" :alt="group.name" class="group-detail-cover" />
          <div v-else class="group-cover-placeholder">
            <svg width="40" height="40" viewBox="0 0 40 40" fill="none"><path d="M8 14h10l3 3h11v16H8V14z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>
          </div>
          <div v-if="auth.isAdmin || isGroupOwner" class="cover-upload-overlay" @click="triggerCoverUpload">
            <svg width="18" height="18" viewBox="0 0 18 18" fill="none"><path d="M9 3v12M3 9h12" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
            <span>更换封面</span>
          </div>
        </div>
        <div class="group-meta-info">
          <h2 class="group-title">{{ group.name }}</h2>
          <div class="info-row"><span class="info-label">文件夹路径</span><span class="info-value"><svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M2 4.5h4l1 1h5v5H2v-6z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg>{{ group.folder_path }}</span></div>
          <div class="info-row" v-if="group.category_name"><span class="info-label">分类</span><span class="info-value">{{ group.category_name }}</span></div>
          <div class="info-row" v-if="group.uploader_name"><span class="info-label">上传人</span><span class="info-value">{{ group.uploader_name }}</span></div>
          <div class="info-row"><span class="info-label">课程数量</span><span class="info-value">{{ group.course_count }} 个</span></div>
          <div class="info-row"><span class="info-label">总时长</span><span class="info-value">{{ formatDuration(group.total_duration) }}</span></div>
          <div v-if="group.description" class="info-row"><span class="info-label">描述</span><span class="info-value">{{ group.description }}</span></div>
        </div>
      </div>
      <input ref="coverFileInput" type="file" accept="image/*" style="display:none" @change="handleCoverFileChange" />
    </div>

    <div v-if="group" class="course-section">
      <div class="section-header">
        <h3>课程列表</h3>
        <el-input v-model="searchKeyword" placeholder="搜索课程..." clearable class="search-input" @input="handleSearch">
          <template #prefix>
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="6" cy="6" r="4" stroke="currentColor" stroke-width="1.3"/><path d="M9.5 9.5L13 13" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
          </template>
        </el-input>
      </div>
      <div v-loading="loading" class="course-list">
        <el-empty v-if="courses.length === 0 && !loading" description="暂无课程"><el-button type="primary" @click="handleScan">扫描课程</el-button></el-empty>
        <div v-else class="course-grid-inner">
          <div v-for="course in courses" :key="course.id" class="course-card" @click="playCourse(course.id)">
            <div class="course-cover">
              <img v-if="course.cover_image || course.thumbnail_path" :src="course.cover_image || course.thumbnail_path || undefined" :alt="course.name" />
              <svg v-else width="32" height="32" viewBox="0 0 32 32" fill="none"><circle cx="16" cy="16" r="12" stroke="currentColor" stroke-width="1.5" opacity="0.5"/><path d="M14 11v10l7-5-7-5z" fill="currentColor" opacity="0.5"/></svg>
              <span class="duration-badge">{{ formatDurationBrief(course.total_duration ?? 0) }}</span>
            </div>
            <div class="course-info">
              <h4 class="course-name">{{ course.name }}</h4>
              <div class="course-meta">
                <span v-if="course.chapter_count != null">{{ course.chapter_count }} 课时</span>
                <span><svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M2.5 3h7v7h-7V3z" stroke="currentColor" stroke-width="1.2"/></svg>{{ course.chapter_count ?? 0 }} 节</span>
              </div>
              <el-button v-if="isGroupOwner" size="small" text type="primary" class="manage-btn" @click.stop="router.push(`/admin/course/${course.id}/edit`)">管理</el-button>
              <el-button v-if="isGroupOwner" size="small" text type="danger" class="manage-btn" @click.stop="handleRemoveCourse(course.id)">移除</el-button>
            </div>
          </div>
        </div>
        <div v-if="courseTotal > 0" class="pagination">
          <el-pagination v-model:current-page="coursePage" :page-size="12" :total="courseTotal" layout="prev, pager, next" background @current-change="loadCourses" />
        </div>
      </div>
    </div>

    <el-dialog v-model="editDialogVisible" title="编辑课程组" width="500px">
      <el-form :model="editForm" label-width="100px">
        <el-form-item label="课程组名称"><el-input v-model="editForm.name" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="editForm.description" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="分类">
          <el-select v-model="editForm.category_id" placeholder="选择课程组分类" clearable style="width:100%">
            <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleUpdate">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showCreateCourseDialog" title="创建课程" width="500px">
      <el-form :model="courseForm" label-width="100px" size="small">
        <el-form-item label="课程名称" required>
          <el-input v-model="courseForm.name" placeholder="请输入课程名称" />
        </el-form-item>
        <el-form-item label="课程分类">
          <el-select v-model="courseForm.category_id" placeholder="选择课程分类" clearable style="width:100%">
            <el-option v-for="cat in courseCategories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="科目">
          <el-select v-model="courseForm.subject_id" placeholder="选择科目" clearable style="width:100%">
            <el-option v-for="sub in subjects" :key="sub.id" :label="sub.name" :value="sub.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateCourseDialog = false">取消</el-button>
        <el-button type="primary" :loading="creatingCourse" @click="handleCreateCourse">创建</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showSelectCourseDialog" title="选择课程添加到课程组" width="500px">
      <div v-loading="loadingUnassigned" class="select-course-dialog">
        <el-empty v-if="unassignedCourses.length === 0 && !loadingUnassigned" description="暂无未分配的课程" />
        <div v-for="c in unassignedCourses" :key="c.id" class="select-course-item">
          <span class="course-name">{{ c.name }}</span>
          <el-button size="small" text type="primary" @click="handleAddCourse(c.id)" :loading="addingCourseId === c.id">添加</el-button>
        </div>
      </div>
      <template #footer>
        <el-button @click="showSelectCourseDialog = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { MoreFilled } from '@element-plus/icons-vue'
import { getCourseGroup, updateCourseGroup, deleteCourseGroup, scanCourseGroup, getCoursesByGroup, uploadGroupCover, addCourseToGroup, removeCourseFromGroup } from '@/api/courseGroups'
import { getCourseGroupCategories } from '@/api/courseGroupCategories'
import { getCategories } from '@/api/categories'
import { getSubjects } from '@/api/subjects'
import { getCourses, createCourse, updateCourse } from '@/api/courses'
import type { CourseGroup, Course, CourseGroupCategory, Category, Subject } from '@/types'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const isGroupOwner = computed(() => {
  if (!group.value) return false
  return auth.isAdmin || group.value.uploader_id === auth.user?.id
})

const router = useRouter()
const route = useRoute()
const groupId = computed(() => route.params.id as string)
const group = ref<CourseGroup | null>(null)
const loading = ref(false)
const courses = ref<Course[]>([])
const courseTotal = ref(0)
const coursePage = ref(1)
const searchKeyword = ref('')
const editDialogVisible = ref(false)
const editForm = reactive({ name: '', description: '', category_id: '' })
const categories = ref<CourseGroupCategory[]>([])
const courseCategories = ref<Category[]>([])
const subjects = ref<Subject[]>([])
const showCreateCourseDialog = ref(false)
const creatingCourse = ref(false)
const courseForm = reactive({ name: '', category_id: '', subject_id: '' })

// 选择课程
const showSelectCourseDialog = ref(false)
const unassignedCourses = ref<Course[]>([])
const loadingUnassigned = ref(false)
const addingCourseId = ref<string | null>(null)

// 封面上传
const coverFileInput = ref<HTMLInputElement>()
const uploadingCover = ref(false)

const triggerCoverUpload = () => coverFileInput.value?.click()

const handleCoverFileChange = async (e: Event) => {
  const target = e.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file || !groupId.value) return
  uploadingCover.value = true
  try {
    const result = await uploadGroupCover(groupId.value, file)
    // 加时间戳避免浏览器继续使用缓存的旧封面
    if (group.value) group.value.cover_image = result.cover_image + '?t=' + Date.now()
    ElMessage.success('封面上传成功')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '封面上传失败')
  } finally {
    uploadingCover.value = false
    target.value = ''
  }
}

const loadGroup = async () => {
  try {
    group.value = await getCourseGroup(groupId.value)
  } catch { ElMessage.error('加载课程组失败'); router.back() }
}

const loadCourses = async () => {
  loading.value = true
  try {
    const result = await getCoursesByGroup(groupId.value, { page: coursePage.value, page_size: 12, search: searchKeyword.value || null })
    courses.value = result.items; courseTotal.value = result.total
  } catch {}
  finally { loading.value = false }
}

let searchTimer: ReturnType<typeof setTimeout> | null = null
const handleSearch = () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => { coursePage.value = 1; loadCourses() }, 300)
}

const handleScan = () => {
  ElMessage.info('正在后台扫描文件夹...')
  scanCourseGroup(groupId.value).then(result => {
    ElMessage.success(`扫描任务已提交：${result?.data?.message || '课程组扫描已加入队列'}`)
    router.push('/admin/scan-tasks')
  }).catch(() => {
    ElMessage.error('扫描失败')
  })
}

const handleCreateCourse = async () => {
  if (!courseForm.name) { ElMessage.warning('请输入课程名称'); return }
  creatingCourse.value = true
  try {
    await createCourse({ name: courseForm.name, category_id: courseForm.category_id || null, subject_id: courseForm.subject_id || null, course_group_id: groupId.value })
    ElMessage.success('课程创建成功')
    showCreateCourseDialog.value = false
    courseForm.name = ''; courseForm.category_id = ''; courseForm.subject_id = ''
    loadCourses()
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '创建失败') }
  finally { creatingCourse.value = false }
}

const openSelectCourse = () => {
  showSelectCourseDialog.value = true
  loadUnassignedCourses()
}

const loadUnassignedCourses = async () => {
  loadingUnassigned.value = true
  try {
    const result = await getCourses({ page: 1, page_size: 9999, course_group_id: '__none__' })
    unassignedCourses.value = result.items
  } catch {}
  finally { loadingUnassigned.value = false }
}

const handleAddCourse = async (courseId: string) => {
  addingCourseId.value = courseId
  try {
    await updateCourse(courseId, { course_group_id: groupId.value })
    ElMessage.success('已添加')
    if (showSelectCourseDialog.value) loadUnassignedCourses()
    loadCourses()
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '添加失败') }
  finally { addingCourseId.value = null }
}

const handleRemoveCourse = async (courseId: string) => {
  try {
    await removeCourseFromGroup(groupId.value, courseId)
    ElMessage.success('已从课程组移除')
    loadCourses()
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '移除失败') }
}

const showEditDialog = () => { if (group.value) { editForm.name = group.value.name; editForm.description = group.value.description || ''; editForm.category_id = group.value.category_id || ''; editDialogVisible.value = true } }

const handleUpdate = async () => {
  try { await updateCourseGroup(groupId.value, { name: editForm.name, description: editForm.description || null, category_id: editForm.category_id || null }); ElMessage.success('更新成功'); editDialogVisible.value = false; loadGroup() }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '更新失败') }
}

const handleDelete = async () => {
  try {
    await ElMessageBox.confirm(`确定要删除课程「${group.value?.name}」吗？`, '删除确认', { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' })
    await deleteCourseGroup(groupId.value); ElMessage.success('课程已删除'); router.push('/')
  } catch (e) { if (e !== 'cancel') ElMessage.error('删除失败') }
}

const playCourse = (courseId: string) => router.push(`/course/${courseId}`)
const formatDuration = (seconds: number): string => { if (!seconds) return '0秒'; const h = Math.floor(seconds / 3600); const m = Math.floor((seconds % 3600) / 60); return h > 0 ? `${h}小时${m}分钟` : `${m}分钟` }
const formatDurationBrief = (seconds: number): string => { if (!seconds) return '00:00'; const h = Math.floor(seconds / 3600); const m = Math.floor((seconds % 3600) / 60); const s = Math.floor(seconds % 60); return h > 0 ? `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}` : `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}` }
const formatFileSize = (bytes: number): string => { if (!bytes) return '0 B'; const k = 1024; const sizes = ['B','KB','MB','GB','TB']; const i = Math.floor(Math.log(bytes) / Math.log(k)); return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i] }

onMounted(() => { loadGroup(); loadCourses(); loadCategories() })

const loadCategories = async () => {
  try {
    categories.value = await getCourseGroupCategories()
    courseCategories.value = await getCategories()
    subjects.value = await getSubjects()
  } catch {}
}
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;
  .header-left { display: flex; align-items: center; gap: 12px; min-width: 0;
    h2 { margin: 0; font-size: 22px; font-family: $font-display; font-weight: $font-weight-medium; color: $text-primary; letter-spacing: -0.01em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  }
  .header-actions { display: flex; gap: 10px; flex-shrink: 0; }
}

.group-info { margin-bottom: 20px; }
.group-header-card { @include glass(0.68, 16px); border-radius: $border-radius-lg; display: flex; gap: 24px; padding: 20px; align-items: flex-start;
  .group-meta-info { flex: 1; min-width: 0;
    .group-title { margin: 0 0 12px; font-size: 20px; font-family: $font-display; font-weight: $font-weight-medium; color: $text-primary; letter-spacing: -0.01em; }
    .info-row { display: flex; align-items: flex-start; padding: 8px 0; &:not(:last-child) { border-bottom: 1px solid $border-light; }
      .info-label { width: 80px; color: $text-secondary; font-size: 12.5px; flex-shrink: 0; }
      .info-value { flex: 1; color: $text-primary; font-size: 13px; display: flex; align-items: center; gap: 6px; word-break: break-all; font-variant-numeric: tabular-nums; }
    }
  }
}

.group-cover-section { position: relative; width: 200px; height: 130px; border-radius: $border-radius-base; overflow: hidden; flex-shrink: 0; background: $bg-muted; display: flex; align-items: center; justify-content: center; color: $text-placeholder;
  .group-detail-cover { width: 100%; height: 100%; object-fit: cover; }
  .group-cover-placeholder { display: flex; align-items: center; justify-content: center; }
  .cover-upload-overlay { position: absolute; inset: 0; background: rgba(0,0,0,0.55); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; color: #fff; font-size: 13px; font-weight: 600; cursor: pointer; opacity: 1; transition: background $duration-fast;
    &:hover { background: rgba(0,0,0,0.7); }
  }
}

.course-section {
  .section-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px;
    h3 { margin: 0; font-size: 16px; font-family: $font-display; font-weight: $font-weight-medium; color: $text-primary; letter-spacing: -0.01em; display: flex; align-items: center; gap: 8px; }
    .search-input { width: 260px; }
  }
}

.course-grid-inner { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }

.course-card { @include glass(0.65, 12px); border-radius: $border-radius-lg; overflow: hidden; cursor: pointer; @include tap-highlight; transition: all $duration-base $ease-spring;
  &:hover { box-shadow: $shadow-float; transform: translateY(-2px); border-color: $border-light;
    .course-cover img { transform: scale(1.04); } .course-name { color: $primary-color; }
  }
  &:active { transform: translateY(0); box-shadow: $shadow-xs; }
}

.course-cover { height: 128px; background: #000; display: flex; align-items: center; justify-content: center; color: rgba(255, 255, 255, 0.8); position: relative; overflow: hidden;
  &::before { content: ''; position: absolute; inset: 0; background: radial-gradient(140% 100% at 0% 0%, rgba(201, 100, 66, 0.25), transparent 55%); }
  img { width: 100%; height: 100%; object-fit: cover; position: absolute; top: 0; left: 0; transition: transform $duration-slow $ease-spring; }
  .duration-badge { position: absolute; bottom: 8px; right: 8px; background: rgba(20, 20, 19, 0.78); backdrop-filter: blur(6px); color: #fff; padding: 3px 8px; border-radius: $border-radius-sm; font-size: 11px; font-weight: $font-weight-medium; font-variant-numeric: tabular-nums; z-index: 1; }
}

.course-info { padding: 12px 14px 14px;
  .course-name { margin: 0 0 8px; font-size: 13.5px; font-weight: $font-weight-bold; color: $text-primary; letter-spacing: -0.1px; line-height: 1.45; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .course-meta { display: flex; flex-wrap: wrap; gap: 10px;
    span { display: inline-flex; align-items: center; gap: 4px; font-size: 11.5px; color: $text-secondary; font-variant-numeric: tabular-nums; }
  }
  .manage-btn { margin-top: 8px; }
}

.pagination { display: flex; justify-content: center; margin-top: 24px; }

.select-course-dialog { min-height: 120px; max-height: 400px; overflow-y: auto; }
.select-course-item { display: flex; align-items: center; justify-content: space-between; padding: 8px 4px; border-bottom: 1px solid $border-color;
  &:last-child { border-bottom: none; }
  .course-name { font-size: 13px; color: $text-primary; flex: 1; min-width: 0; margin-right: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
}
</style>
