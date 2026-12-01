<script setup>
import { ref, onMounted } from 'vue'
import api from '../api.js'

const stats = ref({
  category_count: 0,
  item_count: 0,
  agent_count: 0,
  category_stats: []
})

async function loadStats() {
  const { data } = await api.get('/api/stats/overview')
  stats.value = data
}

onMounted(loadStats)
</script>

<template>
  <div>
    <h2 class="page-title">仪表盘</h2>

    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-num">{{ stats.category_count }}</div>
          <div class="stat-label">分类总数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-num">{{ stats.item_count }}</div>
          <div class="stat-label">数据条目</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-num">{{ stats.agent_count }}</div>
          <div class="stat-label">Agent 总数</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="section">
      <template #header>各分类数据量</template>
      <el-table :data="stats.category_stats" border stripe>
        <el-table-column prop="category_id" label="分类标识" width="180" />
        <el-table-column prop="category_name" label="分类名称" width="180" />
        <el-table-column prop="count" label="数据量" width="120" />
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.page-title {
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 20px;
}
.stat-row {
  margin-bottom: 20px;
}
.stat-card {
  text-align: center;
}
.stat-num {
  font-size: 32px;
  font-weight: 600;
  color: var(--el-color-primary);
}
.stat-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
}
</style>
