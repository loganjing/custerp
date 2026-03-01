<template>
  <div class="setup">
    <header class="setup-header">
      <button class="btn-back" @click="$router.push('/')">&larr; 返回</button>
      <h1>新建项目</h1>
    </header>
    <div class="setup-body">
      <div class="step-indicator">
        <div class="step" :class="{ active: step === 1, done: step > 1 }">1. 上传文件</div>
        <div class="step" :class="{ active: step === 2, done: step > 2 }">2. 解析中</div>
        <div class="step" :class="{ active: step === 3 }">3. 完成</div>
      </div>

      <div v-if="step === 1" class="upload-step">
        <p>上传项目信息文件（支持 txt / md / pdf），系统将使用 AI 自动解析项目信息。</p>
        <div
          class="upload-area"
          :class="{ dragover: isDragover }"
          @dragover.prevent="isDragover = true"
          @dragleave="isDragover = false"
          @drop.prevent="handleDrop"
          @click="$refs.fileInput.click()"
        >
          <input ref="fileInput" type="file" accept=".txt,.md,.pdf,.markdown" hidden @change="handleFileSelect" />
          <div v-if="!selectedFile">
            <p>拖拽文件到此处，或点击选择</p>
          </div>
          <div v-else class="selected-file">
            <span>{{ selectedFile.name }}</span>
            <button @click.stop="selectedFile = null">✕</button>
          </div>
        </div>
        <button class="btn-primary" :disabled="!selectedFile" @click="startCreate">开始创建</button>
      </div>

      <div v-if="step === 2" class="progress-step">
        <ProgressTracker v-if="asyncTaskId" :task-id="asyncTaskId" @completed="onCompleted" @failed="onFailed" />
        <p v-else>提交中...</p>
      </div>

      <div v-if="step === 3" class="done-step">
        <h2>项目创建成功</h2>
        <p>{{ projectName }}</p>
        <button class="btn-primary" @click="goToDashboard">进入项目看板</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { projectApi } from '../api/project'
import ProgressTracker from '../components/ProgressTracker.vue'

const router = useRouter()
const step = ref(1)
const selectedFile = ref(null)
const isDragover = ref(false)
const asyncTaskId = ref(null)
const projectId = ref(null)
const projectName = ref('')

const handleFileSelect = (e) => { selectedFile.value = e.target.files[0] || null }
const handleDrop = (e) => {
  isDragover.value = false
  selectedFile.value = e.dataTransfer.files[0] || null
}

const startCreate = async () => {
  if (!selectedFile.value) return
  step.value = 2
  try {
    const res = await projectApi.createProject(selectedFile.value)
    if (res.data?.task_id) {
      asyncTaskId.value = res.data.task_id
    }
  } catch (e) {
    alert('创建失败: ' + (e.message || e))
    step.value = 1
  }
}

const onCompleted = (result) => {
  projectId.value = result?.project?.project_id
  projectName.value = result?.project?.name || '未命名项目'
  step.value = 3
}

const onFailed = (error) => {
  alert('创建失败: ' + error)
  step.value = 1
  asyncTaskId.value = null
}

const goToDashboard = () => {
  if (projectId.value) router.push(`/project/${projectId.value}`)
  else router.push('/')
}
</script>

<style scoped>
.setup { min-height: 100vh; background: #f5f5f5; }
.setup-header { display: flex; align-items: center; gap: 16px; padding: 24px 40px; background: #fff; border-bottom: 1px solid #e8e8e8; }
.setup-header h1 { font-size: 18px; }
.btn-back { background: none; border: none; font-size: 16px; cursor: pointer; color: #666; }
.setup-body { max-width: 600px; margin: 40px auto; padding: 0 20px; }
.step-indicator { display: flex; gap: 8px; margin-bottom: 32px; }
.step { flex: 1; text-align: center; padding: 12px; background: #e8e8e8; border-radius: 8px; font-size: 13px; color: #999; }
.step.active { background: #1a1a1a; color: #fff; }
.step.done { background: #e8f5e9; color: #2e7d32; }
.upload-step p { color: #666; margin-bottom: 20px; line-height: 1.6; }
.upload-area { border: 2px dashed #ddd; border-radius: 12px; padding: 60px; text-align: center; cursor: pointer; margin-bottom: 24px; transition: all 0.2s; color: #999; }
.upload-area:hover, .upload-area.dragover { border-color: #1a1a1a; background: #fafafa; }
.selected-file { display: flex; align-items: center; justify-content: center; gap: 8px; }
.selected-file button { background: none; border: none; cursor: pointer; color: #999; }
.btn-primary { display: block; width: 100%; padding: 14px; background: #1a1a1a; color: #fff; border: none; border-radius: 8px; font-size: 15px; cursor: pointer; }
.btn-primary:disabled { background: #ccc; cursor: not-allowed; }
.progress-step { text-align: center; padding: 40px 0; }
.done-step { text-align: center; padding: 40px 0; }
.done-step h2 { margin-bottom: 12px; color: #2e7d32; }
.done-step p { margin-bottom: 24px; color: #666; }
</style>
