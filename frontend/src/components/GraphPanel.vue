<template>
  <div class="graph-panel" ref="containerRef">
    <div v-if="loading" class="graph-loading">
      <div class="spinner"></div>
      <p>加载图谱数据...</p>
    </div>
    <div v-else-if="!graphData || !graphData.nodes || graphData.nodes.length === 0" class="graph-empty">
      <p>图谱尚未构建</p>
    </div>
    <template v-else>
      <div class="graph-toolbar">
        <label class="toggle-label">
          <input type="checkbox" v-model="showEdgeLabels" @change="toggleEdgeLabels" />
          显示关系标签
        </label>
      </div>
      <div class="graph-body">
        <svg ref="svgRef" class="graph-svg"></svg>
        <!-- 详情面板 -->
        <transition name="slide">
          <div v-if="selectedItem" class="detail-panel">
            <div class="detail-header">
              <div class="detail-title-row">
                <span class="detail-type-badge" :style="{ background: selectedItem._color || '#999' }">
                  {{ selectedItem._typeLabel }}
                </span>
                <span class="detail-name">{{ selectedItem._displayName }}</span>
              </div>
              <button class="detail-close" @click="selectedItem = null">&times;</button>
            </div>
            <div class="detail-body">
              <!-- 基本信息 -->
              <div class="detail-section">
                <div class="detail-section-title">基本信息</div>
                <div class="detail-row" v-if="selectedItem.id">
                  <span class="detail-key">ID</span>
                  <span class="detail-val">{{ selectedItem.id }}</span>
                </div>
                <div class="detail-row" v-if="selectedItem.created_at">
                  <span class="detail-key">创建时间</span>
                  <span class="detail-val">{{ selectedItem.created_at }}</span>
                </div>
              </div>
              <!-- 节点属性 -->
              <div class="detail-section" v-if="selectedItem._kind === 'node' && selectedItem.attributes && Object.keys(selectedItem.attributes).length">
                <div class="detail-section-title">属性</div>
                <div class="detail-row" v-for="(v, k) in selectedItem.attributes" :key="k">
                  <span class="detail-key">{{ k }}</span>
                  <span class="detail-val">{{ v }}</span>
                </div>
              </div>
              <!-- 边的端点 -->
              <div class="detail-section" v-if="selectedItem._kind === 'edge'">
                <div class="detail-section-title">关系端点</div>
                <div class="detail-row">
                  <span class="detail-key">起点</span>
                  <span class="detail-val">{{ selectedItem.source_node_name }}</span>
                </div>
                <div class="detail-row">
                  <span class="detail-key">终点</span>
                  <span class="detail-val">{{ selectedItem.target_node_name }}</span>
                </div>
                <div class="detail-row" v-if="selectedItem.fact">
                  <span class="detail-key">描述</span>
                  <span class="detail-val">{{ selectedItem.fact }}</span>
                </div>
              </div>
              <!-- 关联关系（节点） -->
              <div class="detail-section" v-if="selectedItem._kind === 'node' && selectedItem._relations?.length">
                <div class="detail-section-title">关联关系 ({{ selectedItem._relations.length }})</div>
                <div class="detail-relation" v-for="(rel, i) in selectedItem._relations" :key="i">
                  <span class="relation-type">{{ rel.type }}</span>
                  <span class="relation-arrow">→</span>
                  <span class="relation-target">{{ rel.targetName }}</span>
                </div>
              </div>
            </div>
          </div>
        </transition>
      </div>
      <div class="graph-legend">
        <span v-for="t in entityTypes" :key="t" class="legend-item">
          <span class="legend-dot" :style="{ background: colorMap[t] || '#999' }"></span>
          {{ t }}
        </span>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import * as d3 from 'd3'

const props = defineProps({ graphData: Object, loading: Boolean })

const svgRef = ref(null)
const containerRef = ref(null)
const selectedItem = ref(null)
const showEdgeLabels = ref(false)
let simulation = null
let linkLabelSelection = null
// D3 selections for filtering
let nodeSelection = null
let nodeLabelSelection = null
let linkSelection = null
let allEdges = null

const TYPE_COLORS = {
  Project: '#1565c0',
  Person: '#2e7d32',
  Product: '#7b1fa2',
  Task: '#e65100',
  DailyReport: '#00838f',
  Risk: '#c62828',
  Customer: '#4527a0',
  ProfitModel: '#f57f17',
}

