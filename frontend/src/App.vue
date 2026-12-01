<script setup>
import { ref, computed } from 'vue'
import Login from './components/Login.vue'
import Dashboard from './components/Dashboard.vue'
import CategoryManage from './components/CategoryManage.vue'
import ItemManage from './components/ItemManage.vue'
import AgentManage from './components/AgentManage.vue'
import GrantManage from './components/GrantManage.vue'
import ApiDoc from './components/ApiDoc.vue'
import UserManage from './components/UserManage.vue'
import EvalDatasetManage from './components/EvalDatasetManage.vue'
import EvalTaskManage from './components/EvalTaskManage.vue'
import VizDashboard from './components/VizDashboard.vue'

// 从 localStorage 恢复登录态
const token = ref(localStorage.getItem('token') || '')
const userStr = localStorage.getItem('user') || '{}'
let userObj = {}
try {
  userObj = JSON.parse(userStr)
} catch (e) {
  userObj = {}
}
const user = ref(userObj)

const activeMenu = ref('dashboard')
const currentPlatform = ref('data') // data | eval

const isLoggedIn = computed(() => !!token.value)
const role = computed(() => user.value.role || '')
const isAdmin = computed(() => role.value === 'admin' || role.value === 'super_admin')
const isSuperAdmin = computed(() => role.value === 'super_admin')

const roleLabel = computed(() => {
  const map = { user: '用户', admin: '管理员', super_admin: '超级管理员' }
  return map[role.value] || '用户'
})

const menus = [
  { key: 'dashboard', label: '仪表盘', icon: 'Odometer' },
  { key: 'category', label: '分类管理', icon: 'Folder' },
  { key: 'item', label: '数据条目', icon: 'Document' },
  { key: 'agent', label: 'Agent 管理', icon: 'Cpu' },
  { key: 'grant', label: '授权管理', icon: 'Key' },
  { key: 'api', label: '取数 API', icon: 'Connection' },
  { key: 'user', label: '用户管理', icon: 'User', adminOnly: true }
]

const evalMenus = [
  { key: 'eval_dataset', label: '评测集管理', icon: 'Collection' },
  { key: 'eval_task', label: '评测任务', icon: 'DataAnalysis' },
  { key: 'viz', label: '可视化看板', icon: 'PieChart' }
]

const visibleMenus = computed(() => menus.filter((m) => !m.adminOnly || isSuperAdmin.value))

// 分组导航
const menuGroups = computed(() => {
  const groups = [
    { label: '总览', keys: ['dashboard'] },
    { label: '数据', keys: ['category', 'item'] },
    { label: 'Agent', keys: ['agent', 'grant', 'api'] },
    { label: '系统', keys: ['user'] },
  ]
  return groups
    .map((g) => ({
      label: g.label,
      items: g.keys
        .map((k) => menus.find((m) => m.key === k))
        .filter((m) => m && visibleMenus.value.includes(m)),
    }))
    .filter((g) => g.items.length > 0)
})

const evalMenuGroups = computed(() => [
  { label: '评测', items: evalMenus }
])

const currentTitle = computed(() => {
  const all = currentPlatform.value === 'data' ? menus : evalMenus
  return all.find((m) => m.key === activeMenu.value)?.label || ''
})

function switchPlatform(platform) {
  currentPlatform.value = platform
  activeMenu.value = platform === 'data' ? 'dashboard' : 'eval_dataset'
}

function logout() {
  localStorage.removeItem('token')
  localStorage.removeItem('user')
  token.value = ''
  user.value = {}
  window.location.reload()
}
</script>

