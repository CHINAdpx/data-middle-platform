<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api.js'
import { canWrite } from '../auth.js'

const datasets = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const form = ref({ dataset_id: '', dataset_name: '', description: '', source_category: '' })

// 当前查看的评测集及其评测项
const currentDataset = ref(null)
const itemsDialogVisible = ref(false)
const items = ref([])
const itemDialogVisible = ref(false)
const itemForm = ref({ item_id: '', question: '', reference: '' })

// 抽数弹窗
const pullDialogVisible = ref(false)
const pullForm = ref({ category_id: '', limit: 20 })
const categories = ref([])

async function fetchDatasets() {
  loading.value = true
  try {
    const { data } = await api.get('/api/eval/datasets')
    datasets.value = data
  } catch (e) {
    ElMessage.error('加载失败：' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

async function fetchCategories() {
  try {
    const { data } = await api.get('/api/categories')
    categories.value = data
  } catch (e) { /* ignore */ }
}

function openCreate() {
  form.value = { dataset_id: '', dataset_name: '', description: '', source_category: '' }
  dialogVisible.value = true
}

async function submit() {
  if (!form.value.dataset_id || !form.value.dataset_name) {
    ElMessage.warning('标识和名称不能为空')
    return
  }
  try {
    await api.post('/api/eval/datasets', form.value)
    ElMessage.success('创建成功')
    dialogVisible.value = false
    fetchDatasets()
  } catch (e) {
    ElMessage.error('创建失败：' + (e.response?.data?.detail || e.message))
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确认删除评测集「${row.dataset_name}」吗？其下评测项也会删除。`, '提示', { type: 'warning' })
    await api.delete(`/api/eval/datasets/${row.dataset_id}`)
    ElMessage.success('删除成功')
    fetchDatasets()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

async function viewItems(row) {
  currentDataset.value = row
  itemsDialogVisible.value = true
  try {
    const { data } = await api.get(`/api/eval/datasets/${row.dataset_id}/items`)
    items.value = data
  } catch (e) {
    ElMessage.error('加载评测项失败')
  }
}

function openAddItem() {
  itemForm.value = { item_id: '', question: '', reference: '' }
  itemDialogVisible.value = true
}

async function submitItem() {
  if (!itemForm.value.item_id || !itemForm.value.question) {
    ElMessage.warning('评测项标识和问题不能为空')
    return
  }
  try {
    await api.post(`/api/eval/datasets/${currentDataset.value.dataset_id}/items`, itemForm.value)
    ElMessage.success('添加成功')
    itemDialogVisible.value = false
    viewItems(currentDataset.value)
  } catch (e) {
    ElMessage.error('添加失败：' + (e.response?.data?.detail || e.message))
  }
}

async function removeItem(row) {
  try {
    await ElMessageBox.confirm('确认删除该评测项吗？', '提示', { type: 'warning' })
    await api.delete(`/api/eval/items/${row.item_id}`)
    ElMessage.success('删除成功')
    viewItems(currentDataset.value)
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

function openPull() {
  pullForm.value = { category_id: categories.value[0]?.category_id || '', limit: 20 }
  pullDialogVisible.value = true
}

async function submitPull() {
  if (!pullForm.value.category_id) {
    ElMessage.warning('请选择分类')
    return
  }
  try {
    const { data } = await api.post(
      `/api/eval/datasets/${currentDataset.value.dataset_id}/pull?category_id=${pullForm.value.category_id}&limit=${pullForm.value.limit}`
    )
    ElMessage.success(`从数据中台抽取了 ${data.pulled} 条数据作为评测项`)
    pullDialogVisible.value = false
    viewItems(currentDataset.value)
  } catch (e) {
    ElMessage.error('抽取失败：' + (e.response?.data?.detail || e.message))
  }
}

onMounted(() => {
  fetchDatasets()
  fetchCategories()
})
</script>

<template>
  <div>
    <div class="page-head">
      <h1 class="page-title">评测集管理</h1>
      <p class="page-sub">准备评测数据：从数据中台抽数，或手动添加评测项</p>
    </div>

    <el-card class="section" shadow="never">
      <template #header>
        <div class="header">
          <span>评测集列表</span>
          <el-button v-if="canWrite" type="primary" @click="openCreate">新建评测集</el-button>
        </div>
      </template>
      <el-table :data="datasets" v-loading="loading">
        <el-table-column prop="dataset_name" label="名称" width="180" />
        <el-table-column prop="dataset_id" label="标识" width="160" />
        <el-table-column prop="source_category" label="来源分类" width="120">
          <template #default="{ row }">{{ row.source_category || '—' }}</template>
        </el-table-column>
        <el-table-column prop="description" label="说明" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewItems(row)">查看评测项</el-button>
            <el-button v-if="canWrite" size="small" type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 评测项查看弹窗 -->
    <el-dialog v-model="itemsDialogVisible" :title="`评测项 · ${currentDataset?.dataset_name || ''}`" width="720px">
      <div class="toolbar">
        <el-button v-if="canWrite" size="small" @click="openAddItem">手动添加评测项</el-button>
        <el-button v-if="canWrite" size="small" type="primary" @click="openPull">从数据中台抽数</el-button>
        <span class="count">共 {{ items.length }} 条</span>
      </div>
      <el-table :data="items" max-height="400">
        <el-table-column prop="item_id" label="标识" width="150" />
        <el-table-column prop="question" label="问题" min-width="260" show-overflow-tooltip />
        <el-table-column prop="source_item_id" label="来源数据" width="120">
          <template #default="{ row }">{{ row.source_item_id || '手动' }}</template>
        </el-table-column>
        <el-table-column v-if="canWrite" label="操作" width="80" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="danger" @click="removeItem(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 新建评测集弹窗 -->
    <el-dialog v-model="dialogVisible" title="新建评测集" width="480px">
      <el-form :model="form" label-width="90px" class="no-wrap-form">
        <el-form-item label="标识" required>
          <el-input v-model="form.dataset_id" placeholder="如 eval_math" />
        </el-form-item>
        <el-form-item label="名称" required>
          <el-input v-model="form.dataset_name" placeholder="如 数学问答评测集" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 手动添加评测项弹窗 -->
    <el-dialog v-model="itemDialogVisible" title="添加评测项" width="560px">
      <el-form :model="itemForm" label-width="90px" class="no-wrap-form">
        <el-form-item label="标识" required>
          <el-input v-model="itemForm.item_id" placeholder="如 q1" />
        </el-form-item>
        <el-form-item label="问题" required>
          <el-input v-model="itemForm.question" type="textarea" :rows="3" placeholder="喂给 Agent 的问题" />
        </el-form-item>
        <el-form-item label="参考答案">
          <el-input v-model="itemForm.reference" type="textarea" :rows="3" placeholder="选填，用于打分对照" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="itemDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitItem">确定</el-button>
      </template>
    </el-dialog>

    <!-- 抽数弹窗 -->
    <el-dialog v-model="pullDialogVisible" title="从数据中台抽数" width="480px">
      <el-form :model="pullForm" label-width="90px" class="no-wrap-form">
        <el-form-item label="来源分类" required>
          <el-select v-model="pullForm.category_id" placeholder="选择分类" style="width: 100%">
            <el-option
              v-for="c in categories"
              :key="c.category_id"
              :label="c.category_name"
              :value="c.category_id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="抽取条数">
          <el-input-number v-model="pullForm.limit" :min="1" :max="100" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pullDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitPull">抽取</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.page-head { margin-bottom: 22px; }
.page-title { font-size: 19px; font-weight: 500; letter-spacing: -0.2px; margin: 0; color: var(--dmp-ink); }
.page-sub { font-size: 13px; color: var(--dmp-ink-3); margin: 4px 0 0; }
.section { border: 1px solid var(--dmp-line); border-radius: var(--dmp-radius-md); background: var(--dmp-surface); }
.header { display: flex; justify-content: space-between; align-items: center; font-size: 15px; font-weight: 500; }
.toolbar { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }
.count { margin-left: auto; font-size: 12.5px; color: var(--dmp-ink-3); }
.no-wrap-form :deep(.el-form-item__label) { white-space: nowrap; }
</style>
