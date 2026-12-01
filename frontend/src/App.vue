<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'

const activeTab = ref('categories')

/* ==================== 分类管理 ==================== */
const categories = ref([])
const catLoading = ref(false)
const catDialogVisible = ref(false)
const isEditCat = ref(false)
const catForm = ref({ category_id: '', category_name: '', description: '', parent_id: '' })

async function fetchCategories() {
  catLoading.value = true
  try {
    const { data } = await axios.get('/api/categories')
    categories.value = data
  } catch (e) {
    ElMessage.error('加载分类失败：' + (e.response?.data?.detail || e.message))
  } finally {
    catLoading.value = false
  }
}

function openCreateCat() {
  isEditCat.value = false
  catForm.value = { category_id: '', category_name: '', description: '', parent_id: '' }
  catDialogVisible.value = true
}

function openEditCat(row) {
  isEditCat.value = true
  catForm.value = {
    category_id: row.category_id,
    category_name: row.category_name,
    description: row.description || '',
    parent_id: row.parent_id || ''
  }
  catDialogVisible.value = true
}

async function submitCat() {
  if (!catForm.value.category_id || !catForm.value.category_name) {
    ElMessage.warning('分类标识和名称不能为空')
    return
  }
  try {
    if (isEditCat.value) {
      await axios.put(`/api/categories/${catForm.value.category_id}`, {
        category_name: catForm.value.category_name,
        description: catForm.value.description,
        parent_id: catForm.value.parent_id || null
      })
      ElMessage.success('修改成功')
    } else {
      await axios.post('/api/categories', catForm.value)
      ElMessage.success('新增成功')
    }
    catDialogVisible.value = false
    fetchCategories()
  } catch (e) {
    ElMessage.error('操作失败：' + (e.response?.data?.detail || e.message))
  }
}

async function removeCat(row) {
  try {
    await ElMessageBox.confirm(`确认删除分类「${row.category_name}」吗？该分类下的数据条目不会被删除。`, '提示', { type: 'warning' })
    await axios.delete(`/api/categories/${row.category_id}`)
    ElMessage.success('删除成功')
    fetchCategories()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败：' + (e.response?.data?.detail || e.message))
    }
  }
}

/* ==================== 数据条目管理 ==================== */
const items = ref([])
const itemLoading = ref(false)
const itemDialogVisible = ref(false)
const isEditItem = ref(false)
const itemForm = ref({ item_id: '', category_id: '', item_type: 'structured', tags: '', content_ref: '' })
const itemFilter = ref('')
const importDialogVisible = ref(false)
const importFile = ref(null)
const importCategory = ref('')
const importLoading = ref(false)

async function fetchItems() {
  itemLoading.value = true
  try {
    const { data } = await axios.get('/api/items', { params: { category_id: itemFilter.value || undefined } })
    items.value = data
  } catch (e) {
    ElMessage.error('加载数据失败：' + (e.response?.data?.detail || e.message))
  } finally {
    itemLoading.value = false
  }
}

function openCreateItem() {
  isEditItem.value = false
  itemForm.value = { item_id: '', category_id: '', item_type: 'structured', tags: '', content_ref: '' }
  itemDialogVisible.value = true
}

function openEditItem(row) {
  isEditItem.value = true
  itemForm.value = {
    item_id: row.item_id,
    category_id: row.category_id,
    item_type: row.item_type || 'structured',
    tags: row.tags || '',
    content_ref: row.content_ref || ''
  }
  itemDialogVisible.value = true
}

async function submitItem() {
  if (!itemForm.value.item_id || !itemForm.value.category_id) {
    ElMessage.warning('条目标识和所属分类不能为空')
    return
  }
  try {
    if (isEditItem.value) {
      await axios.put(`/api/items/${itemForm.value.item_id}`, {
        category_id: itemForm.value.category_id,
        item_type: itemForm.value.item_type,
        tags: itemForm.value.tags || null,
        content_ref: itemForm.value.content_ref || null
      })
      ElMessage.success('修改成功')
    } else {
      await axios.post('/api/items', {
        ...itemForm.value,
        tags: itemForm.value.tags || null,
        content_ref: itemForm.value.content_ref || null
      })
      ElMessage.success('新增成功')
    }
    itemDialogVisible.value = false
    fetchItems()
  } catch (e) {
    ElMessage.error('操作失败：' + (e.response?.data?.detail || e.message))
  }
}

