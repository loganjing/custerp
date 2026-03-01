<template>
  <div class="task-board">
    <div class="board-columns">
      <div class="column" v-for="col in columns" :key="col.status">
        <div class="column-header">
          <span class="column-title">{{ col.label }}</span>
          <span class="column-count">{{ col.tasks.length }}</span>
        </div>
        <div class="column-body">
          <div
            v-for="t in col.tasks"
            :key="t.task_id"
            class="task-card"
            @click="$emit('task-click', t.task_id)"
          >
            <div class="task-name">{{ t.name }}</div>
            <div class="task-meta">
              <span class="task-type" :class="t.task_type === '自动化任务' ? 'auto' : 'manual'">{{ t.task_type }}</span>
              <span class="task-progress">{{ t.progress || 0 }}%</span>
            </div>
            <div class="task-assignees" v-if="t.assignees?.length">
              {{ t.assignees.join('、') }}
            </div>
          </div>
          <div v-if="col.tasks.length === 0" class="empty-col">暂无任务</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ tasks: Array, projectId: String })
defineEmits(['task-click', 'refresh'])

const columns = computed(() => [
  { status: '待开始', label: '待开始', tasks: props.tasks.filter(t => t.status === '待开始') },
  { status: '进行中', label: '进行中', tasks: props.tasks.filter(t => t.status === '进行中') },
  { status: '已完成', label: '已完成', tasks: props.tasks.filter(t => t.status === '已完成') },
])
</script>

<style scoped>
.board-columns { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.column { background: #f8f8f8; border-radius: 8px; padding: 12px; min-height: 200px; }
.column-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.column-title { font-size: 13px; font-weight: 600; color: #666; }
.column-count { font-size: 12px; background: #e0e0e0; padding: 2px 8px; border-radius: 10px; color: #666; }
.task-card { background: #fff; border: 1px solid #e8e8e8; border-radius: 8px; padding: 12px; margin-bottom: 8px; cursor: pointer; transition: all 0.15s; }
.task-card:hover { border-color: #ccc; box-shadow: 0 2px 8px rgba(0,0,0,0.05); }
.task-name { font-size: 14px; font-weight: 500; margin-bottom: 8px; }
.task-meta { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.task-type { font-size: 11px; padding: 2px 8px; border-radius: 4px; }
.task-type.manual { background: #e3f2fd; color: #1565c0; }
.task-type.auto { background: #f3e5f5; color: #7b1fa2; }
.task-progress { font-size: 12px; color: #888; }
.task-assignees { font-size: 12px; color: #999; }
.empty-col { text-align: center; color: #ccc; font-size: 13px; padding: 20px; }
</style>
