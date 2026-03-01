import service from './index'

export const projectApi = {
  createProject(file) {
    const formData = new FormData()
    formData.append('file', file)
    return service.post('/api/project/create', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
  },

  listProjects(limit = 50) {
    return service.get('/api/project/list', { params: { limit } })
  },

  getProject(projectId) {
    return service.get(`/api/project/${projectId}`)
  },

  deleteProject(projectId) {
    return service.delete(`/api/project/${projectId}`)
  },

  updateProject(projectId, data) {
    return service.put(`/api/project/${projectId}`, data)
  },

  addMember(projectId, member) {
    return service.post(`/api/project/${projectId}/member`, member)
  },

  generateSummary(projectId) {
    return service.post(`/api/project/${projectId}/summary`)
  },
}
