<template>
  <div class="task-detail">
    <header class="detail-header">
      <button class="btn-back" @click="$router.push(`/project/${projectId}`)">&larr; 返回看板</button>
      <h1>{{ task?.name || '加载中...' }}</h1>
      <span class="task-status" :class="statusClass">{{ task?.status }}</span>
    </header>

    <main class="detail-content" v-if="task">
      <div class="detail-grid">
        <section class="info-section">
          <h2>任务信息</h2>
          <div class="info-list">
            <div class="info-item"><span class="label">任务名称</span><span>{{ task.name }}</span></div>
            <div class="info-item"><span class="label">类型</span><span>{{ task.task_type }}</span></div>
            <div class="info-item"><span class="label">进度</span><span>{{ task.progress }}%</span></div>
            <div class="info-item"><span class="label">负责人</span><span>{{ (task.assignees || []).join('、') || '-' }}</span></div>
            <div class="info-item"><span class="label">开始时间</span><span>{{ task.start_time || '-' }}</span></div>
            <div class="info-item"><span class="label">结束时间</span><span>{{ task.end_time || '-' }}</span></div>
            <div class="info-item"><span class="label">实际成本</span><span>¥{{ (task.actual_cost || 0).toLocaleString() }}</span></div>
          </div>
          <div class="progress-bar">
            <div class="progress-fill" :style="{ width: task.progress + '%' }"></div>
          </div>
        </section>

        <section class="reports-section">
          <h2>相关日报 ({{ taskReports.length }})</h2>
          <DailyReportList :reports="taskReports" />
          <button class="btn-report" @click="$router.push(`/project/${projectId}/report?taskId=${taskId}&taskName=${encodeURIComponent(task.name)}`)">提交日报</button>
        </section>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { projectApi } from '../api/project'
import DailyReportList from '../components/DailyReportList.vue'

const props = defineProps({ projectId: String, taskId: String })
const project = ref(null)

const task = computed(() => {
  if (!project.value) return null
  return project.value.tasks?.find(t => t.task_id === props.taskId)
})

const taskReports = computed(() => {
  if (!project.value) return []
  return (project.value.daily_reports || []).filter(r => r.task_id === props.taskId)
})

const statusClass = computed(() => {
  const s = task.value?.status
  if (s === '已完成') return 'completed'
  if (s === '进行中') return 'in-progress'
  return 'pending'
})

onMounted(async () => {
  try {
    const res = await projectApi.getProject(props.projectId)
    project.value = res.data
  } catch (e) {
    console.error('加载失败:', e)
  }
})
</script>

<style scoped>
.task-detail { min-height: 100vh; background: #f5f5f5; }
.detail-header { display: flex; align-items: center; gap: 16px; padding: 20px 32px; background: #fff; border-bottom: 1px solid #e8e8e8; }
.detail-header h1 { font-size: 18px; flex: 1; }
.btn-back { background: none; border: none; font-size: 16px; cursor: pointer; color: #666; }
.task-status { font-size: 12px; padding: 4px 12px; border-radius: 12px; }
.task-status.completed { background: #e8f5e9; color: #2e7d32; }
.task-status.in-progress { background: #fff3e0; color: #e65100; }
.task-status.pending { background: #e3f2fd; color: #1565c0; }
.detail-content { max-width: 1000px; margin: 24px auto; padding: 0 32px; }
.detail-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.info-section, .reports-section { background: #fff; border-radius: 12px; padding: 24px; border: 1px solid #e8e8e8; }
h2 { font-size: 14px; color: #666; margin-bottom: 16px; }
.info-list { display: flex; flex-direction: column; gap: 12px; margin-bottom: 20px; }
.info-item { display: flex; justify-content: space-between; font-size: 14px; }
.info-item .label { color: #999; }
.progress-bar { height: 8px; background: #f0f0f0; border-radius: 4px; overflow: hidden; }
.progress-fill { height: 100%; background: #1a1a1a; border-radius: 4px; transition: width 0.3s; }
.btn-report { margin-top: 16px; width: 100%; padding: 10px; background: #1a1a1a; color: #fff; border: none; border-radius: 8px; cursor: pointer; font-size: 13px; }
</style>