<template>
  <!-- 未登录：显示登录/注册页 -->
  <Login v-if="!isLoggedIn" />

  <!-- 已登录：主界面 -->
  <el-container v-else class="layout">
    <el-aside width="210px" class="aside">
      <div class="logo">
        <span class="logo-text"><span class="dmp-teeth"><i></i><i></i><i></i></span>数据分类平台</span>
        <span class="logo-sub">Multi-Agent Data Base</span>
      </div>
      <div class="platform-switch">
        <div
          class="platform-item"
          :class="{ active: currentPlatform === 'data' }"
          @click="switchPlatform('data')"
        >数据中台</div>
        <div
          class="platform-item"
          :class="{ active: currentPlatform === 'eval' }"
          @click="switchPlatform('eval')"
        >评测中台</div>
      </div>
      <el-menu v-if="currentPlatform === 'data'" :default-active="activeMenu" class="menu" @select="(k) => (activeMenu = k)">
        <template v-for="g in menuGroups" :key="g.label">
          <div class="menu-group">{{ g.label }}</div>
          <el-menu-item v-for="m in g.items" :key="m.key" :index="m.key">
            <el-icon><component :is="m.icon" /></el-icon>
            <span>{{ m.label }}</span>
          </el-menu-item>
        </template>
      </el-menu>
      <el-menu v-else :default-active="activeMenu" class="menu" @select="(k) => (activeMenu = k)">
        <template v-for="g in evalMenuGroups" :key="g.label">
          <div class="menu-group">{{ g.label }}</div>
          <el-menu-item v-for="m in g.items" :key="m.key" :index="m.key">
            <el-icon><component :is="m.icon" /></el-icon>
            <span>{{ m.label }}</span>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-crumb">工作台 / <b>{{ currentTitle }}</b></div>
        <div class="header-user">
          <el-tag size="small" class="role-tag" :class="isSuperAdmin ? 'is-super' : isAdmin ? 'is-admin' : 'is-user'">
            {{ roleLabel }}
          </el-tag>
          <span class="username">{{ user.username }}</span>
          <div class="avatar">{{ (user.username || 'A').slice(0, 1).toUpperCase() }}</div>
          <el-button size="small" class="logout-btn" @click="logout">登出</el-button>
        </div>
      </el-header>

      <el-main class="main">
        <Dashboard v-if="activeMenu === 'dashboard'" />
        <CategoryManage v-else-if="activeMenu === 'category'" />
        <ItemManage v-else-if="activeMenu === 'item'" />
        <AgentManage v-else-if="activeMenu === 'agent'" />
        <GrantManage v-else-if="activeMenu === 'grant'" />
        <ApiDoc v-else-if="activeMenu === 'api'" />
        <UserManage v-else-if="activeMenu === 'user'" />
        <EvalDatasetManage v-else-if="activeMenu === 'eval_dataset'" />
        <EvalTaskManage v-else-if="activeMenu === 'eval_task'" />
        <VizDashboard v-else-if="activeMenu === 'viz'" />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.layout {
  height: 100vh;
  background: var(--dmp-bg);
}
.aside {
  background: var(--dmp-surface);
  border-right: 1px solid var(--dmp-line);
  display: flex;
  flex-direction: column;
}
.logo {
  padding: 20px 18px;
  display: flex;
  flex-direction: column;
  gap: 3px;
  border-bottom: 1px solid var(--dmp-line);
}
.logo-text {
  font-size: 14px;
  font-weight: 500;
  color: var(--dmp-ink);
  display: flex;
  align-items: center;
  gap: 8px;
}
.logo-sub {
  font-size: 11px;
  color: var(--dmp-ink-3);
  padding-left: 17px;
}
.platform-switch {
  display: flex;
  gap: 4px;
  padding: 12px 12px 4px;
  border-bottom: 1px solid var(--dmp-line);
}
.platform-item {
  flex: 1;
  text-align: center;
  font-size: 12.5px;
  color: var(--dmp-ink-2);
  padding: 7px 0;
  border-radius: 7px;
  cursor: pointer;
  user-select: none;
  transition: background .15s, color .15s;
}
.platform-item:hover {
  background: var(--dmp-surface-2);
  color: var(--dmp-ink);
}
.platform-item.active {
  background: var(--dmp-ink);
  color: #101012;
}
.menu {
  border-right: none;
  flex: 1;
  padding: 10px;
  background: transparent;
}
.menu-group {
  font-size: 11px;
  color: var(--dmp-ink-3);
  padding: 16px 10px 5px;
  user-select: none;
}
.menu :deep(.el-menu-item) {
  height: 34px;
  line-height: 34px;
  border-radius: 7px;
  color: var(--dmp-ink-2);
  margin-bottom: 2px;
}
.menu :deep(.el-menu-item:hover) {
  background: var(--dmp-surface-2);
  color: var(--dmp-ink);
}
.menu :deep(.el-menu-item.is-active) {
  background: var(--dmp-ink);
  color: #101012;
}
.menu :deep(.el-menu-item.is-active .el-icon) {
  color: var(--dmp-accent);
}
.menu :deep(.el-icon) {
  color: var(--dmp-ink-3);
}
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--dmp-line);
  background: var(--dmp-surface);
}
.header-crumb {
  font-size: 12px;
  color: var(--dmp-ink-3);
}
.header-crumb b {
  color: var(--dmp-ink);
  font-weight: 500;
}
.header-user {
  display: flex;
  align-items: center;
  gap: 12px;
}
.role-tag {
  border: 1px solid var(--dmp-line);
  background: var(--dmp-surface-2);
  color: var(--dmp-ink-2);
}
.role-tag.is-super {
  background: var(--dmp-accent-soft);
  color: var(--dmp-accent);
  border-color: transparent;
}
.role-tag.is-admin {
  background: var(--dmp-surface-3);
  color: var(--dmp-warning);
  border-color: transparent;
}
.username {
  font-size: 13.5px;
  color: var(--dmp-ink);
}
.avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--dmp-accent);
  color: #101012;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 500;
}
.logout-btn {
  border: 1px solid var(--dmp-line);
  background: transparent;
  color: var(--dmp-ink-2);
}
.logout-btn:hover {
  background: var(--dmp-surface-2);
  color: var(--dmp-ink);
}
.main {
  padding: 28px;
  background: var(--dmp-bg);
  overflow: auto;
}
</style>
