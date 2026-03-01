<template>
  <div class="risk-list">
    <div v-if="risks.length === 0" class="empty">暂无风险项</div>
    <div v-for="r in risks" :key="r.risk_id" class="risk-item" :class="r.status">
      <div class="risk-content">
        <span class="risk-status-badge" :class="r.status">{{ r.status === 'open' ? '风险' : '已解决' }}</span>
        <span class="risk-desc">{{ r.description }}</span>
      </div>
      <div class="risk-meta">
        <span class="risk-source">来源: {{ r.source }}</span>
        <button v-if="r.status === 'open'" class="btn-resolve" @click="resolveRisk(r.risk_id)">标记解决</button>
        <span v-else class="resolved-label">已解决</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { dashboardApi } from '../api/dashboard'

const props = defineProps({ risks: Array, projectId: String })
const emit = defineEmits(['resolve'])

const resolveRisk = async (riskId) => {
  try {
    await dashboardApi.resolveRisk(props.projectId, riskId)
    emit('resolve')
  } catch (e) {
    alert('操作失败: ' + (e.message || e))
  }
}
</script>

<style scoped>
.empty { text-align: center; color: #ccc; padding: 20px; font-size: 13px; }
.risk-item { padding: 12px; border-bottom: 1px solid #f5f5f5; border-left: 3px solid transparent; }
.risk-item.open { border-left-color: #c62828; background: #fff5f5; }
.risk-item.resolved { border-left-color: #2e7d32; opacity: 0.6; }
.risk-item:last-child { border-bottom: none; }
.risk-content { display: flex; align-items: flex-start; gap: 8px; margin-bottom: 6px; }
.risk-status-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
  flex-shrink: 0;
  margin-top: 2px;
}
.risk-status-badge.open {
  background: #c62828;
  color: #fff;
}
.risk-status-badge.resolved {
  background: #2e7d32;
  color: #fff;
}
.risk-desc { font-size: 14px; color: #333; line-height: 1.5; }
.risk-meta { display: flex; justify-content: space-between; align-items: center; padding-left: 8px; }
.risk-source { font-size: 12px; color: #999; }
.btn-resolve { background: none; border: 1px solid #ddd; border-radius: 4px; padding: 2px 10px; font-size: 12px; cursor: pointer; color: #666; }
.btn-resolve:hover { background: #f5f5f5; }
.resolved-label { font-size: 12px; color: #2e7d32; }
</style>