const colorMap = TYPE_COLORS

const entityTypes = computed(() => {
  if (!props.graphData?.nodes) return []
  const types = new Set()
  props.graphData.nodes.forEach(n => {
    const type = n.type || n.labels?.[0]
    if (type && type !== 'Entity' && type !== 'Node') types.add(type)
  })
  return [...types]
})

const getNodeColor = (node) => {
  const type = node.type || node.labels?.[0] || 'Unknown'
  return TYPE_COLORS[type] || '#999'
}

// 构建节点的关联关系列表
const getNodeRelations = (nodeId, edges) => {
  const relations = []
  for (const e of edges) {
    const srcId = typeof e.source === 'object' ? e.source.id : e.source
    const tgtId = typeof e.target === 'object' ? e.target.id : e.target
    if (srcId === nodeId) {
      relations.push({ type: e.type, targetName: e.target_node_name || tgtId, direction: 'out' })
    } else if (tgtId === nodeId) {
      relations.push({ type: e.type, targetName: e.source_node_name || srcId, direction: 'in' })
    }
  }
  return relations
}

const onNodeClick = (event, d, edges) => {
  event.stopPropagation()
  selectedItem.value = {
    ...d,
    _kind: 'node',
    _typeLabel: d.type,
    _displayName: d.name,
    _color: getNodeColor(d),
    _relations: getNodeRelations(d.id, edges),
  }
  // Filter: show only this node and its connected neighbors
  highlightConnected(d.id)
}

const onEdgeClick = (event, d) => {
  event.stopPropagation()
  selectedItem.value = {
    ...d,
    _kind: 'edge',
    _typeLabel: d.type,
    _displayName: d.type,
    _color: '#666',
  }
}

// Highlight only the clicked node and its direct neighbors
const highlightConnected = (nodeId) => {
  if (!nodeSelection || !linkSelection || !allEdges) return

  // Find connected node IDs
  const connectedIds = new Set([nodeId])
  for (const e of allEdges) {
    const srcId = typeof e.source === 'object' ? e.source.id : e.source
    const tgtId = typeof e.target === 'object' ? e.target.id : e.target
    if (srcId === nodeId) connectedIds.add(tgtId)
    if (tgtId === nodeId) connectedIds.add(srcId)
  }

  // Dim non-connected nodes
  nodeSelection
    .attr('opacity', d => connectedIds.has(d.id) ? 1 : 0.1)
    .attr('pointer-events', d => connectedIds.has(d.id) ? 'all' : 'none')
  nodeLabelSelection
    .attr('opacity', d => connectedIds.has(d.id) ? 1 : 0.1)

  // Dim non-connected edges
  linkSelection
    .attr('opacity', e => {
      const srcId = typeof e.source === 'object' ? e.source.id : e.source
      const tgtId = typeof e.target === 'object' ? e.target.id : e.target
      return (srcId === nodeId || tgtId === nodeId) ? 1 : 0.05
    })
  linkLabelSelection
    .attr('opacity', e => {
      const srcId = typeof e.source === 'object' ? e.source.id : e.source
      const tgtId = typeof e.target === 'object' ? e.target.id : e.target
      return (srcId === nodeId || tgtId === nodeId) ? 1 : 0.05
    })
}

// Restore all nodes and edges to full visibility
const restoreAll = () => {
  if (!nodeSelection || !linkSelection) return
  nodeSelection.attr('opacity', 1).attr('pointer-events', 'all')
  nodeLabelSelection.attr('opacity', 1)
  linkSelection.attr('opacity', 0.7)
  linkLabelSelection.attr('opacity', 1)
}

