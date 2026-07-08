<template>
  <div class="section-content">
    <div class="section-header">
      <h2>用户管理</h2>
    </div>

    <div class="users-table">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>用户名</th>
            <th>邮箱</th>
            <th>角色</th>
            <th>注册时间</th>
            <th>最后登录</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="user in users" :key="user.id">
            <td>{{ user.id }}</td>
            <td>{{ user.username }}</td>
            <td>{{ user.email }}</td>
            <td>
              <span class="role-badge" :class="`role-${user.role}`">
                {{ user.role === 'admin' ? '管理员' : '普通用户' }}
              </span>
            </td>
            <td>{{ formatDate(user.created_at) }}</td>
            <td>{{ user.last_login_at ? formatDate(user.last_login_at) : '从未登录' }}</td>
            <td>
              <div class="user-actions">
                <select class="user-select" :value="user.role" @change="(e) => changeUserRole(user, e.target.value)">
                  <option value="user">普通用户</option>
                  <option value="admin">管理员</option>
                </select>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="totalPages > 1" class="pager">
        <button class="btn-secondary btn-sm" type="button" :disabled="page <= 1" @click="page--">
          上一页
        </button>
        <span class="pager-text">第 {{ page }} / {{ totalPages }} 页（共 {{ total }} 条）</span>
        <button class="btn-secondary btn-sm" type="button" :disabled="page >= totalPages" @click="page++">
          下一页
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { adminAPI } from '@/utils/api'
import { toast } from '@/utils/toast'
import { confirmDialog } from '@/utils/dialog'

const users = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const totalPages = computed(() => Math.max(1, Math.ceil((total.value || 0) / pageSize.value)))

const loadUsers = async () => {
  try {
    const res = await adminAPI.getUsersPaged({ page: page.value, pageSize: pageSize.value })
    users.value = res.items
    total.value = res.total
  } catch (error) {
    console.error('加载用户列表失败:', error)
    toast.error('加载用户列表失败')
  }
}

watch([page, pageSize], async () => {
  if (page.value < 1) page.value = 1
  await loadUsers()
})

const changeUserRole = async (user, role) => {
  try {
    if (String(user.role) === String(role)) return
    const ok = await confirmDialog(`确定将用户 "${user.username}" 的角色修改为 "${role}" 吗？`, {
      title: '确认修改角色',
      confirmText: '确定',
      cancelText: '取消'
    })
    if (!ok) {
      await loadUsers()
      return
    }
    await adminAPI.updateUserRole(user.id, role)
    toast.success('角色更新成功')
    await loadUsers()
  } catch (error) {
    console.error('更新用户角色失败:', error)
    toast.error(error.message || '更新用户角色失败')
    await loadUsers()
  }
}

const formatDate = (dateString) => {
  if (!dateString) return '-'
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

onMounted(async () => {
  await loadUsers()
})
</script>

<style scoped>
.section-content {
  background: white;
  border-radius: 8px;
  padding: 30px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.section-header h2 {
  margin: 0;
  font-size: 24px;
  color: #333;
}

.btn-secondary {
  padding: 10px 20px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #e0e0e0;
  color: #666;
}

.btn-secondary:hover {
  background: #d0d0d0;
}

.btn-sm {
  padding: 6px 12px;
  font-size: 13px;
}

.users-table {
  overflow-x: auto;
}

.users-table table {
  width: 100%;
  border-collapse: collapse;
}

.users-table th,
.users-table td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid #e0e0e0;
}

.users-table th {
  background: #f5f5f5;
  font-weight: 600;
  color: #333;
}

.user-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.user-select {
  padding: 6px 8px;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  background: white;
  color: #333;
  font-size: 13px;
}

.role-badge {
  background: #bddbf1;
  color: #333;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 14px;
}

.role-badge.role-admin {
  background: #ff6b6b;
  color: white;
}

.role-badge.role-user {
  background: #bddbf1;
  color: #333;
}

.status-badge {
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.status-badge.status-active {
  background: #e8f5e9;
  color: #4caf50;
}

.status-badge.status-banned {
  background: #ffebee;
  color: #f44336;
}

.status-badge.status-inactive {
  background: #f5f5f5;
  color: #9e9e9e;
}

.pager {
  margin-top: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.pager-text {
  color: #666;
  font-size: 13px;
}
</style>
