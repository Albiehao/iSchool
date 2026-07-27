<template>
  <div class="home-view page-container">
    <section class="hero-panel">
      <div class="hero-copy">
        <p class="hero-kicker">学习概览</p>
        <h1 class="hero-title">今天的任务，清清楚楚地完成</h1>
        <p class="hero-desc">
          已选课程共有 {{ stats.selectedVideoCount }} 节视频课，
          累计背诵 {{ stats.vocabTotal }} 个单词，总学习 {{ formatMinutes(stats.totalMinutes) }}。
        </p>
        <div class="hero-actions">
          <button class="hero-btn hero-btn-primary" @click="goToMyLearning">继续学习</button>
          <button class="hero-btn hero-btn-secondary" @click="goToCourses">浏览课程</button>
          <button class="hero-btn hero-btn-ghost" @click="goToScan">扫描更新</button>
        </div>
      </div>
      <div class="hero-aside">
        <div class="hero-stat">
          <span class="hero-stat-label">今日任务完成率</span>
          <strong>{{ stats.todayTaskCompletionRate }}%</strong>
          <span class="hero-stat-meta">今日已完成 {{ stats.todayCompletedTasks }} / {{ stats.todayTasks }} 项任务</span>
        </div>
        <div class="hero-mini-grid">
          <div class="hero-mini-card">
            <span>今日任务</span>
            <strong>{{ stats.todayTasks }} 项</strong>
          </div>
          <div class="hero-mini-card">
            <span>今日已完成</span>
            <strong>{{ stats.todayCompletedTasks }} 项</strong>
          </div>
        </div>
      </div>
    </section>
    <!-- 统计卡片行 -->
    <section class="stats-row">
      <div class="stat-card">
        <div class="stat-icon-wrap total"><svg width="18" height="18" viewBox="0 0 18 18" fill="none"><path d="M3 3h12v12H3V3z" stroke="currentColor" stroke-width="1.4"/><path d="M6 6h6M6 9h6M6 12h4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg></div>
        <div class="stat-body"><div class="stat-value">{{ stats.selectedVideoCount }}</div><div class="stat-label">已选视频课</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon-wrap learning"><svg width="18" height="18" viewBox="0 0 18 18" fill="none"><circle cx="9" cy="9" r="6" stroke="currentColor" stroke-width="1.4"/><path d="M9 6v3l2 2" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg></div>
        <div class="stat-body"><div class="stat-value">{{ stats.todayTasks }}</div><div class="stat-label">今日任务</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon-wrap done"><svg width="18" height="18" viewBox="0 0 18 18" fill="none"><circle cx="9" cy="9" r="6" stroke="currentColor" stroke-width="1.4"/><path d="M6.5 9l2 2 3-3.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
        <div class="stat-body"><div class="stat-value">{{ stats.todayCompletedTasks }}</div><div class="stat-label">今日已完成</div></div>
      </div>
      <button class="stat-card stat-card-link" type="button" @click="$router.push('/vocab-study')">
        <div class="stat-icon-wrap rate">
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none"><path d="M9 2v14M2 9h14" stroke="currentColor" stroke-width="1.2"/><path d="M4 14l10-10" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg>
        </div>
        <div class="stat-body">
          <div class="stat-value">{{ stats.vocabTotal }}</div>
          <div class="stat-label">单词背诵总数</div>
        </div>
        <span class="stat-link-arrow">›</span>
      </button>
      <div class="stat-card stat-card-focus">
        <div class="stat-icon-wrap total">
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none"><circle cx="9" cy="9" r="6" stroke="currentColor" stroke-width="1.4"/><path d="M9 5v4l3 1.5" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
        </div>
        <div class="stat-body">
          <div class="stat-label" style="font-size:13px;margin-bottom:2px">总学习时长</div>
          <div style="font-size:20px;font-weight:700;color:var(--text-primary, #1d1d1f);line-height:1.3">{{ formatMinutes(stats.totalMinutes) }}</div>
        </div>
      </div>
    </section>

    <!-- 学习活跃度热力图 -->
    <section class="heatmap-section">
      <div class="section-header">
        <h2 class="section-title">学习活跃度</h2>
        <span class="heatmap-stats">{{ stats.studyDays }} 天学习 · 连续 {{ stats.streak }} 天</span>
      </div>
      <div class="admin-card heatmap-card">
        <template v-if="hasHeatmapData">
          <div class="heatmap-wrapper">
            <div class="heatmap-months">
              <span v-for="(label, i) in monthLabels" :key="i" class="month-label" :style="{ left: label.left + 'px' }">{{ label.text }}</span>
            </div>
            <div class="heatmap-body">
              <div class="heatmap-days"><span class="day-label" v-for="d in ['一','三','五']" :key="d">{{ d }}</span></div>
              <div class="heatmap-grid">
                <div v-for="cell in heatmapCells" :key="cell.date" class="heatmap-cell-wrap">
                  <div class="heatmap-cell" :class="'level-' + cell.level" />
                  <div class="heatmap-tooltip">{{ cell.date }}<br /><strong>{{ cell.minutes }} 分钟</strong></div>
                </div>
              </div>
            </div>
            <div class="heatmap-footer">
              <span class="legend-label">少</span><span class="legend-cell level-0" /><span class="legend-cell level-1" /><span class="legend-cell level-2" /><span class="legend-cell level-3" /><span class="legend-cell level-4" /><span class="legend-label">多</span>
            </div>
          </div>
        </template>
        <div v-else class="heatmap-empty">
          <svg width="36" height="36" viewBox="0 0 36 36" fill="none"><rect x="4" y="4" width="28" height="28" rx="4" stroke="currentColor" stroke-width="1.5"/><path d="M12 18l4 4 8-8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
          <p>暂无学习数据，快去观看课程吧！</p>
        </div>
      </div>
    </section>

    <!-- 图表区域：学科比例 + 学习趋势 -->
    <section v-if="hasChartData" class="charts-section">
      <div class="charts-grid">
        <!-- 学科比例 -->
        <div class="chart-card">
          <h2 class="section-title">当日学习时长分布</h2>
          <div class="chart-body">
            <div v-if="subjectStats.length > 0" ref="pieChartRef" class="chart-canvas"></div>
            <div v-else class="chart-empty">暂无今日学习数据</div>
          </div>
        </div>
        <!-- 每日学习趋势 -->
        <div class="chart-card">
          <h2 class="section-title">每日学习时长趋势</h2>
          <div class="chart-body">
            <div v-if="dailyTrend.length > 0" ref="lineChartRef" class="chart-canvas"></div>
            <div v-else class="chart-empty">暂无学习记录</div>
          </div>
        </div>
      </div>
    </section>

    <!-- 快捷操作 -->
    <section class="quick-actions">
      <h2 class="section-title">快捷操作</h2>
      <div class="action-grid">
        <button class="action-card" @click="goToCourses">
          <span class="action-icon browse"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M2 3h12v10H2V3z" stroke="currentColor" stroke-width="1.4"/><path d="M5 5.5h6M5 8h6M5 10.5h4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg></span>
          <span class="action-text"><span class="action-label">全部课程</span><span class="action-desc">浏览所有课程组</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="goToMyLearning">
          <span class="action-icon learning-icon"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M8 2l6 3.5v5L8 14l-6-3.5v-5L8 2z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M8 8l6-2.5M8 8L2 5.5M8 8v6" stroke="currentColor" stroke-width="1.3"/></svg></span>
          <span class="action-text"><span class="action-label">学习中心</span><span class="action-desc">查看学习记录和进度</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="goToScan">
          <span class="action-icon scan"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M2 8h12M5 3H3v2M11 3h2v2M5 13H3v-2M11 13h2v-2" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><circle cx="8" cy="8" r="2.5" stroke="currentColor" stroke-width="1.3"/></svg></span>
          <span class="action-text"><span class="action-label">扫描课程</span><span class="action-desc">更新课程列表</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="$router.push('/profile')">
          <span class="action-icon manage"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="5.5" r="2.5" stroke="currentColor" stroke-width="1.4"/><path d="M2 14c0-3.3 2.7-6 6-6s6 2.7 6 6" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg></span>
          <span class="action-text"><span class="action-label">个人中心</span><span class="action-desc">学习统计和账户设置</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="$router.push('/tasks')">
          <span class="action-icon plan"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><rect x="2" y="2" width="12" height="12" rx="2" stroke="currentColor" stroke-width="1.4"/><path d="M5 5h6M5 8h6M5 11h4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg></span>
          <span class="action-text"><span class="action-label">每日计划</span><span class="action-desc">管理每日学习任务</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="$router.push('/schedules')">
          <span class="action-icon clock"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="6" stroke="currentColor" stroke-width="1.4"/><path d="M8 5v3.5l2.5 1.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg></span>
          <span class="action-text"><span class="action-label">作息表</span><span class="action-desc">管理每日作息安排</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="$router.push('/textbooks')">
          <span class="action-icon book"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M3 3h10v10H3V3z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M6 3v5l2-1.5L10 8V3" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg></span>
          <span class="action-text"><span class="action-label">书本</span><span class="action-desc">管理教材和参考书</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="$router.push('/vocab-study')">
          <span class="action-icon vocab"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M3 2.5h8a2 2 0 0 1 2 2V13H5a2 2 0 0 1-2-2V2.5z" stroke="currentColor" stroke-width="1.3"/><path d="M5.5 5.5h5M5.5 8h4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg></span>
          <span class="action-text"><span class="action-label">单词记录</span><span class="action-desc">记录每日新学与复习单词</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="$router.push('/plans')">
          <span class="action-icon target"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="5.5" stroke="currentColor" stroke-width="1.4"/><circle cx="8" cy="8" r="2.5" stroke="currentColor" stroke-width="1.3"/><circle cx="8" cy="8" r="0.8" fill="currentColor"/></svg></span>
          <span class="action-text"><span class="action-label">长期规划</span><span class="action-desc">甘特图规划学习里程碑</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="$router.push('/sprints')">
          <span class="action-icon sprint"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M3 13l4-7 2 2 4-5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="12.5" cy="4.5" r="1.5" stroke="currentColor" stroke-width="1.3"/></svg></span>
          <span class="action-text"><span class="action-label">考前冲刺</span><span class="action-desc">冲刺阶段重点突破</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
      </div>
    </section>

    <!-- 继续学习 -->
    <section v-if="recentCourses.length > 0" class="recent-learning">
      <div class="section-header">
        <h2 class="section-title">学习历史</h2>
        <button class="section-more" @click="goToMyLearning">查看全部 <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M4.5 2.5l3.5 3.5-3.5 3.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      </div>
      <div class="recent-course-list">
        <button v-for="c in displayedCourses" :key="c.id" class="rc-item" :style="{ '--progress': (c.progress_percent || 0) + '%' }" @click="$router.push(`/course/${c.course_id}`)">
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


    <!-- 最近观看课程组 -->
    <section v-if="recentCourseGroups.length > 0" class="recent-section">
      <div class="section-header">
        <h2 class="section-title">最近观看课程组</h2>
        <button class="section-more" @click="goToCourses">全部课程 <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M4.5 2.5l3.5 3.5-3.5 3.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      </div>
      <div class="recent-grid">
        <article v-for="(group, idx) in recentCourseGroups" :key="group.id" class="recent-card" :style="{ animationDelay: (idx * 40) + 'ms' }" @click="goToGroup(group.id)">
          <div class="recent-cover">
            <img v-if="group.cover_image" :src="group.cover_image" :alt="group.name" class="recent-cover-img" />
            <template v-else>
              <svg width="22" height="22" viewBox="0 0 22 22" fill="none"><path d="M3 5h7l2 2h7v10H3V5z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>
            </template>
            <div class="recent-count">{{ group.progress_percent || 0 }}%</div>
          </div>
          <h3 class="recent-name">{{ group.name }}</h3>
          <div v-if="group.chapter_name" class="recent-sub">上次观看：{{ group.chapter_name }}</div>
          <div class="recent-progress-bar"><div class="recent-progress-fill" :style="{ width: (group.progress_percent || 0) + '%' }"></div></div>
        </article>
      </div>
    </section>

    <!-- 课程组 -->
    <section v-if="groups.length > 0" class="recent-section">
      <div class="section-header">
        <h2 class="section-title">课程组</h2>
        <button class="section-more" @click="goToCourses">全部 {{ total }} 个 <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M4.5 2.5l3.5 3.5-3.5 3.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      </div>
      <div class="recent-grid">
        <article v-for="(group, idx) in recentGroups" :key="group.id" class="recent-card" :style="{ animationDelay: (idx * 40) + 'ms' }" @click="goToGroup(group.id)">
          <div class="recent-cover">
            <img v-if="group.cover_image" :src="group.cover_image" :alt="group.name" class="recent-cover-img" />
            <template v-else>
              <svg width="22" height="22" viewBox="0 0 22 22" fill="none"><path d="M3 5h7l2 2h7v10H3V5z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg>
            </template>
            <div class="recent-count">{{ group.course_count }} 课时</div>
          </div>
          <h3 class="recent-name">{{ group.name }}</h3>
        </article>
      </div>
    </section>

    <!-- 管理员模块 -->
    <section v-if="isAdmin" class="quick-actions">
      <h2 class="section-title">管理模块</h2>
      <div class="action-grid">
        <button class="action-card" @click="$router.push('/sources')">
          <span class="action-icon admin-storage"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M2 5h12v8H2V5z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M2 5V3h12v2" stroke="currentColor" stroke-width="1.4"/><circle cx="8" cy="9" r="1.5" stroke="currentColor" stroke-width="1.3"/></svg></span>
          <span class="action-text"><span class="action-label">课程源</span><span class="action-desc">管理插件/AList/本地存储源</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="$router.push('/users')">
          <span class="action-icon admin-users"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="6" cy="5" r="2.5" stroke="currentColor" stroke-width="1.4"/><path d="M1 14c0-2.8 2.2-5 5-5s5 2.2 5 5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M10.5 3.5a2.5 2.5 0 010 4" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/><path d="M13 14c0-2-1-3.8-2.5-4.8" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg></span>
          <span class="action-text"><span class="action-label">用户管理</span><span class="action-desc">管理用户账户和权限</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        <button class="action-card" @click="$router.push('/settings')">
          <span class="action-icon admin-settings"><svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="2.5" stroke="currentColor" stroke-width="1.4"/><path d="M8 1v2M8 13v2M15 8h-2M3 8H1M13.5 2.5l-1.4 1.4M3.9 12.1l-1.4 1.4M13.5 13.5l-1.4-1.4M3.9 3.9L2.5 2.5" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg></span>
          <span class="action-text"><span class="action-label">系统设置</span><span class="action-desc">配置系统参数和扫描</span></span>
          <svg class="action-arrow" width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M5 3l4 4-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
      </div>
    </section>

    <FolderBrowser v-model="showFolderBrowser" @select="handleFolderSelect" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/index'
