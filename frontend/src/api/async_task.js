import service from './index'

export const asyncTaskApi = {
  getTaskStatus(taskId) {
    return service.get(`/api/async-task/${taskId}`)
  },
}
