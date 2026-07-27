<template>
  <div class="course-group-manager">
    <div class="page-header">
      <h2>课程组管理</h2>
      <el-button type="primary" @click="showCreateDialog">
        <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M7 2v10M2 7h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>新建课程组
      </el-button>
    </div>
    <div class="search-bar">
      <el-input v-model="searchKeyword" placeholder="搜索课程组名称..." clearable @input="handleSearch">
        <template #prefix>
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="6" cy="6" r="4" stroke="currentColor" stroke-width="1.3"/><path d="M9.5 9.5L13 13" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
        </template>
      </el-input>
      <el-select v-model="filterActive" placeholder="状态筛选" clearable @change="loadGroups">
        <el-option label="全部" :value="null" />
        <el-option label="已启用" :value="true" />
        <el-option label="已禁用" :value="false" />
      </el-select>
    </div>
    <div v-loading="loading" class="group-list">
      <el-empty v-if="groups.length === 0 && !loading" description="暂无课程组"><el-button type="primary" @click="showCreateDialog">创建第一个课程组</el-button></el-empty>
      <div v-else class="group-grid">
        <div v-for="group in groups" :key="group.id" class="group-card" :class="{ inactive: !group.is_active }" @click="router.push('/course-group/' + group.id)">
          <div class="group-header">
            <div class="group-icon">
              <img v-if="group.cover_image" :src="group.cover_image" :alt="group.name" class="group-card-cover" />
              <svg v-else width="28" height="28" viewBox="0 0 28 28" fill="none"><path d="M5 9h8l2 2h8v12H5V9z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>
            </div>
            <div class="group-info">
              <h3 class="group-name">{{ group.name }}</h3>
              <p class="group-path" :title="group.folder_path || ''">{{ group.folder_path }}</p>
            </div>
            <el-dropdown trigger="click" @click.stop>
              <el-button :icon="MoreFilled" circle @click.stop />
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item @click="handleScan(group)">
                    <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:6px"><path d="M1 6h10M3.5 2.5H2.5v2M8.5 2.5h1v2M3.5 9.5H2.5v-2M8.5 9.5h1v-2" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/><circle cx="6" cy="6" r="1.5" stroke="currentColor" stroke-width="1.1"/></svg>扫描课程
                  </el-dropdown-item>
                  <el-dropdown-item @click="showEditDialog(group)">
                    <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:6px"><path d="M2 8.5V10h1.5l5.9-5.9-1.5-1.5L2 8.5z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/><path d="M7 3l2 2" stroke="currentColor" stroke-width="1.2"/></svg>编辑
                  </el-dropdown-item>
                  <el-dropdown-item @click="handleToggleActive(group)">
                    <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:6px"><path d="M4 2h4l2 2v6H2V4l2-2z" stroke="currentColor" stroke-width="1.2"/><path d="M4 6l1.5 1.5L8 5" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/></svg>{{ group.is_active ? '禁用' : '启用' }}
                  </el-dropdown-item>
                  <el-dropdown-item divided @click="handleDelete(group)">
                    <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:6px"><path d="M2 3h8M4.5 3V2a1 1 0 011-1h1a1 1 0 011 1v1M9.5 3v7a1 1 0 01-1 1h-5a1 1 0 01-1-1V3" stroke="#b53333" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/></svg><span style="color:#b53333">删除</span>
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
          <div v-if="group.description" class="group-description">{{ group.description }}</div>
          <div class="group-tags" v-if="group.category_name || group.uploader_name">
            <el-tag v-if="group.category_name" size="small">{{ group.category_name }}</el-tag>
            <span v-if="group.uploader_name" class="uploader-label">上传人: {{ group.uploader_name }}</span>
          </div>
          <div class="group-stats">
            <div class="stat-item"><span class="stat-value">{{ group.course_count }}</span><span class="stat-label">课程</span></div>
            <div class="stat-item"><span class="stat-value">{{ formatDuration(group.total_duration) }}</span><span class="stat-label">总时长</span></div>
            <div class="stat-item"><span class="stat-value">{{ group.sort_order }}</span><span class="stat-label">排序</span></div>
          </div>
          <div class="group-footer"><span class="create-time">创建于 {{ formatDate(group.created_at) }}</span><el-tag :type="group.is_active ? 'success' : 'info'" size="small">{{ group.is_active ? '已启用' : '已禁用' }}</el-tag></div>
        </div>
      </div>
      <div v-if="total > 0" class="pagination"><el-pagination v-model:current-page="currentPage" :page-size="20" :total="total" layout="prev, pager, next" background @current-change="loadGroups" /></div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editingGroup ? '编辑课程组' : '新建课程组'" width="500px" :close-on-click-modal="false" append-to-body>
      <el-form :model="form" label-width="100px" :rules="rules" ref="formRef">
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" placeholder="请输入课程组名称" /></el-form-item>
        <el-form-item label="描述" prop="description"><el-input v-model="form.description" type="textarea" :rows="3" placeholder="可选" /></el-form-item>
        <el-form-item label="排序" prop="sort_order"><el-input-number v-model="form.sort_order" :min="0" :max="999" /></el-form-item>
        <el-form-item label="分类" prop="category_id">
          <el-select v-model="form.category_id" placeholder="选择课程组分类" clearable style="width:100%">
            <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="editingGroup" label="课程封面">
          <div class="cover-upload-wrap">
            <div class="cover-preview">
              <img v-if="editingGroup.cover_image" :src="editingGroup.cover_image" class="cover-preview-img" />
              <div v-else class="cover-preview-placeholder">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none"><path d="M5 8h5l2 2h8v9H5V8z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>
              </div>
              <div class="cover-upload-overlay" @click="triggerCoverUpload">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M8 2v12M2 8h12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
                <span>上传封面</span>
              </div>
            </div>
            <span class="cover-hint">建议尺寸 16:9，支持 JPG/PNG，最大 10MB</span>
          </div>
          <input ref="coverFileInput" type="file" accept="image/*" style="display:none" @change="handleCoverFileChange" />
        </el-form-item>
        <el-form-item v-if="editingGroup" label="关联课程" class="course-form-item">
          <div class="course-manage">
            <div class="course-subsection">
              <div class="subsection-title">已关联课程 <span class="count-badge">{{ groupCourses.length }}</span></div>
              <div v-if="groupCourses.length === 0 && !loadingCourses" class="subsection-empty">暂无关联课程</div>
              <div v-loading="loadingCourses" class="subsection-list">
                <div v-for="c in groupCourses" :key="c.id" class="course-item">
                  <span class="course-name">{{ c.name }}</span>
                  <el-button size="small" text type="danger" @click="handleRemoveCourse(c.id)" :loading="operatingId === c.id">移除</el-button>
                </div>
              </div>
            </div>
            <div class="course-divider"></div>
            <div class="course-subsection">
              <div class="subsection-title">可添加课程 <span class="count-badge">{{ unassignedCourses.length }}</span></div>
              <div v-if="unassignedCourses.length === 0 && !loadingCourses" class="subsection-empty">暂无未分配的课程</div>
              <div v-loading="loadingCourses" class="subsection-list">
                <div v-for="c in unassignedCourses" :key="c.id" class="course-item">
                  <span class="course-name">{{ c.name }}</span>
                  <el-button size="small" text type="primary" @click="handleAddCourse(c.id)" :loading="operatingId === c.id">添加</el-button>
                </div>
              </div>
            </div>
          </div>
        </el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible = false">取消</el-button><el-button type="primary" @click="handleSubmit" :loading="submitting">{{ editingGroup ? '保存' : '创建' }}</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { MoreFilled } from '@element-plus/icons-vue'
