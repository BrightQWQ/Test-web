<template>
  <div class="login-page">
    <!-- 浮动方块背景 -->
    <ul class="bg-squares">
      <li></li>
      <li></li>
      <li></li>
      <li></li>
      <li></li>
      <li></li>
      <li></li>
      <li></li>
      <li></li>
      <li></li>
    </ul>

    <div class="login-box">
      <img src="/logo.png" alt="Shawfee" class="h-24 mx-auto mb-4" />
      <form @submit.prevent="handleSubmit">
        <div class="user-box">
          <input v-model="form.email" type="email" required />
          <label>邮箱</label>
        </div>
        <div class="user-box">
          <input v-model="form.password" type="password" required />
          <label>密码</label>
        </div>

        <p v-if="error" class="error-msg">{{ error }}</p>

        <button type="submit" :disabled="loading">
          {{ loading ? '登录中...' : '登录' }}
        </button>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/features/auth/store'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const error = ref('')

const form = reactive({
  email: '',
  password: '',
})

async function handleSubmit() {
  loading.value = true
  error.value = ''
  try {
    await auth.login(form.email, form.password)
    router.push(auth.isAdmin ? '/admin/tasks' : '/dashboard')
  } catch (err: any) {
    error.value = err.response?.data?.detail || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(to top left, #ffffff, #e0f2fe, #93c5fd);
  overflow: hidden;
  position: relative;
}

/* 登录框 */
.login-box {
  width: 400px;
  padding: 40px;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(10px);
  box-sizing: border-box;
  box-shadow: 0 15px 35px rgba(14, 165, 233, 0.15);
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.6);
  position: relative;
  z-index: 2;
}

.login-box h2 {
  margin: 0 0 40px;
  padding: 0;
  color: #1e293b;
  text-align: center;
  font-size: 28px;
  font-weight: 300;
  letter-spacing: 2px;
}

/* 输入框 */
.user-box {
  position: relative;
  margin-bottom: 25px;
}

.user-box input {
  width: 100%;
  padding: 12px 15px;
  font-size: 15px;
  color: #334155;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #f8fafc;
  outline: none;
  text-align: center;
  transition: 0.25s;
  box-sizing: border-box;
}

.user-box input::placeholder {
  color: #94a3b8;
}

.user-box input:hover {
  background: #f1f5f9;
  border-color: #94a3b8;
}

.user-box input:focus {
  background: #fff;
  border-color: #0ea5e9;
  box-shadow: 0 0 0 3px rgba(14, 165, 233, 0.15);
}

.user-box label {
  position: absolute;
  top: 50%;
  left: 15px;
  transform: translateY(-50%);
  color: #64748b;
  font-size: 15px;
  pointer-events: none;
  transition: 0.3s;
}

.user-box input:focus ~ label,
.user-box input:valid ~ label {
  top: -10px;
  left: 10px;
  font-size: 12px;
  color: #0ea5e9;
  background: #fff;
  padding: 2px 8px;
  border-radius: 4px;
}

/* 登录按钮 */
.login-box button {
  width: 100%;
  padding: 12px;
  color: #fff;
  font-size: 16px;
  background: #0ea5e9;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: 0.25s;
  font-weight: 500;
  letter-spacing: 2px;
  margin-top: 10px;
}

.login-box button:hover:not(:disabled) {
  background: #0284c7;
  transform: translateY(-2px);
  box-shadow: 0 5px 15px rgba(14, 165, 233, 0.3);
}

.login-box button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.error-msg {
  color: #ef4444;
  font-size: 14px;
  margin-bottom: 15px;
  text-align: center;
}

/* 背景浮动方块 */
.bg-squares {
  list-style: none;
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  z-index: 1;
  margin: 0;
  padding: 0;
  overflow: hidden;
}

.bg-squares li {
  position: absolute;
  bottom: -160px;
  background-color: rgba(14, 165, 233, 0.08);
  animation: square 20s linear infinite;
}

/* 为每个方块设置不同的位置、大小、动画延迟时间、动画时长、背景色 */
.bg-squares li:nth-child(1) {
  left: 10%;
  width: 40px;
  height: 40px;
}

.bg-squares li:nth-child(2) {
  left: 20%;
  width: 80px;
  height: 80px;
  animation-delay: 2s;
  animation-duration: 17s;
}

.bg-squares li:nth-child(3) {
  left: 25%;
  width: 40px;
  height: 40px;
  animation-delay: 4s;
}

.bg-squares li:nth-child(4) {
  left: 40%;
  width: 60px;
  height: 60px;
  background-color: rgba(255, 255, 255, 0.25);
  animation-duration: 22s;
}

.bg-squares li:nth-child(5) {
  left: 70%;
  width: 40px;
  height: 40px;
}

.bg-squares li:nth-child(6) {
  left: 80%;
  width: 120px;
  height: 120px;
  background-color: rgba(255, 255, 255, 0.2);
  animation-delay: 3s;
}

.bg-squares li:nth-child(7) {
  left: 32%;
  width: 160px;
  height: 160px;
  animation-delay: 7s;
}

.bg-squares li:nth-child(8) {
  left: 55%;
  width: 20px;
  height: 20px;
  animation-delay: 15s;
  animation-duration: 40s;
}

.bg-squares li:nth-child(9) {
  left: 25%;
  width: 10px;
  height: 10px;
  background-color: rgba(255, 255, 255, 0.3);
  animation-delay: 2s;
  animation-duration: 40s;
}

.bg-squares li:nth-child(10) {
  left: 90%;
  width: 160px;
  height: 160px;
  animation-delay: 11s;
}

@keyframes square {
  0% {
    transform: translateY(0) rotate(0deg);
    opacity: 0.8;
  }
  100% {
    transform: translateY(-120vh) rotate(600deg);
    opacity: 0;
  }
}
</style>
