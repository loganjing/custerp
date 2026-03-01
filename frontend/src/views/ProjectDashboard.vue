<template>
  <div class="dashboard">
    <header class="dash-header">
      <div class="header-left">
        <button class="btn-back" @click="$router.push('/')">&larr;</button>
        <div>
          <h1>{{ overview?.project?.name || '加载中...' }}</h1>
          <div class="project-meta">
            <span class="project-code">{{ overview?.project?.project_code }}</span>
            <span v-if="overview?.project?.status" class="project-status" :class="`status-${overview.project.status}`">
              {{ statusText(overview.project.status) }}
            </span>
          </div>
        </div>
      </div>
      <div class="header-actions">
        <button v-if="showDecomposeButton" class="btn-decompose" @click="startDecompose" :disabled="decomposing">
          {{ decomposing ? '分解中...' : '任务分解' }}
        </button>
        <button v-if="showSummaryButton" class="btn-summary" @click="startSummary" :disabled="summarizing">
          {{ summarizing ? '总结中...' : '项目总结' }}
        </button>
      </div>
    </header>

    <div v-if="loading" class="loading"><div class="spinner"></div></div>

    <main v-else class="dash-content">
      <!-- 概览卡片 -->
      <section class="overview-cards">
        <div class="stat-card">
          <div class="stat-label">合同金额</div>
          <div class="stat-value">{{ formatMoney(overview?.project?.contract_amount) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">预估成本</div>
          <div class="stat-value">{{ formatMoney(overview?.cost_summary?.estimated_cost) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">实际成本</div>
          <div class="stat-value" :class="costClass(overview?.cost_summary)">
            {{ formatMoney(overview?.cost_summary?.actual_cost) }}
          </div>
          <div class="stat-hint" v-if="overview?.cost_summary?.actual_cost > overview?.cost_summary?.estimated_cost">
            超预估 {{ formatMoney(overview?.cost_summary?.actual_cost - overview?.cost_summary?.estimated_cost) }}
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-label">利润率</div>
          <div class="stat-value" :class="profitClass(overview?.profit_summary?.actual_profit_rate)">
            {{ (overview?.profit_summary?.actual_profit_rate || overview?.profit_summary?.estimated_profit_rate || 0).toFixed(1) }}%
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-label">任务完成</div>
          <div class="stat-value">{{ overview?.task_summary?.completed || 0 }}/{{ overview?.task_summary?.total || 0 }}</div>
        </div>
      </section>

      <!-- 主体区域 -->
      <div class="dash-grid">
        <!-- 任务看板 -->
        <section class="panel task-panel">
          <h2>任务看板</h2>
          <TaskBoard :tasks="project?.tasks || []" :project-id="projectId" @task-click="goToTask" @refresh="loadData" />
        </section>

        <!-- 图谱 -->
        <section class="panel graph-panel-wrapper">
          <h2>知识图谱</h2>
          <GraphPanel :graph-data="graphData" :loading="graphLoading" />
        </section>

        <!-- 成本分析 -->
        <section class="panel cost-panel">
          <h2>成本分析</h2>
          <CostChart :cost-data="costData" />
        </section>

        <!-- 利润率 -->
        <section class="panel profit-panel">
          <h2>利润率</h2>
          <ProfitGauge :profit-summary="overview?.profit_summary" :calculations="project?.profit_calculations || []" />
        </section>

        <!-- 风险 -->
        <section class="panel risk-panel">
          <h2>风险 ({{ overview?.risk_summary?.open || 0 }} 项待处理)</h2>
          <RiskList :risks="project?.risks || []" :project-id="projectId" @resolve="loadData" />
        </section>

        <!-- 日报历史 -->
        <section class="panel report-panel">
          <h2>日报记录 ({{ project?.daily_reports?.length || 0 }})</h2>
          <DailyReportList :reports="project?.daily_reports || []" />
        </section>

        <!-- 人员参与统计 -->
        <section class="panel member-panel">
          <h2>人员参与统计</h2>
          <MemberStats :project-id="projectId" />
        </section>

        <!-- 项目总结 -->
        <section v-if="project?.summary" class="panel summary-panel">
          <h2>项目总结</h2>
          <div class="summary-content">
            <div v-if="project.summary.overall_summary" class="summary-overall">
              <h3>整体总结</h3>
              <p>{{ project.summary.overall_summary }}</p>
            </div>

            <div v-if="project.summary.strengths?.length" class="summary-section">
              <h3>✓ 做得好的点</h3>
              <div v-for="(item, idx) in project.summary.strengths" :key="idx" class="summary-item strength">
                <div class="item-header">
                  <strong>{{ item.title }}</strong>
                  <span class="item-category">{{ item.category }}</span>
                </div>
                <p>{{ item.description }}</p>
              </div>
            </div>

            <div v-if="project.summary.improvements?.length" class="summary-section">
              <h3>⚠ 需要改进的点</h3>
              <div v-for="(item, idx) in project.summary.improvements" :key="idx" class="summary-item improvement">
                <div class="item-header">
                  <strong>{{ item.issue }}</strong>
                  <span class="item-category">{{ item.category }}</span>
                </div>
                <p class="suggestion">改进建议: {{ item.suggestion }}</p>
              </div>
            </div>

            <div v-if="project.summary.assets?.length" class="summary-section">
              <h3>📦 可沉淀的资产</h3>
              <div v-for="(item, idx) in project.summary.assets" :key="idx" class="summary-item asset">
                <div class="item-header">
                  <strong>{{ item.name }}</strong>
                  <span class="item-category">{{ item.type }}</span>
                </div>
                <p>{{ item.description }}</p>
                <p class="reusability">复用场景: {{ item.reusability }}</p>
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>

    <AskAI :project-id="projectId" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { projectApi } from '../api/project'
import { dashboardApi } from '../api/dashboard'
import { taskApi } from '../api/task'
import { asyncTaskApi } from '../api/async_task'
import TaskBoard from '../components/TaskBoard.vue'
import CostChart from '../components/CostChart.vue'
import ProfitGauge from '../components/ProfitGauge.vue'
import RiskList from '../components/RiskList.vue'
import DailyReportList from '../components/DailyReportList.vue'
import GraphPanel from '../components/GraphPanel.vue'
import MemberStats from '../components/MemberStats.vue'
import AskAI from '../components/AskAI.vue'

const props = defineProps({ projectId: String })
const router = useRouter()

const loading = ref(true)
const project = ref(null)
const overview = ref(null)
const costData = ref(null)
const graphData = ref(null)
const graphLoading = ref(false)
const decomposing = ref(false)
const summarizing = ref(false)

const showDecomposeButton = computed(() => {
  return project.value && (!project.value.tasks || project.value.tasks.length === 0)
})

const showSummaryButton = computed(() => {
  if (!project.value || !project.value.tasks || project.value.tasks.length === 0) return false
  // 检查是否所有任务都已完成
  return project.value.tasks.every(t => t.status === '已完成')
})

const loadData = async () => {
  try {
    const [projRes, overviewRes] = await Promise.all([
      projectApi.getProject(props.projectId),
      dashboardApi.getOverview(props.projectId),
    ])
    project.value = projRes.data
    overview.value = overviewRes.data

    // Load cost data
    dashboardApi.getCostAnalysis(props.projectId).then(res => { costData.value = res.data }).catch(() => {})

    // Load graph data
    graphLoading.value = true
    dashboardApi.getGraphData(props.projectId).then(res => { graphData.value = res.data }).catch(() => {}).finally(() => { graphLoading.value = false })
  } catch (e) {
    console.error('加载数据失败:', e)
  } finally {
    loading.value = false
  }
}

const startDecompose = async () => {
  if (decomposing.value) return

  try {
    decomposing.value = true
    const res = await taskApi.decomposeTasks(props.projectId)

    if (res.data?.task_id) {
      // Poll async task
      const taskId = res.data.task_id
      const pollInterval = setInterval(async () => {
        try {
          const statusRes = await asyncTaskApi.getTaskStatus(taskId)
          const status = statusRes.data?.status

          if (status === 'completed') {
            clearInterval(pollInterval)
            decomposing.value = false
            await loadData()
          } else if (status === 'failed') {
            clearInterval(pollInterval)
            decomposing.value = false
            alert('任务分解失败: ' + (statusRes.data?.error || '未知错误'))
          }
        } catch (e) {
          clearInterval(pollInterval)
          decomposing.value = false
          console.error('轮询任务状态失败:', e)
        }
      }, 2000)
    }
  } catch (e) {
    decomposing.value = false
    alert('任务分解失败: ' + (e.message || e))
  }
}

const startSummary = async () => {
  if (summarizing.value) return

  try {
    summarizing.value = true
    const res = await projectApi.generateSummary(props.projectId)

    if (res.data?.task_id) {
      // Poll async task
      const taskId = res.data.task_id
      const pollInterval = setInterval(async () => {
        try {
          const statusRes = await asyncTaskApi.getTaskStatus(taskId)
          const status = statusRes.data?.status

          if (status === 'completed') {
            clearInterval(pollInterval)
            summarizing.value = false
            alert('项目总结已生成！')
            await loadData()
          } else if (status === 'failed') {
            clearInterval(pollInterval)
            summarizing.value = false
            alert('项目总结失败: ' + (statusRes.data?.error || '未知错误'))
          }
        } catch (e) {
          clearInterval(pollInterval)
          summarizing.value = false
          console.error('轮询任务状态失败:', e)
        }
      }, 2000)
    }
  } catch (e) {
    summarizing.value = false
    alert('项目总结失败: ' + (e.message || e))
  }
}

const goToTask = (taskId) => { router.push(`/project/${props.projectId}/task/${taskId}`) }

const formatMoney = (v) => v ? '¥' + Number(v).toLocaleString() : '¥0'
const profitClass = (rate) => rate >= 20 ? 'profit-good' : rate >= 0 ? 'profit-ok' : 'profit-bad'
const costClass = (costSummary) => {
  if (!costSummary) return ''
  return costSummary.actual_cost > costSummary.estimated_cost ? 'cost-over' : ''
}

const statusText = (status) => {
  const statusMap = {
    'created': '已创建',
    'graph_building': '构建图谱中',
    'active': '进行中',
    'completed': '已完成',
    'failed': '失败'
  }
  return statusMap[status] || status
}

onMounted(loadData)
</script>

<style scoped>
.dashboard { min-height: 100vh; background: #f5f5f5; }
.dash-header { display: flex; justify-content: space-between; align-items: center; padding: 20px 32px; background: #fff; border-bottom: 1px solid #e8e8e8; }
.header-left { display: flex; align-items: center; gap: 12px; }
.header-left h1 { font-size: 18px; }
.project-meta { display: flex; align-items: center; gap: 8px; margin-top: 4px; }
.project-code { font-size: 12px; color: #888; font-family: monospace; }
.project-status {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 500;
}
.status-created { background: #e3f2fd; color: #1976d2; }
.status-graph_building { background: #fff3e0; color: #f57c00; }
.status-active { background: #e8f5e9; color: #388e3c; }
.status-completed { background: #f3e5f5; color: #7b1fa2; }
.status-failed { background: #ffebee; color: #c62828; }
.btn-back { background: none; border: none; font-size: 18px; cursor: pointer; color: #666; padding: 4px 8px; }
.header-actions { display: flex; gap: 8px; }
.btn-decompose { padding: 8px 20px; background: #1a1a1a; color: #fff; border: none; border-radius: 8px; font-size: 13px; cursor: pointer; }
.btn-decompose:disabled { background: #ccc; cursor: not-allowed; }
.btn-summary { padding: 8px 20px; background: #2e7d32; color: #fff; border: none; border-radius: 8px; font-size: 13px; cursor: pointer; }
.btn-summary:disabled { background: #ccc; cursor: not-allowed; }
.btn-action { padding: 8px 20px; background: #1a1a1a; color: #fff; border: none; border-radius: 8px; font-size: 13px; cursor: pointer; }
.btn-action.secondary { background: #fff; color: #1a1a1a; border: 1px solid #ddd; }
.loading { text-align: center; padding: 80px; }
.spinner { width: 32px; height: 32px; border: 3px solid #e0e0e0; border-top-color: #1a1a1a; border-radius: 50%; animation: spin 0.8s linear infinite; margin: 0 auto; }
@keyframes spin { to { transform: rotate(360deg); } }
.dash-content { max-width: 1400px; margin: 0 auto; padding: 24px 32px; }
.overview-cards { display: grid; grid-template-columns: repeat(5, 1fr); gap: 16px; margin-bottom: 24px; }
.stat-card { background: #fff; border-radius: 12px; padding: 20px; border: 1px solid #e8e8e8; }
.stat-label { font-size: 12px; color: #999; margin-bottom: 8px; }
.stat-value { font-size: 24px; font-weight: 700; }
.stat-hint { font-size: 11px; color: #c62828; margin-top: 4px; }
.cost-over { color: #c62828; }
.profit-good { color: #2e7d32; }
.profit-ok { color: #f57f17; }
.profit-bad { color: #c62828; }
.dash-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.panel { background: #fff; border-radius: 12px; padding: 20px; border: 1px solid #e8e8e8; }
.panel h2 { font-size: 14px; font-weight: 600; margin-bottom: 16px; color: #666; }
.task-panel { grid-column: 1 / -1; }
.member-panel { grid-column: 1 / -1; }
.summary-panel { grid-column: 1 / -1; }
.graph-panel-wrapper { grid-column: 1 / -1; min-height: 400px; }

.summary-content { display: flex; flex-direction: column; gap: 24px; }
.summary-overall { padding: 16px; background: #f5f5f5; border-radius: 8px; }
.summary-overall h3 { font-size: 14px; font-weight: 600; margin-bottom: 8px; color: #333; }
.summary-overall p { font-size: 13px; line-height: 1.6; color: #666; }

.summary-section h3 { font-size: 14px; font-weight: 600; margin-bottom: 12px; color: #333; }
.summary-item { padding: 12px; border-left: 3px solid #e0e0e0; background: #fafafa; border-radius: 4px; margin-bottom: 12px; }
.summary-item.strength { border-left-color: #2e7d32; background: #f1f8f4; }
.summary-item.improvement { border-left-color: #f57f17; background: #fff8e1; }
.summary-item.asset { border-left-color: #1976d2; background: #e3f2fd; }

.item-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.item-header strong { font-size: 13px; color: #333; }
.item-category { font-size: 11px; padding: 2px 8px; background: #fff; border: 1px solid #ddd; border-radius: 4px; color: #666; }

.summary-item p { font-size: 12px; line-height: 1.5; color: #666; margin: 0; }
.summary-item .suggestion { margin-top: 6px; font-style: italic; }
.summary-item .reusability { margin-top: 6px; color: #1976d2; }
</style>