import { getCourseGroups, createCourseGroup, updateCourseGroup, deleteCourseGroup, scanCourseGroup, uploadGroupCover } from '@/api/courseGroups'
import { getCourseGroupCategories } from '@/api/courseGroupCategories'
import { getCourses, updateCourse } from '@/api/courses'
import type { CourseGroup, CourseGroupCategory, Course } from '@/types'

const router = useRouter()
const loading = ref(false)
const submitting = ref(false)
const groups = ref<CourseGroup[]>([])
const total = ref(0)
const currentPage = ref(1)
const searchKeyword = ref('')
const filterActive = ref<boolean | null>(null)
const dialogVisible = ref(false)
const editingGroup = ref<CourseGroup | null>(null)
const formRef = ref<FormInstance>()
const categories = ref<CourseGroupCategory[]>([])
const form = reactive({ name: '', description: '', folder_path: '', sort_order: 0, category_id: '' })
const rules: FormRules = { name: [{ required: true, message: '请输入课程组名称', trigger: 'blur' }] }

// 课程关联
const unassignedCourses = ref<Course[]>([])
const groupCourses = ref<Course[]>([])
const loadingCourses = ref(false)
const operatingId = ref<string | null>(null)

// 封面上传
const coverFileInput = ref<HTMLInputElement>()
const uploadingCover = ref(false)

const triggerCoverUpload = () => coverFileInput.value?.click()

