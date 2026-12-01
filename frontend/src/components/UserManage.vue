<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api.js'

const users = ref([])
const loading = ref(false)

async function loadUsers() {
  loading.value = true
  try {
    const { data } = await api.get('/api/admin/users')
    users.value = data
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载失败')
  } finally {
    loading.value = false
  }
}

async function changeRole(row) {
  try {
    await api.put(`/api/admin/users/${row.username}/role`, null, {
      params: { role: row.role },
    })
    ElMessage.success('角色已更新')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '更新失败')
    loadUsers()
  }
}

async function toggleActive(row) {
  try {
    await api.put(`/api/admin/users/${row.username}/active`, null, {
      params: { is_active: row.is_active },
    })
    ElMessage.success('状态已更新')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '更新失败')
    loadUsers()
  }
}

const roleMap = {
  user: '用户',
  admin: '管理员',
  super_admin: '超级管理员',
}

onMounted(loadUsers)
</script>

<template>
  <div>
    <h2 class="page-title">用户管理（超级管理员）</h2>
    <el-card>
      <el-table :data="users" border stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" width="200" />
        <el-table-column label="角色" width="220">
          <template #default="{ row }">
            <el-select
              v-model="row.role"
              size="small"
              @change="changeRole(row)"
              :disabled="row.username === 'admin'"
            >
              <el-option label="用户" value="user" />
              <el-option label="管理员" value="admin" />
              <el-option label="超级管理员" value="super_admin" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button
              size="small"
              :type="row.is_active ? 'danger' : 'success'"
              :disabled="row.username === 'admin'"
              @click="toggleActive(row)"
            >
              {{ row.is_active ? '禁用' : '启用' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.page-title {
  font-size: 19px;
  font-weight: 500;
  letter-spacing: -0.2px;
  margin: 0 0 20px;
}
</style>