async function removeItem(row) {
  try {
    await ElMessageBox.confirm(`确认删除数据条目「${row.item_id}」吗？`, '提示', { type: 'warning' })
    await axios.delete(`/api/items/${row.item_id}`)
    ElMessage.success('删除成功')
    fetchItems()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败：' + (e.response?.data?.detail || e.message))
    }
  }
}

/* ---- 导入 ---- */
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
    ElMessage.warning('请选择要导入的文件')
    return
  }
  importLoading.value = true
  try {
    const fd = new FormData()
    fd.append('file', importFile.value)
    const params = importCategory.value ? { category_id: importCategory.value } : {}
    const { data } = await axios.post('/api/items/import', fd, { params })
    ElMessage.success(`导入完成：新增 ${data.created} 条，跳过 ${data.skipped} 条`)
    if (data.skipped > 0) {
      console.warn('跳过的数据：', data.details)
    }
    importDialogVisible.value = false
    fetchItems()
  } catch (e) {
    ElMessage.error('导入失败：' + (e.response?.data?.detail || e.message))
  } finally {
    importLoading.value = false
  }
}

/* ---- 导出 ---- */
function exportItems(format) {
  const params = { format }
  if (itemFilter.value) params.category_id = itemFilter.value
  window.open('/api/items/export?' + new URLSearchParams(params).toString(), '_blank')
}

/* ---- 通用 ---- */
function loadAll() {
  fetchCategories()
  fetchItems()
}

onMounted(loadAll)
</script>

