<template>
  <div class="home">
    <header class="header">
      <div class="header-left">
        <h1 class="logo">CustERP</h1>
        <span class="subtitle">基于知识图谱的项目全生命周期管理</span>
      </div>
      <button class="btn-create" @click="showCreate = true">+ 新建项目</button>
    </header>

    <main class="content">
      <div v-if="loading" class="loading-state">
        <div class="spinner"></div>
        <p>加载项目列表...</p>
      </div>

      <div v-else-if="projects.length === 0" class="empty-state">
        <p>暂无项目，点击右上角创建第一个项目</p>
      </div>

      <div v-else class="project-grid">
        <div
          v-for="p in projects"
          :key="p.project_id"
          class="project-card"
          @click="$router.push(`/project/${p.project_id}`)"
        >
          <div class="card-header">
            <span class="card-code">{{ p.project_code }}</span>
            <span class="card-status" :class="p.status">{{ statusLabel(p.status) }}</span>
          </div>
          <h3 class="card-name">{{ p.name }}</h3>
          <div class="card-info">
            <div class="info-row">
              <span class="info-label">客户</span>
              <span>{{ p.customer_name || '-' }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">项目经理</span>
              <span>{{ p.project_manager || '-' }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">合同金额</span>
              <span>{{ formatMoney(p.contract_amount) }}</span>
            </div>
            <div class="info-row">
              <span class="info-label">利润率</span>
              <span :class="profitClass(p.actual_profit_rate || p.estimated_profit_rate)">
                {{ (p.actual_profit_rate || p.estimated_profit_rate || 0).toFixed(1) }}%
              </span>
            </div>
          </div>
          <div class="card-footer">
            <span class="card-date">{{ (p.created_at || '').substring(0, 10) }}</span>
            <button class="btn-delete" @click.stop="confirmDelete(p)">✕</button>
          </div>
        </div>
      </div>
    </main>

    <!-- 创建项目弹窗 -->
    <div v-if="showCreate" class="modal-overlay" @click.self="showCreate = false">
      <div class="modal">
        <div class="modal-header">
          <h2>新建项目</h2>
          <button class="modal-close" @click="showCreate = false">&times;</button>
        </div>
        <div class="modal-body">
          <p class="upload-hint">上传项目信息文件（支持 txt / md / pdf），系统将自动解析并创建项目。</p>
          <div
            class="upload-area"
            :class="{ dragover: isDragover }"
            @dragover.prevent="isDragover = true"
            @dragleave="isDragover = false"
            @drop.prevent="handleDrop"
            @click="$refs.fileInput.click()"
          >
            <input ref="fileInput" type="file" accept=".txt,.md,.pdf,.markdown" hidden @change="handleFileSelect" />
            <div v-if="!selectedFile" class="upload-placeholder">
              <p>拖拽文件到此处，或点击选择文件</p>
            </div>
            <div v-else class="upload-selected">
              <span class="file-name">{{ selectedFile.name }}</span>
              <button class="btn-clear" @click.stop="selectedFile = null">✕</button>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-cancel" @click="showCreate = false">取消</button>
          <button class="btn-submit" :disabled="!selectedFile || creating" @click="createProject">
            {{ creating ? '解析中...' : '创建项目' }}
          </button>
        </div>
        <ProgressTracker v-if="asyncTaskId" :task-id="asyncTaskId" @completed="onCreateCompleted" @failed="onCreateFailed" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { projectApi } from '../api/project'
import ProgressTracker from '../components/ProgressTracker.vue'

const router = useRouter()
const projects = ref([])
const loading = ref(true)
const showCreate = ref(false)
const selectedFile = ref(null)
const creating = ref(false)
const isDragover = ref(false)
const asyncTaskId = ref(null)

const loadProjects = async () => {
  loading.value = true
  try {
    const res = await projectApi.listProjects()
    projects.value = res.data || []
  } catch (e) {
    console.error('加载项目失败:', e)
  } finally {
    loading.value = false
  }
}

const handleFileSelect = (e) => { selectedFile.value = e.target.files[0] || null }
const handleDrop = (e) => {
  isDragover.value = false
  const file = e.dataTransfer.files[0]
  if (file) selectedFile.value = file
}

const createProject = async () => {
  if (!selectedFile.value) return
  creating.value = true
  try {
    const res = await projectApi.createProject(selectedFile.value)
    if (res.data?.task_id) {
      asyncTaskId.value = res.data.task_id
    }
  } catch (e) {
    alert('创建失败: ' + (e.message || e))
    creating.value = false
  }
}

const onCreateCompleted = async (result) => {
  asyncTaskId.value = null
  creating.value = false
  showCreate.value = false
  selectedFile.value = null
  await loadProjects()
  if (result?.project?.project_id) {
    router.push(`/project/${result.project.project_id}`)
  }
}

const onCreateFailed = (error) => {
  asyncTaskId.value = null
  creating.value = false
  alert('创建失败: ' + error)
}

const confirmDelete = async (p) => {
  if (!confirm(`确定删除项目「${p.name}」？此操作不可恢复。`)) return
  try {
    await projectApi.deleteProject(p.project_id)
    await loadProjects()
  } catch (e) {
    alert('删除失败: ' + (e.message || e))
  }
}

const statusLabel = (s) => ({ created: '已创建', active: '进行中', completed: '已完成', failed: '失败', graph_building: '构建中' }[s] || s)
const formatMoney = (v) => v ? '¥' + Number(v).toLocaleString() : '¥0'
const profitClass = (rate) => rate >= 20 ? 'profit-good' : rate >= 0 ? 'profit-ok' : 'profit-bad'

onMounted(loadProjects)
</script>

<style scoped>
.home { min-height: 100vh; background: #f5f5f5; }
.header { display: flex; justify-content: space-between; align-items: center; padding: 24px 40px; background: #fff; border-bottom: 1px solid #e8e8e8; }
.header-left { display: flex; align-items: baseline; gap: 16px; }
.logo { font-size: 20px; font-weight: 700; }
.subtitle { font-size: 13px; color: #999; }
.btn-create { padding: 10px 24px; background: #1a1a1a; color: #fff; border: none; border-radius: 8px; font-size: 14px; cursor: pointer; }
.btn-create:hover { background: #333; }
.content { max-width: 1200px; margin: 0 auto; padding: 32px 40px; }
.loading-state, .empty-state { text-align: center; padding: 80px 0; color: #999; }
.spinner { width: 32px; height: 32px; border: 3px solid #e0e0e0; border-top-color: #1a1a1a; border-radius: 50%; animation: spin 0.8s linear infinite; margin: 0 auto 16px; }
@keyframes spin { to { transform: rotate(360deg); } }
.project-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 20px; }
.project-card { background: #fff; border: 1px solid #e8e8e8; border-radius: 12px; padding: 20px; cursor: pointer; transition: all 0.2s; }
.project-card:hover { border-color: #ccc; box-shadow: 0 4px 16px rgba(0,0,0,0.06); transform: translateY(-2px); }
.card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.card-code { font-size: 12px; color: #888; font-family: monospace; }
.card-status { font-size: 11px; padding: 3px 10px; border-radius: 12px; font-weight: 500; }
.card-status.active { background: #e8f5e9; color: #2e7d32; }
.card-status.created { background: #e3f2fd; color: #1565c0; }
.card-status.completed { background: #f3e5f5; color: #7b1fa2; }
.card-status.failed { background: #fce4ec; color: #c62828; }
.card-name { font-size: 16px; font-weight: 600; margin-bottom: 16px; line-height: 1.4; }
.card-info { display: flex; flex-direction: column; gap: 8px; }
.info-row { display: flex; justify-content: space-between; font-size: 13px; }
.info-label { color: #999; }
.profit-good { color: #2e7d32; }
.profit-ok { color: #f57f17; }
.profit-bad { color: #c62828; }
.card-footer { display: flex; justify-content: space-between; align-items: center; margin-top: 16px; padding-top: 12px; border-top: 1px solid #f0f0f0; }
.card-date { font-size: 12px; color: #bbb; }
.btn-delete { width: 24px; height: 24px; border: none; background: none; color: #ccc; cursor: pointer; font-size: 14px; border-radius: 4px; }
.btn-delete:hover { background: #fce4ec; color: #c62828; }
.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.4); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.modal { background: #fff; border-radius: 16px; width: 520px; max-width: 90vw; box-shadow: 0 20px 60px rgba(0,0,0,0.15); }
.modal-header { display: flex; justify-content: space-between; align-items: center; padding: 20px 24px; border-bottom: 1px solid #f0f0f0; }
.modal-header h2 { font-size: 18px; font-weight: 600; }
.modal-close { background: none; border: none; font-size: 24px; cursor: pointer; color: #999; }
.modal-body { padding: 24px; }
.upload-hint { font-size: 13px; color: #666; margin-bottom: 16px; line-height: 1.6; }
.upload-area { border: 2px dashed #ddd; border-radius: 12px; padding: 40px; text-align: center; cursor: pointer; transition: all 0.2s; }
.upload-area:hover, .upload-area.dragover { border-color: #1a1a1a; background: #fafafa; }
.upload-placeholder { color: #999; }
.upload-selected { display: flex; align-items: center; justify-content: center; gap: 8px; }
.file-name { font-size: 14px; color: #333; font-weight: 500; }
.btn-clear { background: none; border: none; color: #999; cursor: pointer; font-size: 16px; }
.modal-footer { display: flex; justify-content: flex-end; gap: 12px; padding: 16px 24px; border-top: 1px solid #f0f0f0; }
.btn-cancel { padding: 10px 20px; background: #f5f5f5; border: 1px solid #e0e0e0; border-radius: 8px; cursor: pointer; font-size: 14px; }
.btn-submit { padding: 10px 24px; background: #1a1a1a; color: #fff; border: none; border-radius: 8px; cursor: pointer; font-size: 14px; }
.btn-submit:disabled { background: #ccc; cursor: not-allowed; }
</style>
