<template>
  <div class="my-groups page-container">
    <div class="page-header">
      <h1 class="page-title">我的课程组</h1>
      <p class="page-desc">已选课程按课程组展示，点击进入学习</p>
    </div>

    <div v-loading="loading" class="groups-wrap">
      <template v-if="groups.length > 0">
        <div class="group-grid">
          <article
            v-for="(g, idx) in groups"
            :key="g.id"
            class="group-card"
            :style="{ animationDelay: (idx * 30) + 'ms' }"
            @click="goToGroup(g)"
          >
            <div class="group-cover">
              <img v-if="g.cover_image" :src="g.cover_image" :alt="g.name" class="cover-img" />
              <template v-else>
                <span class="cover-placeholder">
                  <svg width="28" height="28" viewBox="0 0 18 18" fill="none"><path d="M3 5h5l2 2h5v8H3V5z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>
                </span>
              </template>
            </div>
            <div class="group-body">
              <h3 class="group-name">{{ g.name }}</h3>
              <div class="group-progress">
                <div class="progress-bar">
                  <div class="progress-fill" :style="{ width: g.total_progress + '%' }"></div>
                </div>
                <span class="progress-text">{{ g.total_progress }}%</span>
              </div>
              <div class="group-footer">
                <el-popconfirm
                  title="确定退选该课程组？"
                  confirm-button-text="退选"
                  cancel-button-text="取消"
                  @confirm.stop="handleUnenroll(g)"
                  @click.stop
                >
                  <template #reference>
                    <span class="unenroll-btn" @click.stop>
                      <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M2.5 6h7" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/><path d="M4 3l-2 3 2 3" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>
                      退选
                    </span>
                  </template>
                </el-popconfirm>
              </div>
            </div>
          </article>
        </div>
      </template>

      <!-- 无权限空状态 -->
      <div v-else-if="!loading" class="no-permission">
        <div class="lock-icon">
          <svg width="48" height="48" viewBox="0 0 48 48" fill="none"><rect x="14" y="22" width="20" height="16" rx="3" stroke="currentColor" stroke-width="2.4"/><path d="M18 22v-6a6 6 0 0112 0v6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><circle cx="24" cy="30" r="2.5" fill="currentColor" opacity="0.6"/><path d="M24 32v2" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
        </div>
        <h2 class="np-title">暂无权限</h2>
        <p class="np-desc">您还没有选课，请先到选课中心选择课程组</p>
        <el-button type="primary" size="large" @click="$router.push('/select-courses')">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:6px"><path d="M7 3v8M3 7h8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
          去选课
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getMyCourses, unenrollGroup } from '@/api/enrollments'
import type { MyCourseItem } from '@/api/enrollments'

const router = useRouter()
const loading = ref(false)
const courses = ref<MyCourseItem[]>([])

interface EnrolledGroup {
  id: string
  name: string
  course_count: number
  cover_image: string | null
  courses: MyCourseItem[]
  total_progress: number
  total_completed: number
}

const groups = computed<EnrolledGroup[]>(() => {
  const map = new Map<string, EnrolledGroup>()
  for (const c of courses.value) {
    const gId = c.course_group_id || c.id
    const gName = c.group_name || c.name
    if (!map.has(gId)) {
      map.set(gId, {
        id: gId,
        name: gName,
        course_count: 0,
        cover_image: null,
        courses: [],
        total_progress: 0,
        total_completed: 0,
      })
    }
    const group = map.get(gId)!
    group.courses.push(c)
    group.course_count++
    group.total_progress += c.progress_percent || 0
    if (c.is_completed) group.total_completed++
    // 优先使用课程组封面，再回退到课程封面
    if (!group.cover_image) {
      group.cover_image = c.group_cover_image || c.cover_image || null
    }
  }
  for (const [, g] of map) {
    g.total_progress = Math.round(g.total_progress / g.course_count)
  }
  return Array.from(map.values())
})

function goToGroup(g: EnrolledGroup) {
  if (g.courses.length === 1 && !g.courses[0].course_group_id) {
    // 无分组的课程：直接跳转到课程播放页
    router.push(`/course/${g.courses[0].id}`)
  } else {
    router.push(`/course-group/${g.id}`)
  }
}

async function handleUnenroll(g: EnrolledGroup) {
  try {
    await ElMessageBox.confirm(
      `确定退选「${g.name}」吗？退选后所有学习进度将被清除。`,
      '确认退选',
      { confirmButtonText: '退选', cancelButtonText: '取消', type: 'warning' }
    )
    await unenrollGroup(g.id)
    ElMessage.success(`已退选「${g.name}」`)
    await loadData()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.detail || '退选失败')
    }
  }
}

async function loadData() {
  loading.value = true
  try {
    courses.value = await getMyCourses()
  } catch { ElMessage.error('加载课程失败') }
  finally { loading.value = false }
}

onMounted(loadData)
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.page-desc { font-size: 13px; color: $text-secondary; margin-top: 2px; }

.groups-wrap { min-height: 300px; }

.group-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 18px;
}

.group-card {
  @include glass(0.68, 16px);
  border-radius: $border-radius-lg;
  overflow: hidden; cursor: pointer; @include tap-highlight;
  transition: border-color $duration-base $ease-spring, box-shadow $duration-base $ease-spring, transform $duration-base $ease-spring;
  &::after { content: ''; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.6); }
  &:hover {
    transform: translateY(-2px); box-shadow: $shadow-float;
  }
  &:active { transform: translateY(0); box-shadow: $shadow-xs; }
}

.group-cover {
  position: relative; height: 140px;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(180deg, rgba(201, 100, 66, 0.04) 0%, transparent 60%);
  overflow: hidden;

  .cover-img { position: absolute; top: 0; left: 0; width: 100%; height: 100%; object-fit: cover; }
}

.cover-placeholder {
  color: $text-placeholder; display: flex;
  align-items: center; justify-content: center;
  svg { display: block; }
}

.group-body { padding: 14px 16px 16px; }
.group-name { margin: 0 0 10px; font-size: 15px; font-weight: $font-weight-bold; color: $text-primary; line-height: 1.4; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.group-progress {
  display: flex; align-items: center; gap: 10px;
}

.group-footer {
  margin-top: 8px; display: flex; justify-content: flex-end;
}

.unenroll-btn {
  display: inline-flex; align-items: center; gap: 3px;
  font-size: 11.5px; color: $text-secondary;
  cursor: pointer; transition: color $duration-fast $ease-spring;
  &:hover { color: $danger-color; }
  svg { flex-shrink: 0; }
}

.progress-bar {
  flex: 1; height: 5px; background: rgba($text-primary, 0.08);
  border-radius: 3px; overflow: hidden;

  .progress-fill {
    height: 100%; border-radius: 3px;
    background: linear-gradient(90deg, $primary-color, lighten($primary-color, 10%));
    transition: width 0.4s ease;
  }
}

.progress-text {
  font-size: 12px; font-weight: $font-weight-bold;
  color: $text-secondary; flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}

// ── 无权限空状态 ──
.no-permission {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: 80px 20px; text-align: center;
}

.lock-icon {
  width: 72px; height: 72px;
  display: flex; align-items: center; justify-content: center;
  border-radius: 50%; margin-bottom: 20px;
  @include glass(0.7, 12px);
  color: $text-placeholder;
  svg { display: block; }
}

.np-title { margin: 0 0 8px; font-size: 18px; font-weight: $font-weight-bold; color: $text-primary; }
.np-desc { margin: 0 0 24px; font-size: 14px; color: $text-secondary; }

@media (max-width: 768px) {
  .group-grid { grid-template-columns: 1fr; }
}
</style>