const renderGraph = () => {
  if (!svgRef.value || !containerRef.value || !props.graphData?.nodes?.length) {
    return
  }

  const container = containerRef.value
  const width = container.clientWidth || 800
  const height = Math.max(450, (container.clientHeight || 500) - 40)

  const svg = d3.select(svgRef.value)
  svg.selectAll('*').remove()
  svg.attr('width', width).attr('height', height)

  // 箭头 marker
  svg.append('defs').append('marker')
    .attr('id', 'arrowhead')
    .attr('viewBox', '0 -5 10 10')
    .attr('refX', 20).attr('refY', 0)
    .attr('markerWidth', 6).attr('markerHeight', 6)
    .attr('orient', 'auto')
    .append('path').attr('d', 'M0,-5L10,0L0,5').attr('fill', '#bbb')

  const g = svg.append('g')

  // Zoom
  const zoom = d3.zoom().scaleExtent([0.1, 4]).on('zoom', (event) => {
    g.attr('transform', event.transform)
  })
  svg.call(zoom)

  // 点击空白处关闭详情并恢复所有节点
  svg.on('click', () => { selectedItem.value = null; restoreAll() })

  const nodes = props.graphData.nodes.map(n => ({
    ...n,
    id: n.id || n.uuid,
    type: n.type || n.labels?.[0] || 'Unknown'
  }))
  const nodeIds = new Set(nodes.map(n => n.id))
  const edges = props.graphData.edges
    .filter(e => nodeIds.has(e.source_node_uuid) && nodeIds.has(e.target_node_uuid))
    .map(e => ({
      ...e,
      source: e.source_node_uuid,
      target: e.target_node_uuid,
      type: e.type || e.fact_type || e.name || 'RELATES_TO'
    }))

  // Links
  linkSelection = g.append('g').selectAll('line').data(edges).join('line')
    .attr('stroke', '#ccc').attr('stroke-width', 1.5).attr('stroke-opacity', 0.7)
    .attr('marker-end', 'url(#arrowhead)')
    .style('cursor', 'pointer')
    .on('click', (event, d) => onEdgeClick(event, d))
  const link = linkSelection

  // Link labels
  linkLabelSelection = g.append('g').selectAll('text').data(edges).join('text')
    .text(d => d.type || '')
    .attr('font-size', 8)
    .attr('fill', '#aaa')
    .attr('text-anchor', 'middle')
    .attr('pointer-events', 'none')
    .attr('display', showEdgeLabels.value ? null : 'none')

  // Nodes
  nodeSelection = g.append('g').selectAll('circle').data(nodes).join('circle')
    .attr('r', d => {
      if (d.type === 'Project') return 18
      if (d.type === 'Task' || d.type === 'Person') return 12
      return 9
    })
    .attr('fill', d => getNodeColor(d))
    .attr('stroke', '#fff').attr('stroke-width', 2)
    .style('cursor', 'pointer')
    .on('click', (event, d) => onNodeClick(event, d, edges))
    .call(d3.drag()
      .on('start', (event, d) => { if (!event.active) simulation.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y })
      .on('drag', (event, d) => { d.fx = event.x; d.fy = event.y })
      .on('end', (event, d) => { if (!event.active) simulation.alphaTarget(0); d.fx = null; d.fy = null })
    )
  const node = nodeSelection

  // Node labels
  nodeLabelSelection = g.append('g').selectAll('text').data(nodes).join('text')
    .text(d => {
      const name = d.name || ''
      return name.length > 6 ? name.slice(0, 6) + '…' : name
    })
    .attr('font-size', 11).attr('fill', '#333').attr('font-weight', d => d.type === 'Project' ? '600' : '400')
    .attr('dx', d => d.type === 'Project' ? 22 : 16).attr('dy', 4)
    .attr('pointer-events', 'none')
  const nodeLabel = nodeLabelSelection

  // Store edges reference for filtering
  allEdges = edges

  // Simulation
  simulation = d3.forceSimulation(nodes)
    .force('link', d3.forceLink(edges).id(d => d.id).distance(100))
    .force('charge', d3.forceManyBody().strength(-300))
    .force('center', d3.forceCenter(width / 2, height / 2))
    .force('collision', d3.forceCollide().radius(30))
    .on('tick', () => {
      link.attr('x1', d => d.source.x).attr('y1', d => d.source.y).attr('x2', d => d.target.x).attr('y2', d => d.target.y)
      linkLabelSelection.attr('x', d => (d.source.x + d.target.x) / 2).attr('y', d => (d.source.y + d.target.y) / 2)
      node.attr('cx', d => d.x).attr('cy', d => d.y)
      nodeLabel.attr('x', d => d.x).attr('y', d => d.y)
    })

  // 高亮交互
  node.on('mouseover', function (event, d) {
    d3.select(this).attr('stroke', '#333').attr('stroke-width', 3)
    link.attr('stroke', e => {
      const srcId = typeof e.source === 'object' ? e.source.id : e.source
      const tgtId = typeof e.target === 'object' ? e.target.id : e.target
      return (srcId === d.id || tgtId === d.id) ? '#666' : '#ccc'
    }).attr('stroke-width', e => {
      const srcId = typeof e.source === 'object' ? e.source.id : e.source
      const tgtId = typeof e.target === 'object' ? e.target.id : e.target
      return (srcId === d.id || tgtId === d.id) ? 2.5 : 1.5
    })
  }).on('mouseout', function () {
    d3.select(this).attr('stroke', '#fff').attr('stroke-width', 2)
    link.attr('stroke', '#ccc').attr('stroke-width', 1.5)
  })
}

