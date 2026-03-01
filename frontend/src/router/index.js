import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: Home,
  },
  {
    path: '/project/setup',
    name: 'ProjectSetup',
    component: () => import('../views/ProjectSetup.vue'),
  },
  {
    path: '/project/:projectId',
    name: 'ProjectDashboard',
    component: () => import('../views/ProjectDashboard.vue'),
    props: true,
  },
  {
    path: '/project/:projectId/task/:taskId',
    name: 'TaskDetail',
    component: () => import('../views/TaskDetail.vue'),
    props: true,
  },
  {
    path: '/project/:projectId/report',
    name: 'DailyReportForm',
    component: () => import('../views/DailyReportForm.vue'),
    props: true,
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
