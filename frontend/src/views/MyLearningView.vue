<template>
  <div class="my-learning page-container">
    <ReviewStatsView />

    <section class="recent-learning-section">
      <div class="recent-heading">
        <div><span>RECENT</span><h2>最近学习</h2></div>
        <button @click="$router.push('/courses')">浏览全部课程</button>
      </div>
      <div v-if="recentCourses.length === 0" class="empty-tip">还没有学习记录，快去看看吧</div>
      <div v-else class="course-list">
        <button v-for="c in recentCourses" :key="c.id" class="rc-item" :style="{ '--progress': (c.progress_percent || 0) + '%' }" @click="$router.push(`/course/${c.course_id}`)">
          <div class="rc-cover-wrap">
            <img v-if="c.chapter_thumb_url || c.cover_image" :src="(c.chapter_thumb_url || c.cover_image) || undefined" alt="" class="rc-cover" />
            <div v-else class="rc-cover-fallback">
              <svg width="20" height="20" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="6" stroke="currentColor" stroke-width="1.3"/><path d="M7 5.5v5l4-2.5-4-2.5z" fill="currentColor"/></svg>
            </div>
          </div>
          <div class="rc-body">
            <div class="rc-chapter">{{ c.chapter_name || c.group_name || '课程' }}</div>
            <div class="rc-row-top">
              <div class="rc-name">{{ c.course_name || '课程' }}</div>
              <span v-if="c.is_completed" class="rc-badge">已完成</span>
            </div>
            <div class="rc-pct">{{ c.progress_percent || 0 }}%</div>
          </div>
        </button>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getLearningProgress } from '@/api/courses'
import ReviewStatsView from '@/views/ReviewStatsView.vue'

const recentCourses = ref<any[]>([])

async function loadData() {
  try {
    const res: any = await getLearningProgress()
    const data = res?.data
    if (data) {
      recentCourses.value = data.recent_courses || []
    }
  } catch {}
}

onMounted(loadData)
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.my-learning { max-width: 1228px; }
.my-learning :deep(.analytics-page) {
  max-width: none;
  padding: 0 0 28px;
}
.recent-learning-section {
  padding: 24px;
  border: 1px solid #e4ded3;
  border-radius: 20px;
  background: rgba(255, 255, 255, .76);
}
.recent-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 16px;
}
.recent-heading span { color: #a75d3e; font: 600 10px ui-monospace, monospace; letter-spacing: .16em; }
.recent-heading h2 { margin: 4px 0 0; font: 500 22px Georgia, 'Songti SC', serif; }
.recent-heading button {
  padding: 7px 11px;
  border: 1px solid #ded8cc;
  border-radius: 9px;
  color: #716d65;
  background: #fff;
  cursor: pointer;
}

.stats-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 28px; }

.stat-card {
  padding: 20px 24px; @include glass(0.72, 16px); border-radius: $border-radius-lg;
  text-align: center; transition: box-shadow $duration-base $ease-spring, transform $duration-base $ease-spring;
  &:hover { box-shadow: $ring-warm; transform: translateY(-1px); }
}
.stat-value { font-size: 28px; font-weight: $font-weight-heavy; color: $primary-color; line-height: 1.1; font-variant-numeric: tabular-nums;
  &.accent { color: $primary-color; }
}
.stat-label { font-size: 12px; color: $text-secondary; margin-top: 4px; }

.section-title { font-family: $font-display; font-size: $font-size-xl; font-weight: $font-weight-medium; margin: 0 0 14px; color: $text-primary; letter-spacing: -0.01em; }

.course-list { display: flex; flex-direction: column; gap: 10px; overflow-x: hidden; }

.rc-item {
  display: grid; grid-template-columns: clamp(104px, 18vw, 140px) minmax(0, 1fr);
  align-items: stretch; min-height: 88px; gap: 0;
  border-radius: $border-radius-base; overflow: hidden;
  position: relative;
  background: transparent;
  cursor: pointer; @include tap-highlight;
  transition: transform $duration-base $ease-spring, box-shadow $duration-base $ease-spring;
  width: 100%; text-align: left; border: none; font-family: inherit;
  &:hover { transform: translateY(-1px); box-shadow: $shadow-float; .rc-chapter { color: $primary-color; } }
}

.rc-item::before {
  content: '';
  position: absolute; inset: 0;
  width: var(--progress, 0%);
  background: rgba(201, 100, 66, 0.1);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-radius: inherit;
  transition: width 0.5s ease;
  pointer-events: none;
}

.rc-cover-wrap { width: 100%; min-width: 0; overflow: hidden; display: flex; position: relative; z-index: 1; }
.rc-cover { width: 100%; height: 100%; object-fit: cover; display: block; }
.rc-cover-fallback {
  width: 100%; min-height: 80px;
  display: flex; align-items: center; justify-content: center;
  background: $bg-muted; color: $text-placeholder;
}

.rc-body {
  min-width: 0; display: flex; flex-direction: column;
  justify-content: center; padding: 10px 14px 10px 14px; gap: 2px;
  position: relative; z-index: 1;
}
.rc-row-top { display: flex; align-items: center; min-width: 0; gap: 8px; }
.rc-name { font-size: 12px; font-weight: $font-weight-medium; color: $text-secondary; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; min-width: 0; }
.rc-badge { font-size: 11px; color: $success-color; background: rgba($success-color, 0.1); padding: 1px 8px; border-radius: $border-radius-pill; flex-shrink: 0; }
.rc-chapter { font-size: 14px; font-weight: $font-weight-bold; color: $text-primary; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rc-pct { font-size: 11px; color: $text-secondary; margin-top: 1px; position: relative; z-index: 1; }
.empty-tip { text-align: center; color: $text-secondary; padding: 48px 0; font-size: 14px; }

.focus-weekly { display: flex; align-items: flex-end; gap: 8px; padding: 16px 8px; background: $bg-card; border-radius: $border-radius-lg; min-height: 140px; }
.fw-day { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 6px; }
.fw-bar-wrap { flex: 1; width: 100%; display: flex; align-items: flex-end; justify-content: center; min-height: 60px; }
.fw-bar { width: 28px; border-radius: 6px 6px 0 0; background: $bg-muted; transition: height 0.4s ease; min-height: 4px;
  &.active { background: linear-gradient(180deg, #c96442 0%, #a84a2e 100%); }
}
.fw-label { font-size: 11px; color: $text-secondary; font-weight: 500; }
.fw-time { font-size: 10px; color: $text-placeholder; }

@media (max-width: 768px) {
  .recent-learning-section { padding: 18px 14px; }
  .recent-heading { align-items: center; gap: 12px; }
  .recent-heading > div { min-width: 0; }
  .recent-heading button { flex-shrink: 0; }
  .rc-item { grid-template-columns: 96px minmax(0, 1fr); min-height: 78px; }
  .rc-body { padding: 9px 11px; }
  .rc-chapter { font-size: 13px; }
  .rc-badge { padding-inline: 6px; }
}

@media (max-width: 420px) {
  .rc-item { grid-template-columns: 78px minmax(0, 1fr); }
  .rc-body { padding-inline: 10px; }
  .rc-row-top { gap: 5px; }
  .rc-badge { font-size: 10px; }
}
</style>
