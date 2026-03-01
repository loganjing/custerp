<template>
  <div class="report-form">
    <header class="form-header">
      <button class="btn-back" @click="$router.push(`/project/${projectId}`)">&larr; 返回看板</button>
      <h1>提交日报</h1>
      <div class="mode-toggle">
        <button
          :class="['mode-btn', { active: mode === 'text' }]"
          @click="mode = 'text'"
        >
          文本模式
        </button>
        <button
          :class="['mode-btn', { active: mode === 'form' }]"
          @click="mode = 'form'"
        >
          表单模式
        </button>
      </div>
    </header>

    <main class="form-content">
      <!-- 文本模式 -->
      <form v-if="mode === 'text'" @submit.prevent="submitTextReport" class="text-mode">
        <div class="form-group">
          <label>日报内容</label>
          <textarea
            v-model="reportText"
            rows="20"
            placeholder="请输入日报内容，例如：

日期：2026-03-01
提交人：张三
所属任务：用户登录模块开发
任务进度：60%（较昨日 +15%）
今日工作内容：
  1. 完成了登录接口的开发
  2. 与前端联调了登录页面
  3. 修复了密码加密的问题
风险/阻塞项：
  - 暂无
明日计划：
  - 继续完成注册功能
  - 开始单元测试
投入工时：1天
备注：无"
            required
          ></textarea>
          <p class="hint">系统将自动解析日报内容，提取关键信息</p>
        </div>

        <button type="submit" class="btn-submit" :disabled="submitting">
          {{ submitting ? '解析并提交中...' : '提交日报' }}
        </button>
      </form>

      <!-- 表单模式（原有的） -->
      <form v-else @submit.prevent="submitFormReport">
        <div class="form-group">
          <label>提交人</label>
          <select v-model="form.submitter" required>
            <option value="">请选择</option>
            <option v-for="m in members" :key="m.name" :value="m.name">{{ m.name }} ({{ m.role }})</option>
          </select>
        </div>

        <div class="form-group">
          <label>所属任务</label>
          <select v-model="form.task_id" required @change="onTaskChange">
            <option value="">请选择</option>
            <option v-for="t in tasks" :key="t.task_id" :value="t.task_id">{{ t.name }}</option>
          </select>
        </div>

        <div class="form-group">
          <label>日期</label>
          <input type="date" v-model="form.date" required />
        </div>

        <div class="form-row">
          <div class="form-group">
            <label>任务进度 (%)</label>
            <input type="number" v-model.number="form.progress" min="0" max="100" required />
          </div>
          <div class="form-group">
            <label>{{ isAutoTask ? 'Token 消耗' : '投入工时(天)' }}</label>
            <input v-if="isAutoTask" type="number" v-model.number="form.token_consumed" min="0" />
            <input v-else type="number" v-model.number="form.hours" min="0" step="0.5" />
          </div>
        </div>

        <div class="form-group">
          <label>工作内容（每行一条）</label>
          <textarea v-model="workContentText" rows="4" placeholder="今日完成的工作内容..."></textarea>
        </div>

        <div class="form-group">
          <label>风险/问题（每行一条，无则留空）</label>
          <textarea v-model="risksText" rows="3" placeholder="遇到的风险或问题..."></textarea>
        </div>

        <div class="form-group">
          <label>明日计划（每行一条）</label>
          <textarea v-model="tomorrowPlanText" rows="3" placeholder="明天计划做的事情..."></textarea>
        </div>

        <div class="form-group">
          <label>备注</label>
          <input type="text" v-model="form.notes" placeholder="其他备注信息" />
        </div>

        <button type="submit" class="btn-submit" :disabled="submitting">
          {{ submitting ? '提交中...' : '提交日报' }}
        </button>
      </form>

      <div v-if="result" class="result-card">
        <h3>{{ resultMessage }}</h3>
        <template v-if="Array.isArray(result)">
          <div v-for="r in result" :key="r.report_id" class="result-item">
            <p>{{ r.submitter }}: ¥{{ r.daily_cost }} ({{ r.report_id }})</p>
          </div>
        </template>
        <template v-else>
          <p>当日花费: ¥{{ result.daily_cost }}</p>
          <p>日报编号: {{ result.report_id }}</p>
        </template>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { projectApi } from '../api/project'
import { dailyReportApi } from '../api/dailyReport'

const props = defineProps({ projectId: String })
const route = useRoute()
const router = useRouter()