import { getCourseGroups, createCourseGroup, scanCourseGroup } from '@/api/courseGroups'
import { getLearningStats, getLearningProgress, getSubjectStats } from '@/api/courses'
import { getRecentCourseGroups } from '@/api/enrollments'
import { useAuthStore } from '@/stores/auth'
import * as echarts from 'echarts/core'
import { LineChart, PieChart } from 'echarts/charts'
import {
  GridComponent,
  MarkLineComponent,
  TooltipComponent,
} from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { ECharts } from 'echarts/core'
import type { CourseGroup, RecentCourse } from '@/types'
import type { RecentGroupItem } from '@/api/enrollments'
import FolderBrowser from '@/components/common/FolderBrowser.vue'

echarts.use([
  CanvasRenderer,
  GridComponent,
  LineChart,
  MarkLineComponent,
  PieChart,
  TooltipComponent,
])

const router = useRouter()
const auth = useAuthStore()
const isAdmin = computed(() => auth.isAdmin)
const groups = ref<CourseGroup[]>([])
const total = ref(0)
const recentCourses = ref<RecentCourse[]>([])
const showFolderBrowser = ref(false)

const stats = ref({
  totalCourses: 0,
  completed: 0,
  inProgress: 0,
  completionRate: 0,
  studyDays: 0,
  streak: 0,
  totalMinutes: 0,
  todayTasks: 0,
  todayCompletedTasks: 0,
  todayTaskCompletionRate: 0,
  selectedVideoCount: 0,
  vocabTotal: 0,
})

