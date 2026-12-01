<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as echarts from 'echarts'
import api from '../api.js'
import { canWrite } from '../auth.js'

const vizList = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const form = ref({ viz_id: '', viz_name: '', text: '' })

const chartEl = ref(null)
let chartInstance = null

async function fetchList() {
  loading.value = true
  try {
    const { data } = await api.get('/api/eval/viz')
    vizList.value = data
  } catch (e) {
    ElMessage.error('加载失败：' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

function openCreate() {
  form.value = {
    viz_id: '',
    viz_name: '',
    text: '分类,数值\n图书,42\n电商,56\n笔记,30',
  }
  dialogVisible.value = true
}

// 解析用户粘贴的 CSV 文本（第一行表头，逗号分隔）
function parseText(text) {
  const lines = text.trim().split('\n').filter((l) => l.trim())
  if (lines.length < 2) throw new Error('至少需要表头和一行数据')
  const headers = lines[0].split(',').map((h) => h.trim())
  const rows = lines.slice(1).map((line) => {
    const cells = line.split(',')
    const obj = {}
    headers.forEach((h, i) => {
      obj[h] = cells[i]?.trim() ?? ''
    })
    return obj
  })
  // 自动推断列类型
  const columns = headers.map((h) => {
    const sample = rows.find((r) => r[h] !== '')?.[h]
    const isNum = sample !== undefined && sample !== '' && !isNaN(Number(sample))
    return { key: h, label: h, type: isNum ? 'number' : 'string' }
  })
  return { columns, rows }
}

async function submit() {
  if (!form.value.viz_id || !form.value.viz_name) {
    ElMessage.warning('标识和名称不能为空')
    return
  }
  try {
    const { columns, rows } = parseText(form.value.text)
    await api.post('/api/eval/viz', {
      viz_id: form.value.viz_id,
      viz_name: form.value.viz_name,
      columns,
      rows,
    })
    ElMessage.success('创建成功')
    dialogVisible.value = false
    fetchList()
  } catch (e) {
    ElMessage.error('创建失败：' + (e.response?.data?.detail || e.message))
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm('确认删除该数据集吗？', '提示', { type: 'warning' })
    await api.delete(`/api/eval/viz/${row.viz_id}`)
    ElMessage.success('删除成功')
    fetchList()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

async function showChart(row) {
  try {
    const { data } = await api.get(`/api/eval/viz/${row.viz_id}/chart`)
    await nextTick()
    renderChart(data)
  } catch (e) {
    ElMessage.error('生成图表失败：' + (e.response?.data?.detail || e.message))
  }
}

function renderChart(data) {
  if (!chartEl.value) return
  if (!chartInstance) chartInstance = echarts.init(chartEl.value)
  const { chart_type, config, reason, viz_name } = data
  let option = { title: { text: viz_name, subtext: reason, left: 'center' }, tooltip: {}, grid: { left: 40, right: 20, bottom: 40 } }

  if (chart_type === 'empty') {
    option = { title: { text: '无数据', left: 'center' } }
  } else if (chart_type === 'bar') {
    option.xAxis = { type: 'category', data: config.x }
    option.yAxis = { type: 'value' }
    option.series = config.series.map((s) => ({ ...s, type: 'bar', itemStyle: { color: '#c96f4a' } }))
  } else if (chart_type === 'line') {
    option.xAxis = { type: 'category', data: config.x }
    option.yAxis = { type: 'value' }
    option.series = config.series.map((s) => ({ ...s, type: 'line', smooth: true, itemStyle: { color: '#c96f4a' } }))
  } else if (chart_type === 'pie') {
    option.series = [{ type: 'pie', radius: '60%', data: config.series[0].data }]
  }
  // 暗色主题配色
  option.textStyle = { color: '#a9a9b1' }
  chartInstance.setOption(option, true)
}

onMounted(fetchList)
</script>

<template>
  <div>
    <div class="page-head">
      <h1 class="page-title">可视化看板</h1>
      <p class="page-sub">粘贴数据，自动生成合适的图表</p>
    </div>

    <el-row :gutter="16">
      <el-col :span="10">
        <el-card class="section" shadow="never">
          <template #header>
            <div class="header">
              <span>数据集</span>
              <el-button v-if="canWrite" type="primary" size="small" @click="openCreate">添加数据</el-button>
            </div>
          </template>
          <el-table :data="vizList" v-loading="loading">
            <el-table-column prop="viz_name" label="名称" min-width="120" />
            <el-table-column prop="viz_id" label="标识" min-width="100" />
            <el-table-column label="操作" width="160">
              <template #default="{ row }">
                <el-button size="small" @click="showChart(row)">生成图表</el-button>
                <el-button v-if="canWrite" size="small" type="danger" @click="remove(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="14">
        <el-card class="section" shadow="never">
          <template #header><span>图表</span></template>
          <div ref="chartEl" class="chart-box"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 添加数据弹窗 -->
    <el-dialog v-model="dialogVisible" title="添加可视化数据" width="560px">
      <el-form :model="form" label-width="90px" class="no-wrap-form">
        <el-form-item label="标识" required>
          <el-input v-model="form.viz_id" placeholder="如 viz_sales" />
        </el-form-item>
        <el-form-item label="名称" required>
          <el-input v-model="form.viz_name" placeholder="如 各分类数据量" />
        </el-form-item>
        <el-form-item label="数据">
          <el-input
            v-model="form.text"
            type="textarea"
            :rows="8"
            placeholder="第一行是表头（逗号分隔），下面每行一条数据。例如：&#10;分类,数值&#10;图书,42&#10;电商,56"
          />
          <div class="hint">格式：第一行表头，逗号分隔；系统自动识别数值列并推荐图表类型</div>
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
.page-head { margin-bottom: 22px; }
.page-title { font-size: 19px; font-weight: 500; letter-spacing: -0.2px; margin: 0; color: var(--dmp-ink); }
.page-sub { font-size: 13px; color: var(--dmp-ink-3); margin: 4px 0 0; }
.section { border: 1px solid var(--dmp-line); border-radius: var(--dmp-radius-md); background: var(--dmp-surface); }
.header { display: flex; justify-content: space-between; align-items: center; font-size: 15px; font-weight: 500; }
.chart-box { width: 100%; height: 420px; }
.hint { font-size: 12px; color: var(--dmp-ink-3); margin-top: 6px; line-height: 1.5; }
.no-wrap-form :deep(.el-form-item__label) { white-space: nowrap; }
</style>
