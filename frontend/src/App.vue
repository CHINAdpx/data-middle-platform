<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'

const categories = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = ref({ category_id: '', category_name: '', description: '', parent_id: '' })

async function fetchCategories() {
  loading.value = true
  try {
    const { data } = await axios.get('/api/categories')
    categories.value = data
  } catch (e) {
    ElMessage.error('加载分类失败：' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

function openCreate() {
  isEdit.value = false
  form.value = { category_id: '', category_name: '', description: '', parent_id: '' }
  dialogVisible.value = true
}

function openEdit(row) {
  isEdit.value = true
  form.value = {
    category_id: row.category_id,
    category_name: row.category_name,
    description: row.description || '',
    parent_id: row.parent_id || ''
  }
  dialogVisible.value = true
}

async function submit() {
  if (!form.value.category_id || !form.value.category_name) {
    ElMessage.warning('分类标识和名称不能为空')
    return
  }
  try {
    if (isEdit.value) {
      await axios.put(`/api/categories/${form.value.category_id}`, {
        category_name: form.value.category_name,
        description: form.value.description,
        parent_id: form.value.parent_id || null
      })
      ElMessage.success('修改成功')
    } else {
      await axios.post('/api/categories', form.value)
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    fetchCategories()
  } catch (e) {
    ElMessage.error('操作失败：' + (e.response?.data?.detail || e.message))
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确认删除分类「${row.category_name}」吗？`, '提示', { type: 'warning' })
    await axios.delete(`/api/categories/${row.category_id}`)
    ElMessage.success('删除成功')
    fetchCategories()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败：' + (e.response?.data?.detail || e.message))
    }
  }
}

onMounted(fetchCategories)
</script>

<template>
  <div class="container">
    <el-card>
      <template #header>
        <div class="header">
          <span class="title">分类管理</span>
          <el-button type="primary" @click="openCreate">新增分类</el-button>
        </div>
      </template>

      <el-table :data="categories" v-loading="loading" border stripe>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="category_id" label="分类标识" width="140" />
        <el-table-column prop="category_name" label="分类名称" width="160" />
        <el-table-column prop="parent_id" label="父分类" width="140">
          <template #default="{ row }">{{ row.parent_id || '—' }}</template>
        </el-table-column>
        <el-table-column prop="description" label="说明" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑分类' : '新增分类'" width="480px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="分类标识" required>
          <el-input v-model="form.category_id" :disabled="isEdit" placeholder="如 library" />
        </el-form-item>
        <el-form-item label="分类名称" required>
          <el-input v-model="form.category_name" placeholder="如 图书馆" />
        </el-form-item>
        <el-form-item label="父分类">
          <el-input v-model="form.parent_id" placeholder="选填，父分类标识" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="分类说明" />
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
.container {
  padding: 20px;
}
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.title {
  font-size: 18px;
  font-weight: 600;
}
</style>