function formatMinutes(minutes: number): string {
  const safeMinutes = Math.max(0, Math.round(minutes || 0))
  const hours = Math.floor(safeMinutes / 60)
  const rest = safeMinutes % 60
  if (!hours) return `${rest} 分钟`
  return `${hours} 小时${rest ? ` ${rest} 分钟` : ''}`
}

// 图表数据
const subjectStats = ref<{ name: string; count: number; percentage: number }[]>([])
const dailyTrend = ref<{ date: string; label: string; weekday: string; minutes: number; focus_minutes: number }[]>([])
const pieChartRef = ref<HTMLElement | null>(null)
const lineChartRef = ref<HTMLElement | null>(null)
let pieChartInstance: ECharts | null = null
let lineChartInstance: ECharts | null = null

const hasChartData = computed(() => subjectStats.value.length > 0 || dailyTrend.value.length > 0)
const heatmapData = ref<Record<string, number>>({})
const recentGroups = computed(() => groups.value.slice(0, 6))
const displayedCourses = computed(() => recentCourses.value.slice(0, 5))
const recentCourseGroups = ref<RecentGroupItem[]>([])

interface HeatmapCell { date: string; minutes: number; level: number }

const monthLabels = computed(() => {
  const labels: { text: string; left: number }[] = []
  const now = new Date(); const monday53 = new Date(now)
  monday53.setDate(monday53.getDate() - 364)
  const dayOfWeek = monday53.getDay() || 7; monday53.setDate(monday53.getDate() - (dayOfWeek - 1))
  for (let i = 0; i < 53; i++) {
    const d = new Date(monday53); d.setDate(d.getDate() + i * 7 + 3)
    const month = d.getMonth()
    if (i === 0 || d.getDate() <= 7) {
      const prev = new Date(monday53); prev.setDate(prev.getDate() + (i - 1) * 7 + 3)
      if (i === 0 || month !== prev.getMonth()) labels.push({ text: `${month + 1}月`, left: i * 16 + 2 })
    }
  }
  return labels
})

