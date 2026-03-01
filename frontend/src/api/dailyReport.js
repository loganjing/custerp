import service from './index'

export const dailyReportApi = {
  submitReport(projectId, report) {
    return service.post(`/api/daily-report/${projectId}/submit`, report)
  },

  listReports(projectId) {
    return service.get(`/api/daily-report/${projectId}/list`)
  },

  getReport(projectId, reportId) {
    return service.get(`/api/daily-report/${projectId}/${reportId}`)
  },
}
