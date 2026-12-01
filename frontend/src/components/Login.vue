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
        <span class="dmp-teeth login-teeth"><i></i><i></i><i></i></span>
        <h2>数据分类平台</h2>
        <p>分类存放数据，让每个 Agent 各取所需</p>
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
  background: var(--dmp-bg);
}
.login-card {
  width: 400px;
  padding: 40px 38px;
  background: var(--dmp-surface);
  border: 1px solid var(--dmp-line);
  border-radius: var(--dmp-radius-lg);
  box-shadow: var(--dmp-shadow-md);
}
.login-title {
  text-align: left;
  margin-bottom: 28px;
}
.login-teeth {
  margin-bottom: 14px;
}
.login-title h2 {
  margin: 0 0 6px;
  font-size: 20px;
  font-weight: 500;
  letter-spacing: -0.2px;
  color: var(--dmp-ink);
}
.login-title p {
  margin: 0;
  font-size: 13px;
  color: var(--dmp-ink-3);
}
.submit-btn {
  width: 100%;
  height: 42px;
  background: var(--dmp-ink);
  color: #101012;
  font-weight: 500;
  border: none;
  border-radius: var(--dmp-radius-sm);
}
.submit-btn:hover {
  background: #ffffff;
  color: #101012;
}
.switch {
  text-align: center;
  margin-top: 18px;
  font-size: 13px;
  color: var(--dmp-ink-2);
}
.switch :deep(.el-link) {
  color: var(--dmp-accent);
  font-weight: 500;
}
:deep(.el-input__wrapper) {
  background: var(--dmp-surface-2);
  box-shadow: 0 0 0 1px var(--dmp-line) inset;
  border-radius: var(--dmp-radius-sm);
}
:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px var(--dmp-accent) inset;
}
:deep(.el-input__inner) {
  color: var(--dmp-ink);
}
:deep(.el-input__inner::placeholder) {
  color: var(--dmp-ink-3);
}
</style>