const heatmapCells = computed(() => {
  const cells: HeatmapCell[] = []
  const now = new Date(); const monday53 = new Date(now)
  monday53.setDate(monday53.getDate() - 364)
  const dayOfWeek = monday53.getDay() || 7; monday53.setDate(monday53.getDate() - (dayOfWeek - 1))
  const end = new Date(now); let cursor = new Date(monday53)

  // 第一遍：收集所有有学习活动的分钟数
  const values: number[] = []
  const temp: { ds: string; m: number }[] = []
  while (cursor <= end) {
    const ds = formatDate(cursor)
    const m = heatmapData.value[ds] || 0
    temp.push({ ds, m })
    if (m > 0) values.push(m)
    cursor.setDate(cursor.getDate() + 1)
  }

  // 按分位数动态计算色阶阈值（基于实际学习天数）
  values.sort((a, b) => a - b)
  const len = values.length
  const q1 = len > 0 ? values[Math.max(0, Math.floor(len * 0.25))] : 1
  const q2 = len > 0 ? values[Math.max(0, Math.floor(len * 0.50))] : 1
  const q3 = len > 0 ? values[Math.max(0, Math.floor(len * 0.75))] : 1

  for (const { ds, m } of temp) {
    let level = 0
    if (m > 0) {
      if (m <= q1) level = 1
      else if (m <= q2) level = 2
      else if (m <= q3) level = 3
      else level = 4
    }
    cells.push({ date: ds, minutes: m, level })
  }
  return cells
})

const hasHeatmapData = computed(() => heatmapCells.value.some(c => c.minutes > 0))

