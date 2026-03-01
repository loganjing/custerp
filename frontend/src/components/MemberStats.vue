<template>
  <div class="member-stats">
    <h3 class="section-title">人员参与情况</h3>

    <div v-if="loading" class="loading">加载中...</div>

    <div v-else-if="members.length === 0" class="empty">暂无人员参与记录</div>

    <div v-else class="member-list">
      <div v-for="member in members" :key="member.name" class="member-card">
        <div class="member-header">
          <div class="member-name">{{ member.name }}</div>
          <div class="member-role">{{ member.role }}</div>
        </div>

        <div class="member-stats-grid">
          <div class="stat-item">
            <div class="stat-label">参与时间</div>
            <div class="stat-value">{{ member.total_days }} 天</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">成本总量</div>
            <div class="stat-value cost">¥{{ member.total_cost.toLocaleString() }}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">日报数量</div>
            <div class="stat-value">{{ member.report_count }} 份</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">参与任务</div>
            <div class="stat-value">{{ member.task_count }} 个</div>
          </div>
        </div>

        <div class="member-contribution">
          <div class="contribution-label">主要贡献</div>
          <div class="contribution-text">{{ member.main_contribution }}</div>
        </div>

        <div v-if="member.tasks.length > 0" class="member-tasks">
          <div class="tasks-label">参与任务列表</div>
          <div class="tasks-list">
            <span v-for="task in member.tasks" :key="task" class="task-tag">{{ task }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { dashboardApi } from '../api/dashboard'

const props = defineProps({
  projectId: {
    type: String,
    required: true
  }
})

const members = ref([])
const loading = ref(true)

const loadMembers = async () => {
  loading.value = true
  try {
    const res = await dashboardApi.getMemberStats(props.projectId)
    members.value = res.data || []
  } catch (e) {
    console.error('加载人员统计失败:', e)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadMembers()
})

defineExpose({ loadMembers })
</script>

<style scoped>
.member-stats {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  border: 1px solid #e8e8e8;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 20px;
  color: #1a1a1a;
}

.loading, .empty {
  text-align: center;
  padding: 40px 20px;
  color: #999;
  font-size: 14px;
}

.member-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.member-card {
  background: #fafafa;
  border-radius: 10px;
  padding: 20px;
  border: 1px solid #e8e8e8;
  transition: all 0.2s;
}

.member-card:hover {
  border-color: #ccc;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.member-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.member-name {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a1a;
}

.member-role {
  font-size: 13px;
  color: #666;
  background: #fff;
  padding: 4px 10px;
  border-radius: 6px;
  border: 1px solid #e8e8e8;
}

.member-stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.stat-item {
  text-align: center;
}

.stat-label {
  font-size: 12px;
  color: #999;
  margin-bottom: 4px;
}

.stat-value {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a1a;
}

.stat-value.cost {
  color: #d32f2f;
}

.member-contribution {
  margin-bottom: 12px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e8e8e8;
}

.contribution-label {
  font-size: 12px;
  color: #999;
  margin-bottom: 6px;
}

.contribution-text {
  font-size: 14px;
  color: #333;
  line-height: 1.5;
}

.member-tasks {
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e8e8e8;
}

.tasks-label {
  font-size: 12px;
  color: #999;
  margin-bottom: 8px;
}

.tasks-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.task-tag {
  font-size: 12px;
  padding: 4px 10px;
  background: #f0f0f0;
  border-radius: 6px;
  color: #666;
  border: 1px solid #e0e0e0;
}

@media (max-width: 768px) {
  .member-stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
