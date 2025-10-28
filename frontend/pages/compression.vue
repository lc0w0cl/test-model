<template>
  <div class="compression-container">
    <div class="page-header">
      <h1>模型压缩</h1>
      <el-button @click="loadModels" :loading="modelsLoading" size="small">
        <el-icon><Refresh /></el-icon>
        刷新模型
      </el-button>
    </div>

    <model-compression
      :all-models="allModels"
      :models-loading="modelsLoading"
      :server-status="serverStatus"
      source="standalone"
      @compression-completed="handleCompressionCompleted"
      @check-server-status="checkServerStatus"
      @load-models="loadModels"
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import ModelCompression from '~/components/ModelCompression.vue'

definePageMeta({
  layout: 'default'
})

const modelsApi = useModelsApi()

// 模型相关数据
const allModels = ref([])
const modelsLoading = ref(false)

// 服务器状态
const serverStatus = reactive({
  loading: false,
  canStartNewTask: true,
  status: 'idle',
  message: '',
  taskInfo: null
})

// 加载模型列表
const loadModels = async () => {
  try {
    modelsLoading.value = true
    // 传入 source=single_compress 参数获取单个压缩模型
    const response = await modelsApi.getModels({ source: 'single_compress' })
    if (response && Array.isArray(response)) {
      // API 已经返回正确的格式，直接使用
      allModels.value = response;
    } else {
      allModels.value = [];
    }
  } catch (error) {
    console.error('加载模型列表失败:', error)
    ElMessage.error('加载模型列表失败')
    // 使用模拟数据作为后备
    allModels.value = [
      { name: 'checkpoint.pth', path: '/fake/path/checkpoint.pth', size_mb: 100, miou: 0.75, sigma_1_25: 0.85 },
      { name: 'model_v2.pt', path: '/fake/path/model_v2.pt', size_mb: 150, miou: 0.80, sigma_1_25: 0.90 }
    ]
  } finally {
    modelsLoading.value = false
  }
}

// 检查服务器状态
const checkServerStatus = async () => {
  try {
    serverStatus.loading = true
    // 独立压缩页面假设服务器总是可用
    Object.assign(serverStatus, {
      loading: false,
      canStartNewTask: true,
      status: 'idle',
      message: '服务器就绪',
      taskInfo: null
    })
  } catch (error) {
    console.error('检查服务器状态失败:', error)
    Object.assign(serverStatus, {
      loading: false,
      canStartNewTask: false,
      status: 'error',
      message: '无法连接到服务器',
      taskInfo: null
    })
  } finally {
    serverStatus.loading = false
  }
}

// 处理压缩完成事件
const handleCompressionCompleted = (compressionResult) => {
  ElMessage.success(`压缩完成！新模型 "${compressionResult.newModelName}" 已创建`)
  
  // 刷新模型列表以显示新压缩的模型
  loadModels()
}

// 生命周期
onMounted(() => {
  loadModels()
  checkServerStatus()
})

onUnmounted(() => {
  // 清理资源
})
</script>

<style scoped>
.compression-container {
  padding: 20px;
  max-width: 1600px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.page-header h1 {
  margin: 0;
  color: #303133;
  font-size: 24px;
  font-weight: 600;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .compression-container {
    padding: 10px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
}
</style>