import service from './index'

export const dashboardApi = {
  getOverview(projectId) {
    return service.get(`/api/dashboard/${projectId}/overview`)
  },

  getCostAnalysis(projectId) {
    return service.get(`/api/dashboard/${projectId}/cost-analysis`)
  },

  getMemberStats(projectId) {
    return service.get(`/api/dashboard/${projectId}/members`)
  },

  getGraphData(projectId) {
    return service.get(`/api/dashboard/${projectId}/graph-data`)
  },

  searchGraph(projectId, query, limit = 10) {
    return service.post(`/api/dashboard/${projectId}/graph-search`, { query, limit })
  },

  getRisks(projectId) {
    return service.get(`/api/dashboard/${projectId}/risks`)
  },

  resolveRisk(projectId, riskId) {
    return service.post(`/api/dashboard/${projectId}/risk/${riskId}/resolve`)
  },

  getProfitHistory(projectId) {
    return service.get(`/api/dashboard/${projectId}/profit-history`)
  },

  askProject(projectId, question) {
    return service.post(`/api/dashboard/${projectId}/ask`, { question })
  },
}

export const asyncTaskApi = {
  getTaskStatus(taskId) {
    return service.get(`/api/async-task/${taskId}`)
  },

  listTasks() {
    return service.get('/api/async-task/list')
  },
}
