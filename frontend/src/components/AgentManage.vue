<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'

const agents = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = ref({ agent_id: '', agent_name: '', description: '' })

async function fetchAgents() {
  loading.value = true
  try {
    const { data } = await axios.get('/api/agents')
    agents.value = data
  } catch (e) {
    ElMessage.error('加载失败：' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

function openCreate() {
  isEdit.value = false
  form.value = { agent_id: '', agent_name: '', description: '' }
  dialogVisible.value = true
}

function openEdit(row) {
  isEdit.value = true
  form.value = { agent_id: row.agent_id, agent_name: row.agent_name, description: row.description || '' }
  dialogVisible.value = true
}

async function submit() {
  if (!form.value.agent_id || !form.value.agent_name) {
    ElMessage.warning('Agent 标识和名称不能为空')
    return
  }
  try {
    if (isEdit.value) {
      await axios.put(`/api/agents/${form.value.agent_id}`, {
        agent_name: form.value.agent_name,
        description: form.value.description
      })
      ElMessage.success('修改成功')
    } else {
      await axios.post('/api/agents', form.value)
      ElMessage.success('登记成功')
    }
    dialogVisible.value = false
    fetchAgents()
  } catch (e) {
    ElMessage.error('操作失败：' + (e.response?.data?.detail || e.message))
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确认删除 Agent「${row.agent_name}」吗？其授权关系也将删除。`, '提示', { type: 'warning' })
    await axios.delete(`/api/agents/${row.agent_id}`)
    ElMessage.success('删除成功')
    fetchAgents()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

onMounted(fetchAgents)
</script>

<template>
  <div>
    <el-card>
      <template #header>
        <div class="header">
          <span>Agent 管理</span>
          <el-button type="primary" @click="openCreate">登记 Agent</el-button>
        </div>
      </template>
      <el-table :data="agents" v-loading="loading" border stripe>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="agent_id" label="Agent 标识" width="180" />
        <el-table-column prop="agent_name" label="名称" width="180" />
        <el-table-column prop="description" label="说明" min-width="240" show-overflow-tooltip>
          <template #default="{ row }">{{ row.description || '—' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑 Agent' : '登记 Agent'" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="Agent 标识" required>
          <el-input v-model="form.agent_id" :disabled="isEdit" placeholder="如 library_agent" />
        </el-form-item>
        <el-form-item label="名称" required>
          <el-input v-model="form.agent_name" placeholder="如 图书馆 Agent" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="Agent 用途说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 16px;
  font-weight: 600;
}
</style>
