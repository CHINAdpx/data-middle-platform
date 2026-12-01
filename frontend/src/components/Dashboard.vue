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
    <div class="page-head">
      <h1 class="page-title">仪表盘</h1>
      <p class="page-sub">你的数据中台全局概览</p>
    </div>

    <el-row :gutter="14" class="stat-row">
      <el-col :span="6">
        <el-card class="stat-card" shadow="never">
          <div class="stat-label">分类总数</div>
          <div class="stat-num">{{ stats.category_count }}</div>
          <div class="stat-delta">已建立</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="never">
          <div class="stat-label">数据条目</div>
          <div class="stat-num">{{ stats.item_count }}</div>
          <div class="stat-delta">全部数据</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="never">
          <div class="stat-label">Agent 总数</div>
          <div class="stat-num">{{ stats.agent_count }}</div>
          <div class="stat-delta">已登记</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="section" shadow="never">
      <template #header><span class="section-title">各分类数据量</span></template>
      <el-table :data="stats.category_stats" class="dark-table">
        <el-table-column prop="category_id" label="分类标识" width="180" />
        <el-table-column prop="category_name" label="分类名称" width="180" />
        <el-table-column prop="count" label="数据量" width="120" />
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.page-head {
  margin-bottom: 22px;
}
.page-title {
  font-size: 19px;
  font-weight: 500;
  letter-spacing: -0.2px;
  margin: 0;
  color: var(--dmp-ink);
}
.page-sub {
  font-size: 13px;
  color: var(--dmp-ink-3);
  margin: 4px 0 0;
}
.stat-row {
  margin-bottom: 20px;
}
.stat-card {
  border: 1px solid var(--dmp-line);
  border-radius: var(--dmp-radius-md);
  background: var(--dmp-surface);
}
.stat-label {
  font-size: 12.5px;
  color: var(--dmp-ink-3);
}
.stat-num {
  font-size: 30px;
  font-weight: 500;
  letter-spacing: -0.5px;
  margin-top: 6px;
  color: var(--dmp-ink);
  font-variant-numeric: tabular-nums;
}
.stat-delta {
  font-size: 12px;
  color: var(--dmp-good);
  margin-top: 5px;
}
.section {
  border: 1px solid var(--dmp-line);
  border-radius: var(--dmp-radius-md);
  background: var(--dmp-surface);
}
.section-title {
  font-size: 14px;
  font-weight: 500;
  color: var(--dmp-ink);
}
</style>
