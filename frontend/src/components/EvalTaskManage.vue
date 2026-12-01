<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api.js'
import { canWrite } from '../auth.js'

const tasks = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const form = ref({ dataset_id: '', agent_id: '' })
const datasets = ref([])
const agents = ref([])

// 查看结果
const currentTask = ref(null)
const resultsDialogVisible = ref(false)
const results = ref([])

async function fetchTasks() {
  loading.value = true
  try {
    const { data } = await api.get('/api/eval/tasks')
    tasks.value = data
  } catch (e) {
    ElMessage.error('加载失败：' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

async function fetchOptions() {
  try {
    const [d, a] = await Promise.all([
      api.get('/api/eval/datasets'),
      api.get('/api/agents'),
    ])
    datasets.value = d.data
    agents.value = a.data
  } catch (e) { /* ignore */ }
}

function openCreate() {
  form.value = { dataset_id: datasets.value[0]?.dataset_id || '', agent_id: agents.value[0]?.agent_id || '' }
  dialogVisible.value = true
}

async function submit() {
  if (!form.value.dataset_id || !form.value.agent_id) {
    ElMessage.warning('请选择评测集和 Agent')
    return
  }
  try {
    await api.post('/api/eval/tasks', form.value)
    ElMessage.success('评测任务已启动（自动评测中）')
    dialogVisible.value = false
    fetchTasks()
  } catch (e) {
    ElMessage.error('启动失败：' + (e.response?.data?.detail || e.message))
  }
}

async function viewResults(row) {
  currentTask.value = row
  resultsDialogVisible.value = true
  try {
    const { data } = await api.get(`/api/eval/tasks/${row.task_id}/results`)
    results.value = data
  } catch (e) {
    ElMessage.error('加载结果失败')
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm('确认删除该评测任务及其结果吗？', '提示', { type: 'warning' })
    await api.delete(`/api/eval/tasks/${row.task_id}`)
    ElMessage.success('删除成功')
    fetchTasks()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

function exportResults(format) {
  if (!currentTask.value) return
  // 直接触发浏览器下载
  window.open(`/api/eval/tasks/${currentTask.value.task_id}/export?format=${format}`, '_blank')
}

const statusLabel = (s) => ({ pending: '待评测', running: '评测中', done: '已完成', failed: '失败' }[s] || s)
const statusType = (s) => ({ pending: 'info', running: 'warning', done: 'success', failed: 'danger' }[s] || 'info')

onMounted(() => {
  fetchTasks()
  fetchOptions()
})
</script>

<template>
  <div>
    <div class="page-head">
      <h1 class="page-title">评测任务</h1>
      <p class="page-sub">对 Agent 自动评测：多维度打分，结果独立存储，可导出</p>
    </div>

    <el-card class="section" shadow="never">
      <template #header>
        <div class="header">
          <span>任务列表</span>
          <el-button v-if="canWrite" type="primary" @click="openCreate">发起评测</el-button>
        </div>
      </template>
      <el-table :data="tasks" v-loading="loading">
        <el-table-column prop="task_id" label="任务ID" width="160" />
        <el-table-column prop="dataset_id" label="评测集" width="140" />
        <el-table-column prop="agent_id" label="被评测 Agent" width="140" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="statusType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="进度" width="110">
          <template #default="{ row }">{{ row.done }}/{{ row.total }}</template>
        </el-table-column>
        <el-table-column label="平均分" width="90">
          <template #default="{ row }">
            <span class="avg">{{ row.avg_score ?? '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewResults(row)">查看结果</el-button>
            <el-button v-if="canWrite" size="small" type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 发起评测弹窗 -->
    <el-dialog v-model="dialogVisible" title="发起评测" width="480px">
      <el-form :model="form" label-width="100px" class="no-wrap-form">
        <el-form-item label="评测集" required>
          <el-select v-model="form.dataset_id" placeholder="选择评测集" style="width: 100%">
            <el-option v-for="d in datasets" :key="d.dataset_id" :label="d.dataset_name" :value="d.dataset_id" />
          </el-select>
        </el-form-item>
        <el-form-item label="被评测 Agent" required>
          <el-select v-model="form.agent_id" placeholder="选择 Agent" style="width: 100%">
            <el-option v-for="a in agents" :key="a.agent_id" :label="a.agent_name" :value="a.agent_id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">开始评测</el-button>
      </template>
    </el-dialog>

    <!-- 结果查看弹窗 -->
    <el-dialog v-model="resultsDialogVisible" :title="`评测结果 · ${currentTask?.task_id || ''}`" width="860px">
      <div class="toolbar">
        <span class="avg">平均分：{{ currentTask?.avg_score ?? '—' }}</span>
        <span class="count">{{ currentTask?.done }}/{{ currentTask?.total }} 完成</span>
        <div class="spacer" />
        <el-button size="small" @click="exportResults('csv')">导出 CSV</el-button>
        <el-button size="small" @click="exportResults('json')">导出 JSON</el-button>
      </div>
      <el-table :data="results" max-height="460">
        <el-table-column prop="item_id" label="评测项" width="140" />
        <el-table-column prop="total_score" label="总分" width="80">
          <template #default="{ row }">
            <span class="score">{{ row.total_score ?? '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="各维度" min-width="180">
          <template #default="{ row }">
            <span v-if="row.dimensions" class="dims">
              <el-tag
                v-for="(v, k) in row.dimensions"
                :key="k"
                size="small"
                class="dim-tag"
              >{{ k }} {{ v }}</el-tag>
            </span>
            <span v-else>—</span>
          </template>
        </el-table-column>
        <el-table-column prop="comment" label="评语" min-width="180" show-overflow-tooltip />
        <el-table-column prop="agent_answer" label="Agent 回答" min-width="200" show-overflow-tooltip />
      </el-table>
    </el-dialog>
  </div>
</template>

<style scoped>
.page-head { margin-bottom: 22px; }
.page-title { font-size: 19px; font-weight: 500; letter-spacing: -0.2px; margin: 0; color: var(--dmp-ink); }
.page-sub { font-size: 13px; color: var(--dmp-ink-3); margin: 4px 0 0; }
.section { border: 1px solid var(--dmp-line); border-radius: var(--dmp-radius-md); background: var(--dmp-surface); }
.header { display: flex; justify-content: space-between; align-items: center; font-size: 15px; font-weight: 500; }
.toolbar { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }
.spacer { flex: 1; }
.avg { font-size: 14px; font-weight: 500; color: var(--dmp-accent); }
.count { font-size: 12.5px; color: var(--dmp-ink-3); }
.score { font-weight: 500; color: var(--dmp-accent); }
.dims { display: flex; flex-wrap: wrap; gap: 4px; }
.dim-tag { margin: 0; }
.no-wrap-form :deep(.el-form-item__label) { white-space: nowrap; }
</style>
