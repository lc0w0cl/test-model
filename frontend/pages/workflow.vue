<template>
  <div class="workflow-page">
    <el-steps :active="activeStep" finish-status="success" simple style="margin-bottom: 20px;">
      <el-step title="步骤 1: 模型压缩" />
      <el-step title="步骤 2: 联邦学习" />
    </el-steps>

    <!-- 步骤 1: 模型压缩 -->
    <div v-show="activeStep === 0" class="step-content">
      <model-compression
        :all-models="allModels"
        :models-loading="modelsLoading"
        :server-status="serverStatus"
        @compression-completed="handleCompressionCompleted"
        @check-server-status="checkServerStatus"
        @load-models="loadModels"
      />
    </div>

    <!-- 步骤 2: 联邦学习 -->
    <div v-show="activeStep === 1" class="step-content">
      <federated-learning ref="federatedLearningRef" source="workflow" />
    </div>

    <div class="step-actions">
      <el-button v-if="activeStep > 0" @click="prevStep">上一步</el-button>
      <el-button v-if="activeStep < 1" type="primary" @click="nextStep">下一步</el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { Refresh, Folder, Plus, Monitor } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useWebSocket, WebSocketConfigs } from '~/composables/useWebSocket'
import { useFederatedLearningApi } from '~/composables/useModelsApi'
import ModelCompression from '~/components/ModelCompression.vue'
import FederatedLearning from '~/components/FederatedLearning.vue'
import '~/assets/css/workflow.css'

// 页面定义
definePageMeta({
  layout: 'default'
})

// 步骤控制
const activeStep = ref(0)
const federatedLearningRef = ref(null)

const nextStep = () => {
  if (activeStep.value < 1) {
    activeStep.value++
  }
}

const prevStep = () => {
  if (activeStep.value > 0) {
    activeStep.value--
  }
}

// =================================================================
// 模型压缩 (Step 1)
// =================================================================

// API composables
const modelsApi = useModelsApi()
const apiConfig = useApiConfig()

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

// 检查服务器状态
const checkServerStatus = async () => {
  try {
    serverStatus.loading = true
    const response = await fetch(apiConfig.EXTERNAL_ENDPOINTS.COMPRESSION.STATUS)
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    const result = await response.json()
    if (result.status === 'success' && result.data) {
      serverStatus.canStartNewTask = result.data.can_start_new_task
      serverStatus.status = result.data.status
      serverStatus.message = result.data.message
      serverStatus.taskInfo = result.data.task_info
      if (!serverStatus.canStartNewTask) {
        ElMessage.warning(`服务器忙碌中: ${serverStatus.message}`)
      }
    }
  } catch (error) {
    console.error('检查服务器状态失败:', error)
    serverStatus.canStartNewTask = true
    serverStatus.status = 'unknown'
    serverStatus.message = '无法获取服务器状态'
  } finally {
    serverStatus.loading = false
  }
}

// 加载模型列表
const loadModels = async () => {
  try {
    modelsLoading.value = true
    const response = await modelsApi.getModels({ pageSize: 100 })
    allModels.value = response.data || response
  } catch (error) {
    console.error('加载模型列表失败:', error)
    ElMessage.error('加载模型列表失败')
  } finally {
    modelsLoading.value = false
  }
}

const handleCompressionCompleted = (compressionResult) => {
  // 自动跳转到下一步
  ElMessageBox.confirm(
    `模型 "${compressionResult.newModelName}" 已成功压缩。是否立即进入联邦学习步骤？`,
    '压缩完成',
    {
      confirmButtonText: '立即开始联邦学习',
      cancelButtonText: '稍后',
      type: 'success',
    }
  ).then(() => {
    activeStep.value = 1;
    // 等待DOM更新后刷新参与者列表
    nextTick(() => {
      if (federatedLearningRef.value && typeof federatedLearningRef.value.loadParticipants === 'function') {
        federatedLearningRef.value.loadParticipants();
      }
    });
  })
}


// =================================================================
// 生命周期
// =================================================================

onMounted(() => {
  // Step 1
  loadModels()
  checkServerStatus()
  const statusInterval = setInterval(() => {
    if (!serverStatus.canStartNewTask) {
      checkServerStatus()
    }
  }, 30000)

  onUnmounted(() => {
    console.log('组件卸载，清理资源...')
    // Step 1 cleanup
    clearInterval(statusInterval)
  })
})

watch(activeStep, (newStep) => {
  if (newStep === 1) {
    // 进入联邦学习步骤时，可以执行一些初始化操作
  }
});

</script>
