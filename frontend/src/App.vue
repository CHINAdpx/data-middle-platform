<script setup>
import { ref } from 'vue'
import Dashboard from './components/Dashboard.vue'
import CategoryManage from './components/CategoryManage.vue'
import ItemManage from './components/ItemManage.vue'
import AgentManage from './components/AgentManage.vue'
import GrantManage from './components/GrantManage.vue'
import ApiDoc from './components/ApiDoc.vue'

const activeMenu = ref('dashboard')

const menus = [
  { key: 'dashboard', label: '仪表盘', icon: 'Odometer' },
  { key: 'category', label: '分类管理', icon: 'Folder' },
  { key: 'item', label: '数据条目', icon: 'Document' },
  { key: 'agent', label: 'Agent 管理', icon: 'Cpu' },
  { key: 'grant', label: '授权管理', icon: 'Key' },
  { key: 'api', label: '取数 API', icon: 'Connection' }
]

const current = ref('dashboard')
</script>

<template>
  <el-container class="layout">
    <el-aside width="200px" class="aside">
      <div class="logo">
        <span class="logo-text">数据分类平台</span>
        <span class="logo-sub">Multi-Agent Data Base</span>
      </div>
      <el-menu :default-active="activeMenu" class="menu" @select="(k) => (activeMenu = k)">
        <el-menu-item v-for="m in menus" :key="m.key" :index="m.key">
          <el-icon><component :is="m.icon" /></el-icon>
          <span>{{ m.label }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-main class="main">
      <Dashboard v-if="activeMenu === 'dashboard'" />
      <CategoryManage v-else-if="activeMenu === 'category'" />
      <ItemManage v-else-if="activeMenu === 'item'" />
      <AgentManage v-else-if="activeMenu === 'agent'" />
      <GrantManage v-else-if="activeMenu === 'grant'" />
      <ApiDoc v-else-if="activeMenu === 'api'" />
    </el-main>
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
.main {
  padding: 20px;
  background: var(--el-fill-color-light);
  overflow: auto;
}
</style>
