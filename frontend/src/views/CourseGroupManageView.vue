<template>
  <div class="manage-view">
    <div class="page-header">
      <div>
        <h1 class="page-title">课程组管理</h1>
        <p class="page-desc">管理你的课程分组</p>
      </div>
    </div>
    <div class="page-body">
      <CourseGroupManager />
    </div>
  </div>
</template>

<script setup lang="ts">
import CourseGroupManager from '@/components/course/CourseGroupManager.vue'
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.manage-view {
  width: 100%;
  max-width: 1400px;
  margin: 0 auto;
  padding: $spacing-xxl $spacing-xl;
}

.page-header {
  margin-bottom: $spacing-xl;

  .page-title {
    margin: 0 0 4px 0;
    font-family: $font-display;
    font-size: $font-size-xxl;
    font-weight: $font-weight-medium;
    color: $text-primary;
    letter-spacing: -0.01em;
    line-height: 1.2;
  }

  .page-desc {
    margin: 0;
    font-size: $font-size-base;
    color: $text-secondary;
    line-height: 1.5;
  }
}
</style>
