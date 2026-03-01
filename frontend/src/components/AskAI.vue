<template>
  <div class="ask-ai">
    <button class="ai-fab" @click="open = !open" :class="{ active: open }">AI</button>

    <div class="ai-panel" v-if="open">
      <div class="ai-header">
        <span>AI 助手</span>
        <button class="ai-close" @click="open = false">&times;</button>
      </div>

      <div class="ai-messages" ref="messagesEl">
        <div v-if="messages.length === 0" class="ai-empty">
          试试问我项目相关的问题，比如：
          <div class="ai-suggestions">
            <button v-for="s in suggestions" :key="s" @click="askQuestion(s)">{{ s }}</button>
          </div>
        </div>
        <div v-for="(msg, i) in messages" :key="i" class="ai-msg" :class="msg.role">
          <div class="msg-bubble">{{ msg.content }}</div>
        </div>
        <div v-if="loading" class="ai-msg assistant">
          <div class="msg-bubble typing">思考中...</div>
        </div>
      </div>

      <form class="ai-input" @submit.prevent="askQuestion(input)">
        <input v-model="input" placeholder="输入你的问题..." :disabled="loading" />
        <button type="submit" :disabled="!input.trim() || loading">发送</button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { dashboardApi } from '../api/dashboard'

const props = defineProps({ projectId: String })

const open = ref(false)
const input = ref('')
const loading = ref(false)
const messages = ref([])
const messagesEl = ref(null)

const suggestions = [
  '预估成本是多少？',
  '目前有哪些风险？',
  '项目进度如何？',
]

const scrollToBottom = async () => {
  await nextTick()
  if (messagesEl.value) {
    messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  }
}

const askQuestion = async (question) => {
  if (!question?.trim()) return
  const q = question.trim()
  input.value = ''

  messages.value.push({ role: 'user', content: q })
  scrollToBottom()

  loading.value = true
  try {
    const res = await dashboardApi.askProject(props.projectId, q)
    messages.value.push({ role: 'assistant', content: res.data.answer })
  } catch (e) {
    messages.value.push({ role: 'assistant', content: '抱歉，回答失败：' + (e.message || '未知错误') })
  } finally {
    loading.value = false
    scrollToBottom()
  }
}
</script>

<style scoped>
.ask-ai { position: fixed; bottom: 24px; right: 24px; z-index: 1000; }

.ai-fab {
  width: 48px; height: 48px; border-radius: 50%; background: #1a1a1a; color: #fff;
  border: none; font-size: 14px; font-weight: 700; cursor: pointer;
  box-shadow: 0 4px 12px rgba(0,0,0,0.15); transition: all 0.2s;
}
.ai-fab:hover { transform: scale(1.05); }
.ai-fab.active { background: #555; }

.ai-panel {
  position: absolute; bottom: 60px; right: 0; width: 380px; height: 480px;
  background: #fff; border-radius: 12px; border: 1px solid #e0e0e0;
  box-shadow: 0 8px 32px rgba(0,0,0,0.12);
  display: flex; flex-direction: column; overflow: hidden;
}

.ai-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 16px; border-bottom: 1px solid #eee; font-size: 14px; font-weight: 600;
}
.ai-close { background: none; border: none; font-size: 18px; cursor: pointer; color: #999; }

.ai-messages { flex: 1; overflow-y: auto; padding: 16px; }

.ai-empty { text-align: center; color: #999; font-size: 13px; padding: 20px 0; }
.ai-suggestions { display: flex; flex-direction: column; gap: 8px; margin-top: 12px; }
.ai-suggestions button {
  background: #f5f5f5; border: 1px solid #e8e8e8; border-radius: 8px;
  padding: 8px 12px; font-size: 13px; cursor: pointer; text-align: left; transition: all 0.15s;
}
.ai-suggestions button:hover { background: #eee; }

.ai-msg { margin-bottom: 12px; display: flex; }
.ai-msg.user { justify-content: flex-end; }
.ai-msg.assistant { justify-content: flex-start; }

.msg-bubble {
  max-width: 85%; padding: 10px 14px; border-radius: 12px;
  font-size: 13px; line-height: 1.6; white-space: pre-wrap; word-break: break-word;
}
.ai-msg.user .msg-bubble { background: #1a1a1a; color: #fff; }
.ai-msg.assistant .msg-bubble { background: #f5f5f5; color: #333; }
.msg-bubble.typing { color: #999; font-style: italic; }

.ai-input {
  display: flex; gap: 8px; padding: 12px; border-top: 1px solid #eee;
}
.ai-input input {
  flex: 1; padding: 8px 12px; border: 1px solid #ddd; border-radius: 8px;
  font-size: 13px; outline: none;
}
.ai-input input:focus { border-color: #999; }
.ai-input button {
  padding: 8px 16px; background: #1a1a1a; color: #fff; border: none;
  border-radius: 8px; font-size: 13px; cursor: pointer;
}
.ai-input button:disabled { background: #ccc; cursor: not-allowed; }
</style>
