<script setup>
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api.js'

const mode = ref('login') // login | register
const loading = ref(false)

const form = reactive({
  username: '',
  password: '',
  confirmPassword: '',
})

// 把后端错误转成可读文案（detail 可能是字符串或 pydantic 校验数组）
function errorText(e) {
  const detail = e?.response?.data?.detail
  if (!detail) return '操作失败，请检查网络或稍后重试'
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const first = detail[0]
    const field = first?.loc?.slice(-1)[0] || ''
    const msg = first?.msg || ''
    return `${field ? field + '：' : ''}${msg}`
  }
  return '操作失败'
}

async function submit() {
  if (!form.username.trim() || !form.password) {
    ElMessage.warning('请填写用户名和密码')
    return
  }
  if (mode.value === 'register') {
    if (form.username.trim().length < 3) {
      ElMessage.warning('用户名至少 3 个字符')
      return
    }
    if (form.password !== form.confirmPassword) {
      ElMessage.warning('两次输入的密码不一致')
      return
    }
    if (form.password.length < 6) {
      ElMessage.warning('密码至少 6 位')
      return
    }
  }
  loading.value = true
  try {
    const url = mode.value === 'login' ? '/api/auth/login' : '/api/auth/register'
    const { data } = await api.post(url, {
      username: form.username.trim(),
      password: form.password,
    })
    localStorage.setItem('token', data.access_token)
    localStorage.setItem('user', JSON.stringify(data.user))
    ElMessage.success(mode.value === 'login' ? '登录成功，欢迎回来！' : '注册成功，已自动登录！')
    // 短暂延迟让用户看到提示后再跳转
    setTimeout(() => window.location.reload(), 600)
  } catch (e) {
    ElMessage.error(errorText(e))
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <el-card class="login-card">
      <div class="login-title">
        <h2>数据分类平台</h2>
        <p>Multi-Agent Data Base</p>
      </div>

      <el-form @submit.prevent="submit">
        <el-form-item>
          <el-input v-model="form.username" placeholder="用户名" size="large" />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="form.password"
            type="password"
            placeholder="密码"
            size="large"
            show-password
          />
        </el-form-item>
        <el-form-item v-if="mode === 'register'">
          <el-input
            v-model="form.confirmPassword"
            type="password"
            placeholder="确认密码"
            size="large"
            show-password
          />
        </el-form-item>
        <el-button type="primary" size="large" class="submit-btn" :loading="loading" @click="submit">
          {{ mode === 'login' ? '登 录' : '注 册' }}
        </el-button>
      </el-form>

      <div class="switch">
        <span v-if="mode === 'login'">
          没有账号？
          <el-link type="primary" @click="mode = 'register'">立即注册</el-link>
        </span>
        <span v-else>
          已有账号？
          <el-link type="primary" @click="mode = 'login'">返回登录</el-link>
        </span>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.login-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
.login-card {
  width: 380px;
  padding: 10px 20px;
}
.login-title {
  text-align: center;
  margin-bottom: 24px;
}
.login-title h2 {
  margin: 0 0 4px;
  font-size: 22px;
}
.login-title p {
  margin: 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.submit-btn {
  width: 100%;
}
.switch {
  text-align: center;
  margin-top: 16px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
</style>
