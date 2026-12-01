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

const visibleMenus = computed(() => menus.filter((m) => !m.adminOnly || isSuperAdmin.value))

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
        <span class="logo-text">数据分类平台</span>
        <span class="logo-sub">Multi-Agent Data Base</span>
      </div>
      <el-menu :default-active="activeMenu" class="menu" @select="(k) => (activeMenu = k)">
        <el-menu-item v-for="m in visibleMenus" :key="m.key" :index="m.key">
          <el-icon><component :is="m.icon" /></el-icon>
          <span>{{ m.label }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-title">
          {{ visibleMenus.find((m) => m.key === activeMenu)?.label || '' }}
        </div>
        <div class="header-user">
          <el-tag size="small" :type="isSuperAdmin ? 'danger' : isAdmin ? 'warning' : 'info'">
            {{ roleLabel }}
          </el-tag>
          <span class="username">{{ user.username }}</span>
          <el-button size="small" @click="logout">登出</el-button>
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
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.layout {
  height: 100vh;
}
.aside {
  border-right: 1px solid var(--el-border-color);
  display: flex;
  flex-direction: column;
}
.logo {
  padding: 20px 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  border-bottom: 1px solid var(--el-border-color);
}
.logo-text {
  font-size: 16px;
  font-weight: 600;
}
.logo-sub {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}
.menu {
  border-right: none;
  flex: 1;
}
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--el-border-color);
  background: #fff;
}
.header-title {
  font-size: 16px;
  font-weight: 600;
}
.header-user {
  display: flex;
  align-items: center;
  gap: 12px;
}
.username {
  font-size: 14px;
}
.main {
  padding: 20px;
  background: var(--el-fill-color-light);
  overflow: auto;
}
</style>