const toggleEdgeLabels = () => {
  if (linkLabelSelection) {
    linkLabelSelection.attr('display', showEdgeLabels.value ? null : 'none')
  }
}

watch(() => props.graphData, (val) => {
  if (val?.nodes?.length) {
    setTimeout(() => { renderGraph() }, 100)
  }
}, { deep: true })

onMounted(() => {
  if (props.graphData?.nodes?.length) {
    nextTick(renderGraph)
  }
})
onUnmounted(() => { if (simulation) simulation.stop() })
</script>

<style scoped>
.graph-panel { position: relative; width: 100%; min-height: 450px; }
.graph-loading, .graph-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 300px; color: #999; }
.spinner { width: 24px; height: 24px; border: 3px solid #e0e0e0; border-top-color: #1a1a1a; border-radius: 50%; animation: spin 0.8s linear infinite; margin-bottom: 12px; }
@keyframes spin { to { transform: rotate(360deg); } }
.graph-body { position: relative; width: 100%; min-height: 450px; }
.graph-toolbar { display: flex; align-items: center; gap: 12px; padding: 6px 4px; }
.toggle-label { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #666; cursor: pointer; user-select: none; }
.toggle-label input { cursor: pointer; }
.graph-svg { width: 100%; height: 450px; background: #fafafa; border-radius: 8px; }
.graph-legend { display: flex; flex-wrap: wrap; gap: 8px; padding: 8px 4px; }
.legend-item { display: flex; align-items: center; gap: 4px; font-size: 11px; color: #666; }
.legend-dot { width: 8px; height: 8px; border-radius: 50%; }

/* 详情面板 */
.detail-panel { position: absolute; top: 0; right: 0; width: 320px; height: 450px; background: #fff; border-left: 1px solid #e0e0e0; border-radius: 0 8px 8px 0; overflow-y: auto; box-shadow: -2px 0 12px rgba(0,0,0,0.08); z-index: 10; }
.detail-header { display: flex; justify-content: space-between; align-items: center; padding: 14px 16px; border-bottom: 1px solid #f0f0f0; background: #fafafa; }
.detail-title-row { display: flex; align-items: center; gap: 8px; min-width: 0; }
.detail-type-badge { color: #fff; font-size: 11px; padding: 2px 8px; border-radius: 10px; white-space: nowrap; }
.detail-name { font-size: 14px; font-weight: 600; color: #1a1a1a; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.detail-close { background: none; border: none; font-size: 20px; cursor: pointer; color: #999; padding: 0 4px; }
.detail-body { padding: 12px 16px; }
.detail-section { margin-bottom: 16px; }
.detail-section-title { font-size: 12px; font-weight: 600; color: #999; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.5px; }
.detail-row { display: flex; gap: 8px; padding: 4px 0; font-size: 13px; line-height: 1.5; }
.detail-key { color: #999; min-width: 70px; flex-shrink: 0; }
.detail-val { color: #333; word-break: break-all; }
.detail-relation { display: flex; align-items: center; gap: 6px; padding: 4px 0; font-size: 12px; }
.relation-type { background: #f0f0f0; padding: 2px 6px; border-radius: 4px; color: #666; font-size: 11px; }
.relation-arrow { color: #ccc; }
.relation-target { color: #333; }

/* 过渡动画 */
.slide-enter-active, .slide-leave-active { transition: transform 0.2s ease, opacity 0.2s ease; }
.slide-enter-from, .slide-leave-to { transform: translateX(20px); opacity: 0; }
</style>