function formatDate(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

const PIE_COLORS = ['#c96442', '#e8a87c', '#f5d6c6', '#d4946a', '#b86b50', '#e0bfa8']

function initCharts() {
  nextTick(() => {
    if (pieChartRef.value) {
      pieChartInstance?.dispose()
      pieChartInstance = echarts.init(pieChartRef.value)
      const total = subjectStats.value.reduce((s, i) => s + i.count, 0)
      pieChartInstance.setOption({
        tooltip: { trigger: 'item', formatter: '{b}: {c} 分钟 ({d}%)' },
        color: PIE_COLORS,
        series: [{
          type: 'pie',
          radius: ['40%', '65%'],
          avoidLabelOverlap: true,
          itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
          label: { show: true, formatter: '{b}\n{d}%', fontSize: 11 },
          emphasis: { label: { show: true, fontSize: 13, fontWeight: 'bold' } },
          data: subjectStats.value.map(i => ({ name: i.name, value: i.count })),
        }],
      })
    }
    if (lineChartRef.value) {
        lineChartInstance?.dispose()
        lineChartInstance = echarts.init(lineChartRef.value)
        const labels = dailyTrend.value.map(i => i.label)
        const weekdays = dailyTrend.value.map(i => `周${i.weekday}`)
        const watchData = dailyTrend.value.map(i => i.minutes)
        const focusData = dailyTrend.value.map(i => i.focus_minutes)
        const todayIdx = labels.length - 1
        const markLineData = todayIdx >= 0 ? [{ xAxis: labels[todayIdx] }] : []
        lineChartInstance.setOption({
          tooltip: { trigger: 'axis', formatter: (params: any) => {
            const idx = params[0].dataIndex
            const item = dailyTrend.value[idx]
            const watch = params.find((p: any) => p.seriesName === '课程观看时长')
            const focus = params.find((p: any) => p.seriesName === '课程专注时长')
            return `${item.date} 周${item.weekday}<br/>
课程观看: ${watch?.value || 0} 分钟<br/>
课程专注: ${focus?.value || 0} 分钟`
          }},
          legend: {
            data: ['课程观看时长', '课程专注时长'],
            bottom: 0,
            icon: 'circle',
            itemWidth: 8,
            itemHeight: 8,
            textStyle: { fontSize: 11 },
          },
          grid: { left: '3%', right: '4%', bottom: '18%', top: '6%', containLabel: true },
          xAxis: { type: 'category', data: labels, axisLabel: { fontSize: 10, rotate: 0 },
            axisLine: { show: false }, axisTick: { show: false } },
          yAxis: { type: 'value', name: '分钟', nameTextStyle: { fontSize: 10 } },
          series: [{
            name: '课程观看时长',
            type: 'line',
            smooth: true,
            showSymbol: true,
            symbolSize: 6,
            lineStyle: { width: 2, color: '#c96442' },
            areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(201,100,66,0.3)' },
              { offset: 1, color: 'rgba(201,100,66,0.02)' },
            ]) },
            data: watchData,
            markLine: {
              silent: true,
              symbol: 'none',
              lineStyle: { type: 'dashed', color: '#999' },
              label: { show: false },
              data: markLineData,
            },
          }, {
            name: '课程专注时长',
            type: 'line',
            smooth: true,
            showSymbol: true,
            symbolSize: 6,
            lineStyle: { width: 2, color: '#4d7b63' },
            areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(77,123,99,0.25)' },
              { offset: 1, color: 'rgba(77,123,99,0.02)' },
            ]) },
            data: focusData,
          }],
        })
      }
  })
}

async function loadGroups() {
  try {
    const result = await getCourseGroups({ page: 1, page_size: 100 })
    groups.value = result.items; total.value = result.total
  } catch {}
}

async function loadLearningData() {
  try {
    const progressRes: any = await getLearningProgress()
    const pd = progressRes?.data
    if (pd) {
      stats.value.totalCourses = pd.total_count || 0
      stats.value.completed = pd.completed_count || 0; stats.value.inProgress = pd.in_progress_count || 0
      stats.value.completionRate = pd.completion_rate || 0
      recentCourses.value = pd.recent_courses || []
    }
    const statsRes: any = await getLearningStats()
    const sd = statsRes?.data
    if (sd) {
      stats.value.totalMinutes = sd.total_minutes || 0; stats.value.studyDays = sd.active_days || 0
      stats.value.streak = sd.streak || 0; heatmapData.value = sd.heatmap || {}
      stats.value.todayTasks = sd.today_tasks || 0
      stats.value.todayCompletedTasks = sd.today_completed_tasks || 0
      stats.value.todayTaskCompletionRate = sd.today_task_completion_rate || 0
      stats.value.selectedVideoCount = sd.selected_video_count || 0
      stats.value.vocabTotal = sd.vocab_total || 0
    }
  } catch {}
  // 加载最近观看课程组
  try {
    recentCourseGroups.value = await getRecentCourseGroups()
  } catch {}
  // 加载图表数据
  try {
    const subRes = await getSubjectStats()
    if (subRes?.data?.items) subjectStats.value = subRes.data.items
  } catch {}
  try {
    const res: any = await api.get('/courses/daily-trend')
    if (res?.data) dailyTrend.value = res.data
  } catch {}
}

function handleFolderSelect(folderPath: string) {
  if (!folderPath) return
  ElMessage.info('正在后台扫描文件夹...')
  const parts = folderPath.replace(/\\/g, '/').split('/').filter(Boolean)
  const groupName = parts[parts.length - 1] || '未命名课程'
  createCourseGroup({ name: groupName, description: folderPath, folder_path: folderPath })
    .then(group => scanCourseGroup(group.id))
    .then(result => {
      ElMessage.success(`扫描任务已提交：${result?.data?.message || '课程组扫描已加入队列'}`)
      loadGroups()
    })
    .catch(() => ElMessage.error('扫描失败'))
}

const goToGroup = (groupId: string) => router.push(`/course-group/${groupId}`)
const goToScan = () => router.push('/scan')
const goToCourses = () => router.push('/courses')
const goToMyLearning = () => router.push('/my')

onMounted(() => { loadGroups(); loadLearningData() })

// 数据变化后初始化图表
watch([dailyTrend, subjectStats], ([d, s]) => {
  if (d.length > 0 || s.length > 0) {
    nextTick(initCharts)
  }
})

onBeforeUnmount(() => {
  pieChartInstance?.dispose()
  lineChartInstance?.dispose()
  pieChartInstance = null
  lineChartInstance = null
})
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

