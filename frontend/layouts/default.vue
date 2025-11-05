<template>
  <div class="common-layout">
    <el-container>
      <el-aside width="200px" class="sidebar">
        <el-menu
          :default-active="activeMenu"
          class="el-menu-vertical"
          :collapse="isCollapse"
          router
        >
          <el-menu-item index="/" route="/">
            <el-icon><house /></el-icon>
            <span>首页</span>
          </el-menu-item>
          <!-- <el-menu-item index="/models" route="/models">
            <el-icon><folder /></el-icon>
            <span>模型管理</span>
          </el-menu-item> -->
          <el-menu-item index="/inference" route="/inference">
            <el-icon><document /></el-icon>
            <span>模型评估</span>
          </el-menu-item>
          <el-menu-item index="/compression" route="/compression">
            <el-icon><folder /></el-icon>
            <span>模型压缩</span>
          </el-menu-item>
          <el-menu-item index="/federation" route="/federation">
            <el-icon><connection /></el-icon>
            <span>联邦学习</span>
          </el-menu-item>
          <el-menu-item index="/workflow" route="/workflow">
            <el-icon><setting /></el-icon>
            <span>智能学习推理</span>
          </el-menu-item>
          
        </el-menu>
      </el-aside>
      <el-container>
        <el-header style="height: 60px;">
          <div class="header-content">
            <h2>大模型推理平台</h2>
            <div class="user-info">
              <el-avatar :size="32" icon="UserFilled" />
              <span class="username">{{ username }}</span>
              <el-button type="danger" size="small" @click="handleLogout">
                退出登录
              </el-button>
            </div>
          </div>
        </el-header>
        <el-main>
          <div :key="route.path">
            <slot />
          </div>
        </el-main>
        <!-- <el-footer>© 2023 大模型推理平台 版权所有</el-footer> -->
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox, ElMessage } from 'element-plus'
import { Document, Setting, House, Folder, Connection } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const isCollapse = ref(false)
const username = ref('admin')

// 根据当前路径设置活跃菜单项
const activeMenu = computed(() => {
  return route.path
})

// 获取用户名
onMounted(() => {
  if (process.client) {
    username.value = localStorage.getItem('username') || 'admin'
  }
})

// 退出登录
const handleLogout = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要退出登录吗？',
      '退出确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    // 清除登录状态
    localStorage.removeItem('isLoggedIn')
    localStorage.removeItem('username')
    localStorage.removeItem('loginTime')
    
    ElMessage.success('已退出登录')
    
    // 跳转到登录页
    router.push('/login')
  } catch (error) {
    // 用户取消退出
  }
}
</script>

<style scoped>
.common-layout {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.el-container {
  height: 100%;
}

.el-header {
  color: #333;
  line-height: 60px;
  border-bottom: 1px solid #e6e6e6;
  flex-shrink: 0;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.username {
  font-size: 14px;
}

.el-footer {
  color: #333;
  text-align: center;
  line-height: 60px;
  border-top: 1px solid #e6e6e6;
  flex-shrink: 0;
}

.sidebar {
  height: 100%;
  width: 200px;
  box-sizing: border-box;
  border-right: 1px solid #e6e6e6;
  overflow-y: auto;
}

.el-main {
  overflow-y: auto;
}

.el-menu-vertical:not(.el-menu--collapse) {
  min-height: 400px;
}
</style>
