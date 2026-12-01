<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api.js'
import { canWrite } from '../auth.js'

const agents = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = ref({ agent_id: '', agent_name: '', description: '' })

// 展示 API Key 的弹窗
const keyDialogVisible = ref(false)
const keyInfo = ref({ agent_id: '', api_key: '' })

async function fetchAgents() {
  loading.value = true
  try {
    const { data } = await api.get('/api/agents')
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
      await api.put(`/api/agents/${form.value.agent_id}`, {
        agent_name: form.value.agent_name,
        description: form.value.description
      })
      ElMessage.success('修改成功')
    } else {
      const { data } = await api.post('/api/agents', form.value)
      dialogVisible.value = false
      fetchAgents()
      // 创建成功：展示一次性 api_key
      if (data.api_key) {
        keyInfo.value = { agent_id: data.agent_id, api_key: data.api_key }
        keyDialogVisible.value = true
        ElMessage.success('登记成功，请保存下方 API Key')
      } else {
        ElMessage.success('登记成功')
      }
      return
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
    await api.delete(`/api/agents/${row.agent_id}`)
    ElMessage.success('删除成功')
    fetchAgents()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

async function rotateKey(row) {
  try {
    await ElMessageBox.confirm(
      `重新生成 Agent「${row.agent_name}」的 API Key？旧 Key 将立即失效。`,
      '重置 API Key',
      { type: 'warning' }
    )
    const { data } = await api.post(`/api/agents/${row.agent_id}/rotate-key`)
    keyInfo.value = { agent_id: data.agent_id, api_key: data.api_key }
    keyDialogVisible.value = true
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('重置失败：' + (e.response?.data?.detail || e.message))
  }
}

async function copyKey() {
  try {
    await navigator.clipboard.writeText(keyInfo.value.api_key)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.warning('复制失败，请手动选择复制')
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
          <el-button v-if="canWrite" type="primary" @click="openCreate">登记 Agent</el-button>
        </div>
      </template>
      <el-table :data="agents" v-loading="loading" border stripe>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="agent_id" label="Agent 标识" width="180" />
        <el-table-column prop="agent_name" label="名称" width="180" />
        <el-table-column prop="description" label="说明" min-width="240" show-overflow-tooltip>
          <template #default="{ row }">{{ row.description || '—' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right" v-if="canWrite">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" @click="rotateKey(row)">重置 Key</el-button>
            <el-button size="small" type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑 Agent' : '登记 Agent'" width="480px">
      <el-form :model="form" label-width="100px" class="agent-form">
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

    <!-- API Key 展示弹窗（仅此一次可见） -->
    <el-dialog v-model="keyDialogVisible" title="Agent API Key" width="520px" :close-on-click-modal="false">
      <el-alert
        type="warning"
        :closable="false"
        show-icon
        title="此 Key 仅显示这一次，请立即保存！"
        description="系统只保存 Key 的哈希，关闭后无法再次查看；遗忘可到「重置 Key」重新生成（旧 Key 立即失效）。"
        style="margin-bottom: 16px"
      />
      <el-form label-width="90px">
        <el-form-item label="Agent 标识">
          <el-input :model-value="keyInfo.agent_id" disabled />
        </el-form-item>
        <el-form-item label="API Key">
          <div class="key-row">
            <el-input :model-value="keyInfo.api_key" readonly>
              <template #append>
                <el-button @click="copyKey">复制</el-button>
              </template>
            </el-input>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="keyDialogVisible = false">我已保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 15px;
  font-weight: 500;
}
.key-row {
  width: 100%;
}
.key-row :deep(.el-input__inner) {
  font-family: 'Consolas', 'Courier New', monospace;
  font-size: 13px;
}
.agent-form :deep(.el-form-item__label) {
  white-space: nowrap;
}
</style>