// ─── 统计行 ──────────────────────────────────────────────
.hero-panel {
  position: relative;
  overflow: hidden;
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(280px, 0.9fr);
  gap: 20px;
  padding: 24px 26px;
  margin-bottom: 22px;
  border-radius: 24px;
  border: 1px solid rgba(255, 255, 255, 0.6);
  background:
    radial-gradient(620px 240px at 12% 10%, rgba(201, 100, 66, 0.12), transparent 52%),
    radial-gradient(420px 220px at 88% 0%, rgba(201, 100, 66, 0.08), transparent 50%),
    linear-gradient(135deg, rgba(255, 255, 255, 0.82), rgba(250, 249, 245, 0.72));
  box-shadow: $shadow-float;
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);

  &::before {
    content: '';
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(135deg, rgba(255, 255, 255, 0.28), transparent 38%),
      radial-gradient(circle at top left, rgba(255, 255, 255, 0.4), transparent 36%);
    pointer-events: none;
  }
}

.hero-copy,
.hero-aside {
  position: relative;
  z-index: 1;
}

.hero-kicker {
  margin: 0 0 10px;
  font-size: 12px;
  font-weight: $font-weight-bold;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: $primary-color;
}

.hero-title {
  margin: 0;
  font-family: $font-display;
  font-size: clamp(28px, 3vw, 40px);
  font-weight: $font-weight-medium;
  line-height: 1.12;
  letter-spacing: -0.03em;
  color: $text-primary;
  max-width: 13ch;
}

.hero-desc {
  margin: 14px 0 0;
  font-size: 14px;
  line-height: 1.8;
  color: $text-secondary;
  max-width: 56ch;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 18px;
}

.hero-btn {
  appearance: none;
  border: 1px solid transparent;
  border-radius: $border-radius-pill;
  padding: 10px 16px;
  font-size: 13px;
  font-weight: $font-weight-medium;
  cursor: pointer;
  font-family: inherit;
  transition:
    transform $duration-base $ease-spring,
    box-shadow $duration-base $ease-spring,
    background-color $duration-base $ease-spring,
    border-color $duration-base $ease-spring;
  @include tap-highlight;

  &:hover {
    transform: translateY(-1px);
  }
}

.hero-btn-primary {
  color: #fff;
  background: $brand-gradient;
  box-shadow: 0 8px 24px rgba(201, 100, 66, 0.18);
}

.hero-btn-secondary {
  color: $text-primary;
  background: rgba(255, 255, 255, 0.72);
  border-color: rgba(255, 255, 255, 0.8);
}

.hero-btn-ghost {
  color: $text-secondary;
  background: rgba(255, 255, 255, 0.42);
  border-color: rgba(255, 255, 255, 0.5);
}

.hero-aside {
  display: grid;
  gap: 12px;
}

.hero-stat {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 140px;
  padding: 18px 18px 16px;
  border-radius: 22px;
  border: 1px solid rgba(255, 255, 255, 0.55);
  background: rgba(255, 255, 255, 0.68);
  box-shadow: $shadow-xs;

  strong {
    font-family: $font-display;
    font-size: clamp(28px, 3vw, 38px);
    line-height: 1;
    letter-spacing: -0.03em;
    color: $text-primary;
  }
}

.hero-stat-label {
  font-size: 12px;
  font-weight: $font-weight-bold;
  color: $text-secondary;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.hero-stat-meta {
  margin-top: 8px;
  font-size: 12px;
  color: $text-secondary;
  line-height: 1.6;
}

.hero-mini-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.hero-mini-card {
  padding: 14px 16px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.55);
  border: 1px solid rgba(255, 255, 255, 0.5);
  box-shadow: $shadow-xs;

  span {
    display: block;
    margin-bottom: 8px;
    font-size: 11px;
    color: $text-secondary;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }

  strong {
    display: block;
    font-size: 15px;
    font-weight: $font-weight-bold;
    color: $text-primary;
    line-height: 1.2;
  }
}

.stats-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; margin-bottom: 28px; }

.stat-card {
  padding: 18px 20px;
  @include glass(0.72, 16px);
  border-radius: $border-radius-lg;
  display: flex; align-items: center; gap: 14px;
  min-height: 90px;
  border: 1px solid rgba(255, 255, 255, 0.55);
  transition: box-shadow $duration-base $ease-spring, transform $duration-base $ease-spring;
  &:hover { box-shadow: $ring-warm; transform: translateY(-1px); }
}
.stat-card-link {
  width: 100%;
  border: 1px solid rgba(255, 255, 255, 0.55);
  color: inherit;
  cursor: pointer;
  font: inherit;
  text-align: left;
}
.stat-link-arrow {
  color: $text-placeholder;
  font-size: 22px;
  transition: transform $duration-base $ease-spring, color $duration-base $ease-spring;
}
.stat-card-link:hover .stat-link-arrow { color: $primary-color; transform: translateX(2px); }

.stat-card-focus {
  align-items: flex-start;
  background:
    linear-gradient(135deg, rgba(201, 100, 66, 0.08), rgba(255, 255, 255, 0.72)),
    rgba(255, 255, 255, 0.72);
}

.stat-icon-wrap {
  width: 40px; height: 40px; border-radius: $border-radius-base;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  &.total { background: $primary-soft; color: $primary-color; }
  &.learning { background: rgba(22, 163, 74, 0.1); color: $success-color; }
  &.done { background: rgba(22, 163, 74, 0.1); color: $success-color; }
  &.rate { background: $primary-soft; color: $primary-color; }
}