const handleCoverFileChange = async (e: Event) => {
  const target = e.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file || !editingGroup.value) return
  uploadingCover.value = true
  try {
    const result = await uploadGroupCover(editingGroup.value.id, file)
    // 加时间戳避免浏览器继续使用缓存的旧封面
    editingGroup.value.cover_image = result.cover_image + '?t=' + Date.now()
    ElMessage.success('封面上传成功')
    loadGroups()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '封面上传失败')
  } finally {
    uploadingCover.value = false
    target.value = ''
  }
}

let searchTimer: ReturnType<typeof setTimeout> | null = null
const handleSearch = () => { if (searchTimer) clearTimeout(searchTimer); searchTimer = setTimeout(() => { currentPage.value = 1; loadGroups() }, 300) }

const loadGroups = async () => {
  loading.value = true
  try { const result = await getCourseGroups({ page: currentPage.value, page_size: 20, search: searchKeyword.value || null, is_active: filterActive.value }); groups.value = result.items; total.value = result.total }
  catch { ElMessage.error('加载课程组失败') }
  finally { loading.value = false }
}

const loadAvailableCourses = async () => {
  if (!editingGroup.value) return
  loadingCourses.value = true
  try {
    const [unassigned, current] = await Promise.all([
      getCourses({ page: 1, page_size: 9999, course_group_id: '__none__' }),
      getCourses({ page: 1, page_size: 9999, course_group_id: editingGroup.value.id })
    ])
    unassignedCourses.value = unassigned.items
    groupCourses.value = current.items
  } catch {}
  finally { loadingCourses.value = false }
}

const showCreateDialog = () => { editingGroup.value = null; form.name = ''; form.description = ''; form.folder_path = ''; form.sort_order = 0; form.category_id = ''; dialogVisible.value = true }
const showEditDialog = (group: CourseGroup) => {
  editingGroup.value = group
  form.name = group.name
  form.description = group.description || ''
  form.folder_path = group.folder_path || ''
  form.sort_order = group.sort_order
  form.category_id = group.category_id || ''
  dialogVisible.value = true
  loadAvailableCourses()
}

const handleAddCourse = async (courseId: string) => {
  if (!editingGroup.value) return
  operatingId.value = courseId
  try {
    await updateCourse(courseId, { course_group_id: editingGroup.value.id })
    ElMessage.success('已添加')
    loadAvailableCourses()
    loadGroups()
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '添加失败') }
  finally { operatingId.value = null }
}

const handleRemoveCourse = async (courseId: string) => {
  operatingId.value = courseId
  try {
    await updateCourse(courseId, { course_group_id: '' })
    ElMessage.success('已移除')
    loadAvailableCourses()
    loadGroups()
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '移除失败') }
  finally { operatingId.value = null }
}

const handleSubmit = async () => {
  if (!formRef.value) return; await formRef.value.validate(async (valid) => {
    if (!valid) return; submitting.value = true
    try {
      if (editingGroup.value) {
        await updateCourseGroup(editingGroup.value.id, { name: form.name, description: form.description || null, sort_order: form.sort_order, category_id: form.category_id || null })
        ElMessage.success('更新成功')
      }
      else {
        await createCourseGroup({ name: form.name, description: form.description || null, sort_order: form.sort_order, category_id: form.category_id || null })
        ElMessage.success('创建成功')
      }
      dialogVisible.value = false; loadGroups()
    } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '操作失败') }
    finally { submitting.value = false }
  })
}

const handleScan = (group: CourseGroup) => {
  ElMessage.info('正在后台扫描文件夹...')
  scanCourseGroup(group.id).then(result => {
    ElMessage.success(`扫描任务已提交：${result?.data?.message || '课程组扫描已加入队列'}`)
    router.push('/admin/scan-tasks')
    loadGroups()
  }).catch(() => {
    ElMessage.error('扫描失败')
  })
}

const handleToggleActive = async (group: CourseGroup) => {
  try { await updateCourseGroup(group.id, { is_active: !group.is_active }); ElMessage.success(group.is_active ? '已禁用' : '已启用'); loadGroups() }
  catch { ElMessage.error('操作失败') }
}

const handleDelete = async (group: CourseGroup) => {
  try { await ElMessageBox.confirm(`确定删除课程组「${group.name}」吗？\n该组下有 ${group.course_count} 个课程`, '删除确认', { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }); await deleteCourseGroup(group.id); ElMessage.success('已删除'); loadGroups() }
  catch (e) { if (e !== 'cancel') ElMessage.error('删除失败') }
}

const formatDuration = (seconds: number): string => { if (!seconds) return '0秒'; const h = Math.floor(seconds / 3600); const m = Math.floor((seconds % 3600) / 60); return h > 0 ? `${h}小时${m}分钟` : `${m}分钟` }
const formatDate = (dateStr: string): string => new Date(dateStr).toLocaleDateString('zh-CN')

