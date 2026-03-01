<template>
  <div class="progress-tracker" v-if="task">
    <div class="progress-bar-wrapper">
      <div class="progress-bar">
        <div class="progress-fill" :style="{ width: task.progress + '%' }" :class="statusClass"></div>
      </div>
      <span class="progress-text">{{ task.progress }}%</span>
    </div>
    <p class="progress-message">{{ task.message }}</p>
    <p v-if="task.status === 'failed'" class="error-message">{{ task.error }}</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { asyncTaskApi } from '../api/dashboard'

const props = defineProps({ taskId: String })
const emit = defineEmits(['completed', 'failed'])

const task = ref(null)
let timer = null

const statusClass = computed(() => {
  if (!task.value) return ''
  if (task.value.status === 'failed') return 'failed'
  if (task.value.status === 'completed') return 'completed'
  return 'processing'
})

const poll = async () => {
  try {
    const res = await asyncTaskApi.getTaskStatus(props.taskId)
    task.value = res.data
    if (res.data.status === 'completed') {
      clearInterval(timer)
      emit('completed', res.data.result)
    } else if (res.data.status === 'failed') {
      clearInterval(timer)
      emit('failed', res.data.error)
    }
  } catch (e) {
    console.error('轮询失败:', e)
  }
}

onMounted(() => {
  poll()
  timer = setInterval(poll, 2000)
})

onUnmounted(() => { if (timer) clearInterval(timer) })
</script>

<style scoped>
.progress-tracker { padding: 16px 0; }
.progress-bar-wrapper { display: flex; align-items: center; gap: 12px; }
.progress-bar { flex: 1; height: 8px; background: #f0f0f0; border-radius: 4px; overflow: hidden; }
.progress-fill { height: 100%; border-radius: 4px; transition: width 0.3s; }
.progress-fill.processing { background: #1a1a1a; }
.progress-fill.completed { background: #2e7d32; }
.progress-fill.failed { background: #c62828; }
.progress-text { font-size: 13px; color: #666; min-width: 40px; }
.progress-message { font-size: 13px; color: #888; margin-top: 8px; }
.error-message { font-size: 13px; color: #c62828; margin-top: 4px; }
</style>