.stat-body { flex: 1; min-width: 0; }
.stat-value { font-size: 24px; font-weight: $font-weight-heavy; color: $text-primary; font-variant-numeric: tabular-nums; letter-spacing: -0.3px; line-height: 1.1; }
.stat-label { margin-top: 2px; font-size: 12.5px; color: $text-secondary; }
.stat-bar { margin-top: 8px; height: 3px; background: rgba(0, 0, 0, 0.08); border-radius: 3px; overflow: hidden; }
.stat-bar-fill { height: 100%; background: $primary-color; border-radius: 3px; transition: width 0.5s $ease-smooth; }

// ─── 区块标题 ────────────────────────────────────────────
.section-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.section-more {
  display: inline-flex; align-items: center; gap: 3px;
  background: none; border: none; font-size: 13px; color: $text-secondary;
  cursor: pointer; font-family: inherit; padding: 0;
  transition: color $duration-fast $ease-spring;
  &:hover { color: $primary-color; }
  svg { transition: transform $duration-fast $ease-spring; }
  &:hover svg { transform: translateX(2px); }
}

// ─── 快捷操作 ────────────────────────────────────────────
.action-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 12px; margin-bottom: 32px; }

.action-card {
  display: flex; align-items: center; gap: 12px;
  padding: 14px 16px;
  @include glass(0.65, 12px);
  border-radius: $border-radius-lg;
  cursor: pointer; @include tap-highlight;
  transition: transform $duration-base $ease-spring, box-shadow $duration-base $ease-spring;
  border: 1px solid transparent;
  width: 100%; text-align: left; font-family: inherit;
  &:hover {
    transform: translateY(-2px); box-shadow: $shadow-float;
    .action-arrow { transform: translateX(3px); color: $primary-color; }
  }
  &:active { transform: translateY(0); box-shadow: $shadow-xs; }

  .action-icon {
    width: 38px; height: 38px; border-radius: $border-radius-base;
    display: flex; align-items: center; justify-content: center; flex-shrink: 0;
    &.browse { background: $primary-soft; color: $primary-color; }
    &.learning-icon { background: rgba($primary-color, 0.08); color: $primary-color; }
    &.scan { background: rgba($success-color, 0.1); color: $success-color; }
    &.manage { background: rgba($warning-color, 0.12); color: $warning-color; }
    &.plan { background: $primary-soft; color: $primary-color; }
    &.clock { background: rgba($primary-color, 0.1); color: $primary-color; }
    &.book { background: rgba(22, 163, 74, 0.1); color: $success-color; }
    &.vocab { background: rgba(139, 92, 246, 0.1); color: #8b5cf6; }
    &.chart { background: rgba($warning-color, 0.12); color: $warning-color; }
    &.target { background: rgba(139, 92, 246, 0.1); color: #8b5cf6; }
    &.sprint { background: rgba(236, 72, 153, 0.1); color: #ec4899; }
    &.admin-storage { background: $primary-soft; color: $primary-color; }
    &.admin-users { background: rgba($primary-color, 0.08); color: $primary-color; }
    &.admin-settings { background: rgba($success-color, 0.1); color: $success-color; }
  }

  .action-text { flex: 1; min-width: 0; }
  .action-label { display: block; font-size: 13.5px; font-weight: $font-weight-bold; color: $text-primary; margin-bottom: 1px; }
  .action-desc { display: block; font-size: 11.5px; color: $text-secondary; }
  .action-arrow { color: $text-placeholder; transition: transform $duration-base $ease-spring, color $duration-base $ease-spring; flex-shrink: 0; }
}

// ─── 继续学习 ────────────────────────────────────────────
.recent-learning { margin-bottom: 32px; }
.recent-course-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 510px;
  overflow-y: auto;
  overflow-x: hidden;
  padding-right: 4px;
}

.rc-item {
  display: grid;
  grid-template-columns: clamp(104px, 18vw, 140px) minmax(0, 1fr);
  align-items: stretch;
  min-height: 88px;
  gap: 0;
  border-radius: $border-radius-base; overflow: hidden;
  position: relative;
  background: transparent;
  border: 1px solid $border-glass;
  cursor: pointer; @include tap-highlight;
  transition: transform $duration-base $ease-spring, box-shadow $duration-base $ease-spring;
  width: 100%; text-align: left; font-family: inherit;
  &:hover { transform: translateY(-1px); box-shadow: $shadow-float; .rc-chapter { color: $primary-color; } }
}

.rc-item::before {
  content: '';
  position: absolute; inset: 0;
  width: var(--progress, 0%);
  background: linear-gradient(90deg, rgba(201, 100, 66, 0.08), rgba(201, 100, 66, 0.04));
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
.rc-name { font-size: 12px; font-weight: $font-weight-medium; color: $text-secondary; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; transition: color $duration-fast $ease-in-out; flex: 1; min-width: 0; }
.rc-badge { font-size: 11px; color: $success-color; background: rgba($success-color, 0.1); padding: 1px 8px; border-radius: $border-radius-pill; flex-shrink: 0; }
.rc-chapter { font-size: 14px; font-weight: $font-weight-bold; color: $text-primary; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rc-pct { font-size: 11px; color: $text-secondary; margin-top: 1px; position: relative; z-index: 1; }

// ─── 热力图 ──────────────────────────────────────────────
.heatmap-section { margin-bottom: 32px; }
.heatmap-stats { font-size: 12px; color: $text-secondary; }
.heatmap-card { overflow-x: auto; padding: 20px 24px; display: flex; justify-content: center; }
.heatmap-wrapper { min-width: 780px; }
.heatmap-months { position: relative; height: 18px; margin-left: 36px; }
.month-label { position: absolute; font-size: 10px; color: $text-secondary; white-space: nowrap; }
.heatmap-body { display: flex; gap: 4px; }
.heatmap-days { display: flex; flex-direction: column; justify-content: flex-start; gap: 3px; padding-top: 0; width: 14px; }
.day-label { font-size: 10px; color: $text-secondary; height: 13px; line-height: 13px; text-align: right; &:nth-child(2) { margin-top: 14px; } &:nth-child(3) { margin-top: 14px; } }
.heatmap-grid { display: grid; grid-template-columns: repeat(53, 14px); grid-template-rows: repeat(7, 14px); gap: 3px; }
.heatmap-cell-wrap { position: relative; display: inline-block; }

.heatmap-cell-wrap:hover .heatmap-tooltip {
  opacity: 1; visibility: visible; transform: translateX(-50%) translateY(0);
}

.heatmap-tooltip {
  position: absolute; bottom: calc(100% + 6px); left: 50%; transform: translateX(-50%) translateY(4px);
  background: $text-primary; color: $bg-elevated; font-size: 11px; line-height: 1.4;
  padding: 4px 8px; border-radius: $border-radius-sm; white-space: nowrap;
  opacity: 0; visibility: hidden; transition: all 0.15s ease;
  z-index: 100; pointer-events: none;
  strong { font-weight: 600; }
  &::after { content: ''; position: absolute; top: 100%; left: 50%; transform: translateX(-50%); border: 4px solid transparent; border-top-color: $text-primary; }
}

.heatmap-cell { width: 14px; height: 14px; border-radius: 2px; background: $bg-muted;
  &.level-0 { background: $bg-muted; } &.level-1 { background: rgba($success-color, 0.25); } &.level-2 { background: rgba($success-color, 0.5); } &.level-3 { background: rgba($success-color, 0.75); } &.level-4 { background: $success-color; }
}
.heatmap-footer { display: flex; align-items: center; justify-content: flex-end; gap: 3px; margin-top: 6px; }
.legend-label { font-size: 10px; color: $text-secondary; }
.legend-cell { width: 12px; height: 12px; border-radius: 2px; }
.legend-cell.level-0 { background: $bg-muted; } .legend-cell.level-1 { background: rgba($success-color, 0.25); } .legend-cell.level-2 { background: rgba($success-color, 0.5); } .legend-cell.level-3 { background: rgba($success-color, 0.75); } .legend-cell.level-4 { background: $success-color; }
.heatmap-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 36px 0; color: $text-placeholder; p { margin-top: 12px; font-size: 14px; } }

// ─── 课程组 ──────────────────────────────────────────────
.recent-section { margin-bottom: 32px; }
.recent-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 14px; }

.recent-card {
  @include glass(0.65, 12px);
  border-radius: $border-radius-lg;
  overflow: hidden; cursor: pointer;
  animation: fade-in-up $duration-slow $ease-spring both;
  transition: transform $duration-base $ease-spring, box-shadow $duration-base $ease-spring;
  &:hover {
    transform: translateY(-2px); box-shadow: $shadow-float;
    .recent-cover { background: linear-gradient(180deg, rgba(201, 100, 66, 0.08), transparent 60%); }
  }
}

.recent-cover { height: 72px; display: flex; align-items: center; justify-content: center; gap: 10px; background: linear-gradient(180deg, rgba(201, 100, 66, 0.04), transparent 60%); border-bottom: 1px solid $border-glass; color: $text-regular; overflow: hidden; position: relative;
  .recent-cover-img { position: absolute; top: 0; left: 0; width: 100%; height: 100%; object-fit: cover; }
}
.recent-count { font-size: 11.5px; color: $text-secondary; font-variant-numeric: tabular-nums; }
.recent-name { margin: 0; padding: 10px 14px 4px; font-size: 12.5px; font-weight: $font-weight-bold; color: $text-primary; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.recent-sub { padding: 0 14px; font-size: 11px; color: $text-secondary; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-bottom: 6px; }
.recent-progress-bar { margin: 0 14px 10px; height: 3px; background: rgba(0,0,0,0.06); border-radius: 2px; overflow: hidden; }
.recent-progress-fill { height: 100%; background: $primary-color; border-radius: 2px; transition: width 0.4s ease; }

// ─── 图表区块 ────────────────────────────────────────────
.charts-section { margin-bottom: 32px; }
.charts-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.chart-card {
  @include glass(0.65, 12px);
  border-radius: $border-radius-lg;
  padding: 16px 20px;
  border: 1px solid rgba(255, 255, 255, 0.5);
  .section-title { margin-bottom: 12px; margin-top: 0; }
}
.chart-body { height: 220px; }
.chart-canvas { width: 100%; height: 100%; }
.chart-empty {
  height: 100%; display: flex; align-items: center; justify-content: center;
  color: $text-placeholder; font-size: 13px;
}

@media (max-width: 768px) {
  .hero-panel { grid-template-columns: 1fr; padding: 20px 18px; }
  .hero-title { max-width: none; font-size: 28px; }
  .hero-mini-grid { grid-template-columns: 1fr; }
  .charts-grid { grid-template-columns: 1fr; }
  .stats-row { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .stat-card { padding: 14px 16px; .stat-value { font-size: 20px; } }
  .action-grid { grid-template-columns: 1fr; }
  .recent-learning .section-header { align-items: center; gap: 12px; }
  .recent-learning .section-title { min-width: 0; }
  .recent-learning .section-more { flex-shrink: 0; }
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
