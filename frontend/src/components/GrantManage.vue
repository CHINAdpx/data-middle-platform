<script setup>
import { ref, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api.js'
import { canWrite } from '../auth.js'

const agents = ref([])
const categories = ref([])
const selectedAgent = ref('')
const grantedCats = ref([])  // 当前选中 Agent 已授权的分类标识列表
const loading = ref(false)
const saving = ref(false)

async function fetchAgents() {
  const { data } = await api.get('/api/agents')
  agents.value = data
}

async function fetchCategories() {
  const { data } = await api.get('/api/categories')
  categories.value = data
}

async function loadGrants(agentId) {
  if (!agentId) {
    grantedCats.value = []
    return
  }
  loading.value = true
  try {
    const { data } = await api.get(`/api/agents/${agentId}/grants`)
    grantedCats.value = data.categories.map((c) => c.category_id)
  } catch (e) {
    ElMessage.error('加载授权失败：' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

watch(selectedAgent, (val) => loadGrants(val))

async function save() {
  if (!selectedAgent.value) {
    ElMessage.warning('请先选择一个 Agent')
    return
  }
  saving.value = true
  try {
    await api.put(`/api/agents/${selectedAgent.value}/grants`, {
      agent_id: selectedAgent.value,
      categories: grantedCats.value
    })
    ElMessage.success('授权已保存')
  } catch (e) {
    ElMessage.error('保存失败：' + (e.response?.data?.detail || e.message))
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  fetchAgents()
  fetchCategories()
})
</script>

<template>
  <div>
    <el-card>
      <template #header>
        <div class="header">
          <span>授权管理</span>
          <el-button v-if="canWrite" type="primary" :loading="saving" @click="save">保存授权</el-button>
        </div>
      </template>

      <el-row :gutter="20">
        <el-col :span="10">
          <div class="panel-title">选择 Agent</div>
          <el-menu class="agent-list" @select="(k) => (selectedAgent = k)">
            <el-menu-item v-for="a in agents" :key="a.agent_id" :index="a.agent_id">
              <div class="agent-item">
                <span class="agent-name">{{ a.agent_name }}</span>
                <span class="agent-id">{{ a.agent_id }}</span>
              </div>
            </el-menu-item>
          </el-menu>
          <el-empty v-if="!agents.length" description="暂无 Agent，请先到「Agent 管理」登记" :image-size="80" />
        </el-col>

        <el-col :span="14">
          <div class="panel-title">
            可访问的分类
            <span v-if="selectedAgent" class="hint">已选 {{ grantedCats.length }} 个分类</span>
          </div>
          <div v-loading="loading" class="cat-panel">
            <el-checkbox-group v-model="grantedCats" v-if="selectedAgent" :disabled="!canWrite">
              <el-checkbox
                v-for="c in categories"
                :key="c.category_id"
                :value="c.category_id"
                class="cat-checkbox"
                :disabled="!canWrite"
              >
                <span class="cat-name">{{ c.category_name }}</span>
                <span class="cat-id">{{ c.category_id }}</span>
              </el-checkbox>
            </el-checkbox-group>
            <el-empty v-else description="请先在左侧选择一个 Agent" :image-size="80" />
          </div>
        </el-col>
      </el-row>
    </el-card>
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
.panel-title {
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 12px;
  color: var(--el-text-color-primary);
}
.hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-left: 8px;
}
.agent-list {
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  max-height: 420px;
  overflow: auto;
}
.agent-item {
  display: flex;
  flex-direction: column;
  line-height: 1.4;
}
.agent-name {
  font-size: 14px;
}
.agent-id {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.cat-panel {
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  padding: 16px;
  min-height: 200px;
  max-height: 420px;
  overflow: auto;
}
.cat-checkbox {
  display: flex;
  margin-bottom: 8px;
  height: auto;
  align-items: center;
}
.cat-name {
  font-size: 14px;
}
.cat-id {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-left: 8px;
}
</style>
