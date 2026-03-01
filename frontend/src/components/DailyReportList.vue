<template>
  <div class="report-list">
    <div v-if="reports.length === 0" class="empty">暂无日报记录</div>
    <div v-for="r in sortedReports" :key="r.report_id" class="report-item">
      <div class="report-header">
        <span class="report-date">{{ r.date }}</span>
        <span class="report-submitter">{{ r.submitter }}</span>
        <span class="report-cost">¥{{ (r.daily_cost || 0).toFixed(2) }}</span>
      </div>
      <div class="report-task">{{ r.task_name }} - {{ r.progress }}%</div>
      <div class="report-content" v-if="r.work_content?.length">
        <span v-for="(w, i) in r.work_content.slice(0, 2)" :key="i" class="content-item">{{ w }}</span>
        <span v-if="r.work_content.length > 2" class="more">+{{ r.work_content.length - 2 }} 更多</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ reports: Array })

const sortedReports = computed(() => {
  return [...(props.reports || [])].sort((a, b) => (b.date || '').localeCompare(a.date || ''))
})
</script>

<style scoped>
.empty { text-align: center; color: #ccc; padding: 20px; font-size: 13px; }
.report-item { padding: 12px; border-bottom: 1px solid #f5f5f5; }
.report-item:last-child { border-bottom: none; }
.report-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.report-date { font-size: 13px; font-weight: 500; }
.report-submitter { font-size: 12px; color: #666; }
.report-cost { font-size: 13px; font-weight: 500; color: #1565c0; }
.report-task { font-size: 13px; color: #888; margin-bottom: 4px; }
.report-content { display: flex; flex-wrap: wrap; gap: 4px; }
.content-item { font-size: 12px; color: #999; background: #f5f5f5; padding: 2px 8px; border-radius: 4px; }
.more { font-size: 12px; color: #bbb; }
</style>
