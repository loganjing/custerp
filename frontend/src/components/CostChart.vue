<template>
  <div class="cost-chart">
    <div v-if="!costData" class="empty">暂无成本数据</div>
    <template v-else>
      <div class="cost-summary">
        <div class="cost-item">
          <span class="cost-label">总成本</span>
          <span class="cost-value">¥{{ (costData.total_cost || 0).toLocaleString() }}</span>
        </div>
        <div class="cost-item">
          <span class="cost-label">人工成本</span>
          <span class="cost-value manual">¥{{ (costData.manual_cost || 0).toLocaleString() }}</span>
        </div>
        <div class="cost-item">
          <span class="cost-label">自动化成本</span>
          <span class="cost-value auto">¥{{ (costData.auto_cost || 0).toLocaleString() }}</span>
        </div>
      </div>

      <div v-if="costData.task_costs?.length" class="cost-breakdown">
        <h3>按任务</h3>
        <div v-for="t in costData.task_costs" :key="t.task_id" class="breakdown-row">
          <span class="breakdown-name">{{ t.name }}</span>
          <div class="breakdown-bar-wrapper">
            <div class="breakdown-bar" :style="{ width: barWidth(t.actual_cost) }"></div>
          </div>
          <span class="breakdown-value">¥{{ (t.actual_cost || 0).toLocaleString() }}</span>
        </div>
      </div>

      <div v-if="costData.person_costs?.length" class="cost-breakdown">
        <h3>按人员</h3>
        <div v-for="p in costData.person_costs" :key="p.name" class="breakdown-row">
          <span class="breakdown-name">{{ p.name }}</span>
          <div class="breakdown-bar-wrapper">
            <div class="breakdown-bar person" :style="{ width: personBarWidth(p.cost) }"></div>
          </div>
          <span class="breakdown-value">¥{{ (p.cost || 0).toLocaleString() }}</span>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ costData: Object })

const maxTaskCost = computed(() => {
  if (!props.costData?.task_costs?.length) return 1
  return Math.max(...props.costData.task_costs.map(t => t.actual_cost || 0), 1)
})

const maxPersonCost = computed(() => {
  if (!props.costData?.person_costs?.length) return 1
  return Math.max(...props.costData.person_costs.map(p => p.cost || 0), 1)
})

const barWidth = (cost) => Math.max((cost / maxTaskCost.value) * 100, 2) + '%'
const personBarWidth = (cost) => Math.max((cost / maxPersonCost.value) * 100, 2) + '%'
</script>

<style scoped>
.empty { text-align: center; color: #ccc; padding: 40px; }
.cost-summary { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 20px; }
.cost-item { text-align: center; padding: 12px; background: #f8f8f8; border-radius: 8px; }
.cost-label { display: block; font-size: 12px; color: #999; margin-bottom: 4px; }
.cost-value { font-size: 18px; font-weight: 700; }
.cost-value.manual { color: #1565c0; }
.cost-value.auto { color: #7b1fa2; }
.cost-breakdown { margin-bottom: 16px; }
.cost-breakdown h3 { font-size: 12px; color: #999; margin-bottom: 8px; }
.breakdown-row { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; font-size: 13px; }
.breakdown-name { width: 100px; color: #666; flex-shrink: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.breakdown-bar-wrapper { flex: 1; height: 8px; background: #f0f0f0; border-radius: 4px; overflow: hidden; }
.breakdown-bar { height: 100%; background: #1a1a1a; border-radius: 4px; transition: width 0.3s; }
.breakdown-bar.person { background: #1565c0; }
.breakdown-value { min-width: 60px; text-align: right; color: #333; font-weight: 500; }
</style>
