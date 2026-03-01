<template>
  <div class="profit-gauge">
    <div class="gauge-display">
      <div class="gauge-circle" :class="profitClass">
        <span class="gauge-value">{{ currentRate.toFixed(1) }}%</span>
        <span class="gauge-label">{{ isActual ? '实际利润率' : '预估利润率' }}</span>
      </div>
    </div>

    <div class="profit-info" v-if="profitSummary">
      <div class="info-row">
        <span>利润率模型</span>
        <span class="model-text">{{ profitSummary.profit_model || '-' }}</span>
      </div>
      <div class="info-row">
        <span>预估利润率</span>
        <span>{{ (profitSummary.estimated_profit_rate || 0).toFixed(1) }}%</span>
      </div>
      <div class="info-row">
        <span>实际利润率</span>
        <span :class="profitClass">{{ (profitSummary.actual_profit_rate || 0).toFixed(1) }}%</span>
      </div>
    </div>

    <div v-if="latestCalc" class="calc-detail">
      <h3>最近计算过程</h3>
      <div class="calc-steps">
        <div v-for="(step, i) in latestCalc.steps" :key="i" class="calc-step">{{ step }}</div>
      </div>
      <div class="calc-trigger">触发: {{ latestCalc.trigger }}</div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ profitSummary: Object, calculations: Array })

const currentRate = computed(() => {
  if (!props.profitSummary) return 0
  return props.profitSummary.actual_profit_rate || props.profitSummary.estimated_profit_rate || 0
})

const isActual = computed(() => props.profitSummary?.actual_profit_rate > 0)

const profitClass = computed(() => {
  const rate = currentRate.value
  if (rate >= 20) return 'good'
  if (rate >= 0) return 'ok'
  return 'bad'
})

const latestCalc = computed(() => {
  if (!props.calculations?.length) return null
  return props.calculations[props.calculations.length - 1]
})
</script>

<style scoped>
.gauge-display { text-align: center; margin-bottom: 20px; }
.gauge-circle { display: inline-flex; flex-direction: column; align-items: center; justify-content: center; width: 120px; height: 120px; border-radius: 50%; border: 4px solid #e0e0e0; }
.gauge-circle.good { border-color: #2e7d32; }
.gauge-circle.ok { border-color: #f57f17; }
.gauge-circle.bad { border-color: #c62828; }
.gauge-value { font-size: 24px; font-weight: 700; }
.gauge-circle.good .gauge-value { color: #2e7d32; }
.gauge-circle.ok .gauge-value { color: #f57f17; }
.gauge-circle.bad .gauge-value { color: #c62828; }
.gauge-label { font-size: 11px; color: #999; }
.profit-info { margin-bottom: 16px; }
.info-row { display: flex; justify-content: space-between; font-size: 13px; padding: 6px 0; border-bottom: 1px solid #f5f5f5; }
.info-row span:first-child { color: #999; }
.model-text { max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.good { color: #2e7d32; }
.ok { color: #f57f17; }
.bad { color: #c62828; }
.calc-detail { background: #f8f8f8; border-radius: 8px; padding: 12px; }
.calc-detail h3 { font-size: 12px; color: #999; margin-bottom: 8px; }
.calc-step { font-size: 12px; color: #666; padding: 2px 0; font-family: monospace; }
.calc-trigger { font-size: 11px; color: #bbb; margin-top: 8px; }
</style>
