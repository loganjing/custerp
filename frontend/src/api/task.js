import service from './index'

export const taskApi = {
  listTasks(projectId) {
    return service.get(`/api/task/${projectId}/list`)
  },

  addTask(projectId, task) {
    return service.post(`/api/task/${projectId}/add`, task)
  },

  updateTask(projectId, taskId, data) {
    return service.put(`/api/task/${projectId}/${taskId}`, data)
  },

  deleteTask(projectId, taskId) {
    return service.delete(`/api/task/${projectId}/${taskId}`)
  },

  getTask(projectId, taskId) {
    return service.get(`/api/task/${projectId}/${taskId}`)
  },

  decomposeTasks(projectId) {
    return service.post(`/api/task/${projectId}/decompose`)
  },
}
