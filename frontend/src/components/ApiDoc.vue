<script setup>
const apiInfo = {
  endpoint: 'GET /api/fetch/items',
  auth: '请求头 X-Agent-Id: <agent_id>',
  description: 'Agent 凭 agent_id 取数，自动返回其被授权分类下的全部数据条目'
}

const exampleRequest = `curl -H "X-Agent-Id: library_agent" \\
  http://127.0.0.1:8000/api/fetch/items`

const exampleResponse = `{
  "agent_id": "library_agent",
  "categories": ["library"],
  "items": [
    {
      "item_id": "book_001",
      "category_id": "library",
      "item_type": "structured",
      "tags": "小说,文学",
      "content": { "title": "三体", "author": "刘慈欣" },
      "content_ref": null
    }
  ]
}`
</script>

<template>
  <div>
    <h2 class="page-title">取数 API</h2>

    <el-card class="section">
      <template #header>接口概览</template>
      <el-descriptions :column="1" border>
        <el-descriptions-item label="接口">{{ apiInfo.endpoint }}</el-descriptions-item>
        <el-descriptions-item label="鉴权">{{ apiInfo.auth }}</el-descriptions-item>
        <el-descriptions-item label="说明">{{ apiInfo.description }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card class="section">
      <template #header>请求示例</template>
      <pre class="code">{{ exampleRequest }}</pre>
    </el-card>

    <el-card class="section">
      <template #header>响应示例</template>
      <pre class="code">{{ exampleResponse }}</pre>
    </el-card>

    <el-alert
      type="info"
      :closable="false"
      title="Agent 只能取到被授权分类的数据。授权在「授权管理」页面配置，未授权分类的数据不会返回。"
      class="section"
    />
  </div>
</template>

<style scoped>
.page-title {
  font-size: 19px;
  font-weight: 500;
  letter-spacing: -0.2px;
  margin: 0 0 20px;
}
.section {
  margin-bottom: 16px;
}
.code {
  background: var(--el-fill-color-light);
  border-radius: 6px;
  padding: 16px;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  line-height: 1.6;
  overflow: auto;
  margin: 0;
  color: var(--el-text-color-primary);
}
</style>