const loadCategories = async () => { try { categories.value = await getCourseGroupCategories() } catch {} }

onMounted(() => { loadGroups(); loadCategories() })
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.search-bar { display: flex; gap: 12px; margin-bottom: 20px; .el-input { max-width: 320px; } .el-select { width: 120px; } }
.group-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 16px; }

.group-card { background: $bg-elevated; border: 1px solid $border-color; border-radius: $border-radius-lg; padding: 16px; transition: all $duration-base $ease-spring;
  &:hover { border-color: $border-light; box-shadow: $ring-warm; }
  &.inactive { opacity: 0.55; }

  .group-header { display: flex; align-items: flex-start; gap: 12px; margin-bottom: 12px;
    .group-icon { color: $text-placeholder; flex-shrink: 0; }
    .group-info { flex: 1; min-width: 0;
      .group-name { margin: 0 0 3px; font-family: $font-display; font-size: $font-size-xl; font-weight: $font-weight-medium; color: $text-primary; letter-spacing: -0.01em; }
      .group-path { margin: 0; font-size: 12px; color: $text-placeholder; word-break: break-all; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: $font-mono; }
    }
  }

  .group-description { font-size: 13px; color: $text-regular; margin-bottom: 12px; line-height: 1.55; }

  .group-tags { display: flex; align-items: center; gap: 8px; margin-bottom: 10px;
    .uploader-label { font-size: 12px; color: $text-placeholder; }
  }

  .group-stats { display: flex; gap: 24px; padding: 12px 0 0; margin-bottom: 12px; border-top: 1px solid $border-color;
    .stat-item { display: flex; flex-direction: column; gap: 1px;
      .stat-value { font-size: 16px; font-weight: $font-weight-bold; color: $text-primary; font-variant-numeric: tabular-nums; }
      .stat-label { font-size: 11px; color: $text-placeholder; }
    }
  }

  .group-footer { display: flex; justify-content: space-between; align-items: center;
    .create-time { font-size: 11px; color: $text-placeholder; font-variant-numeric: tabular-nums; }
  }
}

.pagination { display: flex; justify-content: center; margin-top: 28px; padding-bottom: 16px; }
.folder-select { display: flex; gap: 10px; .el-input { flex: 1; } }

/* 封面上传 */
.cover-upload-wrap { display: flex; flex-direction: column; gap: 8px; width: 100%; }

.cover-preview { position: relative; width: 260px; height: 146px; border-radius: $border-radius-base; overflow: hidden; background: $bg-muted; display: flex; align-items: center; justify-content: center; color: $text-placeholder; border: 1px dashed $border-color;
  .cover-preview-img { width: 100%; height: 100%; object-fit: cover; }
  .cover-preview-placeholder { display: flex; align-items: center; justify-content: center; }
  .cover-upload-overlay { position: absolute; inset: 0; background: rgba(0,0,0,0.55); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; color: #fff; font-size: 13px; font-weight: 600; cursor: pointer; opacity: 1; transition: background $duration-fast;
    &:hover { background: rgba(0,0,0,0.7); }
  }
}

.cover-hint { font-size: 11px; color: $text-placeholder; }

.group-card-cover { width: 28px; height: 28px; border-radius: 4px; object-fit: cover; }

/* 课程关联管理 */
.course-manage { width: 100%; }
.course-subsection { margin-bottom: 10px;
  &:last-child { margin-bottom: 0; }
}
.subsection-title { font-size: 12px; font-weight: $font-weight-medium; color: $text-regular; margin-bottom: 6px; display: flex; align-items: center; gap: 6px; }
.count-badge { display: inline-flex; align-items: center; justify-content: center; min-width: 18px; height: 18px; padding: 0 5px; border-radius: 9px; background: $bg-color; color: $text-placeholder; font-size: 11px; font-weight: $font-weight-medium; }
.subsection-empty { font-size: 12px; color: $text-placeholder; padding: 8px 0; }
.subsection-list { max-height: 180px; overflow-y: auto; }
.course-item { display: flex; align-items: center; justify-content: space-between; padding: 6px 8px; border-radius: $border-radius-sm; transition: background $duration-base;
  &:hover { background: $bg-color; }
  .course-name { font-size: 12.5px; color: $text-primary; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; min-width: 0; margin-right: 8px; }
}
.course-divider { height: 1px; background: $border-color; margin: 8px 0; }

/* 覆盖 el-form-item 的内边距 */
:deep(.course-form-item .el-form-item__content) { align-items: stretch; }
</style>