const mode = ref('text')  // 'text' 或 'form'
const initialTaskName = route.query.taskName ? decodeURIComponent(route.query.taskName) : ''
const reportText = ref(initialTaskName ? `所属任务：${initialTaskName}\n` : '')
const members = ref([])
const tasks = ref([])
const submitting = ref(false)
const result = ref(null)
const resultMessage = ref('')

const form = ref({
  submitter: '',
  task_id: route.query.taskId || '',
  task_name: initialTaskName,
  date: new Date().toISOString().substring(0, 10),
  progress: 0,
  hours: 1,
  token_consumed: 0,
  is_auto: false,
  notes: '',
})

const workContentText = ref('')
const risksText = ref('')
const tomorrowPlanText = ref('')

const isAutoTask = computed(() => {
  const t = tasks.value.find(t => t.task_id === form.value.task_id)
  return t?.task_type === '自动化任务'
})

const onTaskChange = () => {
  const t = tasks.value.find(t => t.task_id === form.value.task_id)
  if (t) {
    form.value.task_name = t.name
    form.value.is_auto = t.task_type === '自动化任务'
    form.value.progress = t.progress || 0
  }
}

const submitTextReport = async () => {
  submitting.value = true
  result.value = null
  try {
    const res = await dailyReportApi.submitReport(props.projectId, {
      report_text: reportText.value
    })
    result.value = res.data
    resultMessage.value = res.message || '提交成功'
    reportText.value = ''  // 清空文本框
    // 提交成功后返回项目看板
    setTimeout(() => {
      router.push(`/project/${props.projectId}`)
    }, 1500)
  } catch (e) {
    alert('提交失败: ' + (e.message || e))
  } finally {
    submitting.value = false
  }
}

const submitFormReport = async () => {
  submitting.value = true
  result.value = null
  try {
    const data = {
      ...form.value,
      work_content: workContentText.value.split('\n').filter(l => l.trim()),
      risks: risksText.value.split('\n').filter(l => l.trim()),
      tomorrow_plan: tomorrowPlanText.value.split('\n').filter(l => l.trim()),
    }
    const res = await dailyReportApi.submitReport(props.projectId, data)
    result.value = res.data
    resultMessage.value = res.message || '提交成功'
    // 提交成功后返回项目看板
    setTimeout(() => {
      router.push(`/project/${props.projectId}`)
    }, 1500)
  } catch (e) {
    alert('提交失败: ' + (e.message || e))
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  try {
    const res = await projectApi.getProject(props.projectId)
    members.value = res.data?.members || []
    tasks.value = res.data?.tasks || []
    if (form.value.task_id) onTaskChange()
  } catch (e) {
    console.error('加载项目失败:', e)
  }
})
</script>

<style scoped>
.report-form { min-height: 100vh; background: #f5f5f5; }
.form-header { display: flex; align-items: center; gap: 16px; padding: 20px 32px; background: #fff; border-bottom: 1px solid #e8e8e8; }
.form-header h1 { font-size: 18px; flex: 1; }
.btn-back { background: none; border: none; font-size: 16px; cursor: pointer; color: #666; }
.mode-toggle { display: flex; gap: 8px; }
.mode-btn { padding: 6px 16px; border: 1px solid #ddd; background: #fff; border-radius: 6px; cursor: pointer; font-size: 13px; transition: all 0.2s; }
.mode-btn.active { background: #1a1a1a; color: #fff; border-color: #1a1a1a; }
.form-content { max-width: 640px; margin: 32px auto; padding: 0 20px; }
form { background: #fff; border-radius: 12px; padding: 24px; border: 1px solid #e8e8e8; }
.text-mode textarea { font-family: 'Monaco', 'Menlo', 'Consolas', monospace; font-size: 13px; line-height: 1.6; }
.hint { font-size: 12px; color: #999; margin-top: 6px; }
.form-group { margin-bottom: 20px; }
.form-group label { display: block; font-size: 13px; color: #666; margin-bottom: 6px; }
.form-group input, .form-group select, .form-group textarea { width: 100%; padding: 10px 12px; border: 1px solid #ddd; border-radius: 8px; font-size: 14px; font-family: inherit; }
.form-group textarea { resize: vertical; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.btn-submit { width: 100%; padding: 14px; background: #1a1a1a; color: #fff; border: none; border-radius: 8px; font-size: 15px; cursor: pointer; }
.btn-submit:disabled { background: #ccc; }
.result-card { margin-top: 20px; background: #e8f5e9; border-radius: 12px; padding: 20px; }
.result-card h3 { color: #2e7d32; margin-bottom: 8px; }
.result-card p { font-size: 14px; color: #333; margin-bottom: 4px; }
</style>