<template>
  <div class="container">
    <div class="page-header">
      <h1 class="page-title">数据分类平台</h1>
      <p class="page-sub">按分类存放数据，不同 Agent 各取所需</p>
    </div>

    <el-tabs v-model="activeTab">
      <!-- ==================== 分类管理 ==================== -->
      <el-tab-pane label="分类管理" name="categories">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>分类目录</span>
              <el-button type="primary" @click="openCreateCat">新增分类</el-button>
            </div>
          </template>

          <el-table :data="categories" v-loading="catLoading" border stripe>
            <el-table-column prop="id" label="ID" width="70" />
            <el-table-column prop="category_id" label="分类标识" width="140" />
            <el-table-column prop="category_name" label="分类名称" width="160" />
            <el-table-column prop="parent_id" label="父分类" width="140">
              <template #default="{ row }">{{ row.parent_id || '—' }}</template>
            </el-table-column>
            <el-table-column prop="description" label="说明" min-width="200" show-overflow-tooltip />
            <el-table-column label="操作" width="160" fixed="right">
              <template #default="{ row }">
                <el-button size="small" @click="openEditCat(row)">编辑</el-button>
                <el-button size="small" type="danger" @click="removeCat(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- ==================== 数据条目管理 ==================== -->
      <el-tab-pane label="数据条目" name="items">
        <el-card>
          <template #header>
            <div class="card-header">
              <div class="header-left">
                <span>数据条目</span>
                <el-select
                  v-model="itemFilter"
                  placeholder="按分类筛选"
                  clearable
                  style="width: 180px; margin-left: 12px"
                  @change="fetchItems"
                >
                  <el-option
                    v-for="c in categories"
                    :key="c.category_id"
                    :label="c.category_name"
                    :value="c.category_id"
                  />
                </el-select>
              </div>
              <div class="header-right">
                <el-button @click="openImport">导入数据</el-button>
                <el-dropdown @command="exportItems" style="margin-left: 10px">
                  <el-button>导出数据 ▾</el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item command="csv">导出为 CSV</el-dropdown-item>
                      <el-dropdown-item command="json">导出为 JSON</el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
                <el-button type="primary" style="margin-left: 10px" @click="openCreateItem">新增数据</el-button>
              </div>
            </div>
          </template>

          <el-table :data="items" v-loading="itemLoading" border stripe>
            <el-table-column prop="id" label="ID" width="70" />
            <el-table-column prop="item_id" label="条目标识" width="160" show-overflow-tooltip />
            <el-table-column label="所属分类" width="140">
              <template #default="{ row }">
                <el-tag size="small">{{ row.category_id }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="item_type" label="类型" width="120" />
            <el-table-column prop="tags" label="标签" min-width="140" show-overflow-tooltip>
              <template #default="{ row }">{{ row.tags || '—' }}</template>
            </el-table-column>
            <el-table-column prop="content_ref" label="内容引用" min-width="160" show-overflow-tooltip>
              <template #default="{ row }">{{ row.content_ref || '—' }}</template>
            </el-table-column>
            <el-table-column label="操作" width="160" fixed="right">
              <template #default="{ row }">
                <el-button size="small" @click="openEditItem(row)">编辑</el-button>
                <el-button size="small" type="danger" @click="removeItem(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <!-- 分类弹窗 -->
    <el-dialog v-model="catDialogVisible" :title="isEditCat ? '编辑分类' : '新增分类'" width="480px">
      <el-form :model="catForm" label-width="90px">
        <el-form-item label="分类标识" required>
          <el-input v-model="catForm.category_id" :disabled="isEditCat" placeholder="如 library" />
        </el-form-item>
        <el-form-item label="分类名称" required>
          <el-input v-model="catForm.category_name" placeholder="如 图书馆" />
        </el-form-item>
        <el-form-item label="父分类">
          <el-input v-model="catForm.parent_id" placeholder="选填，父分类标识" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="catForm.description" type="textarea" :rows="3" placeholder="分类说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="catDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitCat">确定</el-button>
      </template>
    </el-dialog>

    <!-- 数据条目弹窗 -->
    <el-dialog v-model="itemDialogVisible" :title="isEditItem ? '编辑数据' : '新增数据'" width="520px">
      <el-form :model="itemForm" label-width="90px">
        <el-form-item label="条目标识" required>
          <el-input v-model="itemForm.item_id" :disabled="isEditItem" placeholder="如 book_001" />
        </el-form-item>
        <el-form-item label="所属分类" required>
          <el-select v-model="itemForm.category_id" placeholder="选择分类" style="width: 100%">
            <el-option
              v-for="c in categories"
              :key="c.category_id"
              :label="`${c.category_name} (${c.category_id})`"
              :value="c.category_id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="itemForm.item_type" style="width: 100%">
            <el-option label="结构化数据 (structured)" value="structured" />
            <el-option label="文档 (document)" value="document" />
            <el-option label="其他 (other)" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="标签">
          <el-input v-model="itemForm.tags" placeholder="逗号分隔，如 小说,文学" />
        </el-form-item>
        <el-form-item label="内容引用">
          <el-input v-model="itemForm.content_ref" placeholder="结构化表名或向量库文档 ID" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="itemDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitItem">确定</el-button>
      </template>
    </el-dialog>

    <!-- 导入弹窗 -->
    <el-dialog v-model="importDialogVisible" title="导入数据" width="500px">
      <el-form label-width="90px">
        <el-form-item label="选择文件">
          <el-upload
            drag
            :auto-upload="false"
            :limit="1"
            accept=".csv,.json"
            :on-change="onFileChange"
            :on-remove="() => (importFile = null)"
          >
            <div class="el-upload__text">拖拽文件到此处，或 <em>点击上传</em></div>
            <template #tip>
              <div class="el-upload__tip">支持 CSV 或 JSON 文件。CSV 表头需含 item_id, category_id, item_type, tags, content_ref</div>
            </template>
          </el-upload>
        </el-form-item>
        <el-form-item label="统一分类">
          <el-select v-model="importCategory" placeholder="选填，可覆盖文件内的分类" clearable style="width: 100%">
            <el-option
              v-for="c in categories"
              :key="c.category_id"
              :label="`${c.category_name} (${c.category_id})`"
              :value="c.category_id"
            />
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
.container {
  padding: 24px;
  max-width: 1200px;
  margin: 0 auto;
}
.page-header {
  margin-bottom: 16px;
}
.page-title {
  font-size: 22px;
  font-weight: 700;
  margin: 0;
}
.page-sub {
  color: #909399;
  font-size: 13px;
  margin: 6px 0 0;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.header-left {
  display: flex;
  align-items: center;
  font-size: 16px;
  font-weight: 600;
}
.header-right {
  display: flex;
  align-items: center;
}
</style>
