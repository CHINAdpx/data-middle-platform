<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api.js'
import { canWrite } from '../auth.js'

const items = ref([])
const categories = ref([])
const loading = ref(false)
const itemFilter = ref('')
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = ref({ item_id: '', category_id: '', item_type: 'structured', tags: '', content: '', content_ref: '' })
const importDialogVisible = ref(false)
const importFile = ref(null)
const importCategory = ref('')
const importLoading = ref(false)

async function fetchItems() {
  loading.value = true
  try {
    const { data } = await api.get('/api/items', { params: { category_id: itemFilter.value || undefined } })
    items.value = data
  } catch (e) {
    ElMessage.error('加载失败：' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

async function fetchCategories() {
  const { data } = await api.get('/api/categories')
  categories.value = data
}

function openCreate() {
  isEdit.value = false
  form.value = { item_id: '', category_id: '', item_type: 'structured', tags: '', content: '', content_ref: '' }
  dialogVisible.value = true
}

function openEdit(row) {
  isEdit.value = true
  form.value = {
    item_id: row.item_id,
    category_id: row.category_id,
    item_type: row.item_type || 'structured',
    tags: row.tags || '',
    content: row.content ? JSON.stringify(row.content, null, 2) : '',
    content_ref: row.content_ref || ''
  }
  dialogVisible.value = true
}

function parseContent() {
  if (!form.value.content.trim()) return null
  try {
    return JSON.parse(form.value.content)
  } catch {
    ElMessage.error('内容字段需为合法 JSON 格式')
    return undefined
  }
}

async function submit() {
  if (!form.value.item_id || !form.value.category_id) {
    ElMessage.warning('条目标识和所属分类不能为空')
    return
  }
  const content = parseContent()
  if (content === undefined) return
  try {
    const payload = {
      category_id: form.value.category_id,
      item_type: form.value.item_type,
      tags: form.value.tags || null,
      content,
      content_ref: form.value.content_ref || null
    }
    if (isEdit.value) {
      await api.put(`/api/items/${form.value.item_id}`, payload)
      ElMessage.success('修改成功')
    } else {
      await api.post('/api/items', { ...payload, item_id: form.value.item_id })
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    fetchItems()
  } catch (e) {
    ElMessage.error('操作失败：' + (e.response?.data?.detail || e.message))
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确认删除数据条目「${row.item_id}」吗？`, '提示', { type: 'warning' })
    await api.delete(`/api/items/${row.item_id}`)
    ElMessage.success('删除成功')
    fetchItems()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

function openImport() {
  importFile.value = null
  importCategory.value = ''
  importDialogVisible.value = true
}

function onFileChange(file) {
  importFile.value = file
}

async function submitImport() {
  if (!importFile.value) {
    ElMessage.warning('请选择文件')
    return
  }
  importLoading.value = true
  try {
    const fd = new FormData()
    fd.append('file', importFile.value)
    const params = importCategory.value ? { category_id: importCategory.value } : {}
    const { data } = await api.post('/api/items/import', fd, { params })
    ElMessage.success(`导入完成：新增 ${data.created} 条，跳过 ${data.skipped} 条`)
    importDialogVisible.value = false
    fetchItems()
  } catch (e) {
    ElMessage.error('导入失败：' + (e.response?.data?.detail || e.message))
  } finally {
    importLoading.value = false
  }
}

function exportItems(format) {
  const params = { format }
  if (itemFilter.value) params.category_id = itemFilter.value
  window.open('/api/items/export?' + new URLSearchParams(params).toString(), '_blank')
}

onMounted(() => {
  fetchItems()
  fetchCategories()
})
</script>

<template>
  <div>
    <el-card>
      <template #header>
        <div class="header">
          <div class="header-left">
            <span>数据条目</span>
            <el-select v-model="itemFilter" placeholder="按分类筛选" clearable style="width: 180px; margin-left: 12px" @change="fetchItems">
              <el-option v-for="c in categories" :key="c.category_id" :label="c.category_name" :value="c.category_id" />
            </el-select>
          </div>
          <div class="header-right">
            <el-button v-if="canWrite" @click="openImport">导入数据</el-button>
            <el-dropdown @command="exportItems" style="margin-left: 10px">
              <el-button>导出数据 ▾</el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="csv">导出为 CSV</el-dropdown-item>
                  <el-dropdown-item command="json">导出为 JSON</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
            <el-button v-if="canWrite" type="primary" style="margin-left: 10px" @click="openCreate">新增数据</el-button>
          </div>
        </div>
      </template>

      <el-table :data="items" v-loading="loading" border stripe>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="item_id" label="条目标识" width="150" show-overflow-tooltip />
        <el-table-column label="所属分类" width="130">
          <template #default="{ row }"><el-tag size="small">{{ row.category_id }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="item_type" label="类型" width="110" />
        <el-table-column prop="tags" label="标签" min-width="120" show-overflow-tooltip>
          <template #default="{ row }">{{ row.tags || '—' }}</template>
        </el-table-column>
        <el-table-column label="内容" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">{{ row.content ? JSON.stringify(row.content) : '—' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right" v-if="canWrite">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑数据' : '新增数据'" width="560px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="条目标识" required>
          <el-input v-model="form.item_id" :disabled="isEdit" placeholder="如 book_001" />
        </el-form-item>
        <el-form-item label="所属分类" required>
          <el-select v-model="form.category_id" placeholder="选择分类" style="width: 100%">
            <el-option v-for="c in categories" :key="c.category_id" :label="`${c.category_name} (${c.category_id})`" :value="c.category_id" />
          </el-select>
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="form.item_type" style="width: 100%">
            <el-option label="结构化数据 (structured)" value="structured" />
            <el-option label="文档 (document)" value="document" />
            <el-option label="其他 (other)" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="标签">
          <el-input v-model="form.tags" placeholder="逗号分隔，如 小说,文学" />
        </el-form-item>
        <el-form-item label="内容(JSON)">
          <el-input v-model="form.content" type="textarea" :rows="5" placeholder='{"title":"...","author":"..."}' />
        </el-form-item>
        <el-form-item label="内容引用">
          <el-input v-model="form.content_ref" placeholder="选填" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="importDialogVisible" title="导入数据" width="500px">
      <el-form label-width="90px">
        <el-form-item label="选择文件">
          <el-upload drag :auto-upload="false" :limit="1" accept=".csv,.json" :on-change="onFileChange" :on-remove="() => (importFile = null)">
            <div class="el-upload__text">拖拽文件到此处，或 <em>点击上传</em></div>
            <template #tip>
              <div class="el-upload__tip">支持 CSV / JSON。CSV 表头：item_id, category_id, item_type, tags, content, content_ref</div>
            </template>
          </el-upload>
        </el-form-item>
        <el-form-item label="统一分类">
          <el-select v-model="importCategory" placeholder="选填，覆盖文件内分类" clearable style="width: 100%">
            <el-option v-for="c in categories" :key="c.category_id" :label="`${c.category_name} (${c.category_id})`" :value="c.category_id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="importDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="importLoading" @click="submitImport">开始导入</el-button>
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
.header-left {
  display: flex;
  align-items: center;
}
.header-right {
  display: flex;
  align-items: center;
}
</style>
