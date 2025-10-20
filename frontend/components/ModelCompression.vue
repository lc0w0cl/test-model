<template>
  <div class="compression-page">
    <div class="compression-set">
      <el-card class="compression-card">
        <template #header>
          <div class="card-header">
            <h2>模型压缩配置</h2>
          </div>
        </template>

        <el-form :model="compressionForm" label-width="120px">
          <!-- 服务器状态提示 -->
          <el-form-item v-if="!serverStatus.canStartNewTask">
            <el-alert
              :title="`服务器状态: ${serverStatus.message}`"
              type="warning"
              :closable="false"
              show-icon
            >
              <template v-if="serverStatus.taskInfo">
                <p>当前任务阶段: {{ serverStatus.taskInfo.phase }}</p>
                <p>开始时间: {{ new Date(serverStatus.taskInfo.start_time).toLocaleString() }}</p>
              </template>
            </el-alert>
          </el-form-item>

          <!-- 模型选择 -->
          <el-form-item label="选择模型" required>
            <el-select
              v-model="compressionForm.selectedModel"
              placeholder="请选择要压缩的模型"
              style="width: 100%"
              :loading="modelsLoading"
              :disabled="isDisabled"
              @change="handleModelChange"
            >
              <el-option
                v-for="model in availableModels"
                :key="model.path"
                :label="model.name"
                :value="model.path"
                :disabled="isDisabled"
              >
                <div class="model-option">
                  <div class="model-info">
                    <span class="model-name">{{ model.name }}</span>
                  </div>
                </div>
              </el-option>
            </el-select>
            <div v-if="selectedModelInfo && source === 'standalone'" class="selected-model-info">
              <el-descriptions :column="2" size="middle">
                <el-descriptions-item label="模型名称">{{ selectedModelInfo.name }}</el-descriptions-item>
                <el-descriptions-item label="大小">{{ selectedModelInfo.size_mb }} MB</el-descriptions-item>
                <template v-if="parsedMetrics && Object.keys(parsedMetrics).length > 0">
                  <el-descriptions-item
                    v-for="(value, key) in parsedMetrics"
                    :key="key"
                    :label="key"
                  >
                    {{ value }}
                  </el-descriptions-item>
                </template>
                <el-descriptions-item v-else label="性能指标">暂无数据</el-descriptions-item>
              </el-descriptions>
            </div>
          </el-form-item>
          
          <!-- 压缩算法选择 -->
          <el-form-item label="压缩算法">
            <el-select 
              v-model="compressionForm.algorithm" 
              placeholder="请选择压缩算法"
              :disabled="isDisabled"
            >
              <!-- <el-option label="量化压缩 (Quantization)" value="quantization" />
              <el-option label="知识蒸馏 (Distillation)" value="distillation" /> -->
              <el-option label="剪枝 (prune_pt)" value="prune_pt" />
              <!-- <el-option label="低秩分解 (Low-rank)" value="lowrank" /> -->
            </el-select>
          </el-form-item>
          
          <!-- 压缩率选择 -->
          <el-form-item label="压缩率">
            <el-radio-group 
              v-model="compressionForm.compressionRate"
              :disabled="isDisabled"
            >
              <el-radio-button value="10">10%</el-radio-button>
              <el-radio-button value="20">20%</el-radio-button>
              <el-radio-button value="30">30%</el-radio-button>
              <el-radio-button value="40">40%</el-radio-button>
              <el-radio-button value="50">50%</el-radio-button>
            </el-radio-group>
            <div class="compression-hint">
              <el-alert
                title="最大压缩率不大于50%，以保证模型性能"
                type="info"
                :closable="false"
                show-icon
              />
            </div>
          </el-form-item>
          
          <!-- 数据集选择 -->
          <el-form-item label="数据集" v-if="source=='workflow'">
            <el-select
              v-model="compressionForm.dataset"
              placeholder="请选择数据集"
              :disabled="isDisabled"
            >
              <el-option label="cityscapes" value="cityscapes" />
              <el-option label="nyuv2_3" value="nyuv2_3" />
              <el-option label="taskonomy" value="taskonomy" />
            </el-select>
          </el-form-item>

          <!-- 开始压缩 -->
          <el-form-item>
            <el-button
              type="primary"
              @click="startCompression"
              :disabled="!compressionForm.selectedModel || isDisabled"
              :loading="compressionStatus.inProgress"
              size="large"
            >
              {{ compressionStatus.inProgress ? '压缩中...' : '开始压缩' }}
            </el-button>
            <el-button
              v-if="!compressionStatus.inProgress && !compressionStatus.completed"
              @click="resetForm"
              :disabled="!compressionForm.selectedModel || isDisabled"
            >
              重置配置
            </el-button>
            <el-button
              v-if="!serverStatus.canStartNewTask"
              @click="checkServerStatus"
              :loading="serverStatus.loading"
              size="small"
              type="info"
            >
              刷新状态
            </el-button>
          </el-form-item>
        </el-form>

        <!-- 压缩提示信息 -->
        <div v-if="compressionForm.selectedModel && !compressionStatus.inProgress && !compressionStatus.completed" class="compression-info">
          <el-alert
            title="压缩说明"
            type="info"
            :closable="false"
          >
            <p>• 压缩完成后，新模型将自动添加到模型列表中</p>
            <p>• 您可以在模型列表中对压缩后的模型进行性能评估</p>
            <p>• 建议压缩率不要超过50%，以保证模型性能</p>
          </el-alert>
        </div>
      </el-card>
    </div>
    <div class="compression-log">
      <!-- 压缩消息显示 -->
      <div class="compression-messages">
        <el-card>
          <template #header>
            <div class="message-header">
              <h2>压缩进度消息</h2>
              <el-button size="small" @click="clearMessages">清空消息</el-button>
            </div>
          </template>
          <div class="messages-container" ref="messagesContainer">
            <div 
              v-for="(message, index) in compressionMessages" 
              :key="index" 
              class="message-item"
              :class="getMessageClass(message.level)"
            >
              <span class="message-timestamp">[{{ formatTimestamp(message.timestamp) }}]</span>
              <span class="message-content">{{ message.message }}</span>
            </div>
            <div v-if="compressionMessages.length === 0" class="no-messages">
              等待压缩消息...
            </div>
          </div>
        </el-card>
      </div>
      
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { Folder, Plus } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useWorkflowCompressionApi } from '~/composables/useWorkflowCompressionApi'
import { useWebSocket, WebSocketConfigs } from '~/composables/useWebSocket'

// Props and Emits
const props = defineProps({
  allModels: {
    type: Array,
    required: true
  },
  modelsLoading: {
    type: Boolean,
    required: true
  },
  serverStatus: {
    type: Object,
    required: true
  },
  source: {
    type: String,
    default: 'workflow',
    validator: (value) => ['workflow', 'standalone'].includes(value)
  }
})

const emit = defineEmits(['compression-completed', 'check-server-status', 'load-models'])

// API composables
const modelsApi = useModelsApi()
const apiConfig = useApiConfig()
const workflowApi = props.source === 'workflow' ? useWorkflowCompressionApi() : null

// WebSocket 连接 (workflow 模式使用 federation 服务器)
const workflowWebSocket = props.source === 'workflow' ? useWebSocket({
  ...WebSocketConfigs.federation,
  autoConnect: false,
  showMessages: false
}) : null

// 表单数据
const compressionForm = reactive({
  selectedModel: null,
  algorithm: 'prune_pt',
  compressionRate: '30',
  dataset: 'cityscapes',
  batchSize: 32,
  precision: 'fp16'
})

// 压缩状态
const compressionStatus = reactive({
  inProgress: false,
  completed: false,
  progress: 0,
  statusText: ''
})

// 压缩消息
const compressionMessages = ref([])
const messagesContainer = ref(null)


// 计算属性
const availableModels = computed(() => {
  // workflow 模式下固定只有 swin-t 模型
  if (props.source === 'workflow') {
    return [{ name: 'swin-t', path: 'swin-t' }]
  }
  return props.allModels
})

const selectedModelInfo = computed(() => {
  if (!compressionForm.selectedModel) return null;

  // compressionForm.selectedModel 现在是完整路径
  const selectedPath = compressionForm.selectedModel;

  // workflow 模式下，如果选择的是 swin-t，直接返回
  if (props.source === 'workflow' && selectedPath === 'swin-t') {
    return {
      name: 'swin-t',
      path: 'swin-t',
      type: 'unknown'
    };
  }

  const model = props.allModels.find(m => m.path === selectedPath);
  if (model) {
    return {
      ...model,
      type: 'unknown' // Type information is no longer available from the API
    };
  }

  return null;
});

// 解析性能指标
const parsedMetrics = computed(() => {
  if (!selectedModelInfo.value || !selectedModelInfo.value.metrics) {
    return null;
  }
  
  const metricsStr = selectedModelInfo.value.metrics;
  
  // 如果已经是对象，直接返回
  if (typeof metricsStr === 'object') {
    return metricsStr;
  }
  
  // 如果是字符串，尝试解析
  if (typeof metricsStr === 'string' && metricsStr.trim()) {
    try {
      // 将 Python 字典格式转换为 JSON 格式
      const jsonStr = metricsStr.replace(/'/g, '"');
      return JSON.parse(jsonStr);
    } catch (error) {
      console.error('解析性能指标失败:', error);
      return null;
    }
  }
  
  return null;
});

const isDisabled = computed(() => {
  return !props.serverStatus.canStartNewTask || compressionStatus.inProgress
})

const checkServerStatus = () => {
  emit('check-server-status')
}

const getTypeLabel = (type) => {
  const typeMap = {
    'text-generation': '文本生成',
    'image-recognition': '图像识别',
    'speech-recognition': '语音识别',
    'multimodal': '多模态'
  }
  return typeMap[type] || type
}

const getAlgorithmLabel = (algorithm) => {
  const algorithmMap = {
    'quantization': '量化压缩',
    'distillation': '知识蒸馏',
    'pruning': '剪枝',
    'lowrank': '低秩分解'
  }
  return algorithmMap[algorithm] || algorithm
}

const generateCompressedModelName = (originalName, algorithm, rate) => {
  const algorithmShort = {
    'quantization': 'Q',
    'distillation': 'D',
    'pruning': 'P',
    'lowrank': 'LR'
  }
  const shortAlg = algorithmShort[algorithm] || algorithm.toUpperCase()
  const ratePercent = Math.round(parseFloat(rate) * 100)
  return `${originalName}-${shortAlg}${ratePercent}`
}

const addCompressionMessage = (message) => {
  compressionMessages.value.push(message)
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const clearMessages = () => {
  compressionMessages.value = []
}

const formatTimestamp = (timestamp) => {
  try {
    const date = new Date(timestamp)
    return date.toLocaleTimeString('zh-CN', { 
      hour12: false,
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    })
  } catch (error) {
    return timestamp
  }
}

const getMessageClass = (level) => {
  switch (level) {
    case 'error': return 'message-error'
    case 'warning': return 'message-warning'
    case 'success': return 'message-success'
    default: return 'message-info'
  }
}

let websocketListener = null
let reconnectTimer = null
let maxReconnectAttempts = 5
let reconnectAttempts = 0

const setupWebSocketListener = () => {
  cleanupWebSocketListener()

  // workflow 模式使用 federation WebSocket
  if (props.source === 'workflow' && workflowWebSocket) {
    console.log('工作流模式: 建立 federation WebSocket 连接')
    
    // 连接到 federation 服务器
    workflowWebSocket.connect().then(() => {
      console.log('工作流 WebSocket 连接成功')
      
      // 监听 workflow_compress 消息
      workflowWebSocket.on('workflow_compress', (data) => {
        console.log('收到 workflow_compress 消息:', data)
        if (compressionStatus.inProgress) {
          addCompressionMessage({
            level: 'info',
            message: data.data || data.message || JSON.stringify(data),
            timestamp: new Date().toISOString()
          })
          
          // 检查是否完成
          const message = data.data || data.message || ''
          if (message.includes('完成') || message.includes('completed')) {
            setTimeout(() => {
              completeCompression()
            }, 1000)
          }
        }
      })
    }).catch(err => {
      console.error('工作流 WebSocket 连接失败:', err)
      addCompressionMessage({
        level: 'error',
        message: '无法连接到服务器，请检查网络',
        timestamp: new Date().toISOString()
      })
    })
    return
  }

  // 独立模式使用原有 WebSocket
  if (props.source === 'standalone') {
    const checkWebSocket = () => {
      return window.$websocket && window.$websocket.socket.value && window.$websocket.socket.value.connected
    }
    if (checkWebSocket()) {
      const socket = window.$websocket.socket.value
      websocketListener = (data) => {
        if (data.type === 'system' && compressionStatus.inProgress) {
          addCompressionMessage({
            level: data.level || 'info',
            message: data.message,
            timestamp: data.timestamp || new Date().toISOString()
          })
          if (data.message.includes('压缩完成') || data.message.includes('完成')) {
            setTimeout(() => {
              completeCompression()
            }, 1000)
          }
        }
      }
      socket.on('system_message', websocketListener)
      socket.on('disconnect', () => {
        console.warn('WebSocket连接断开')
        if (compressionStatus.inProgress) {
          addCompressionMessage({
            level: 'warning',
            message: '与服务器连接断开，正在尝试重连...',
            timestamp: new Date().toISOString()
          })
          attemptReconnect()
        }
      })
      socket.on('connect', () => {
        console.log('WebSocket重连成功')
        reconnectAttempts = 0
        if (compressionStatus.inProgress) {
          addCompressionMessage({
            level: 'success',
            message: '与服务器连接已恢复',
            timestamp: new Date().toISOString()
          })
        }
      })
      console.log('WebSocket监听器已设置')
    } else {
      console.warn('WebSocket未连接，尝试重连...')
      attemptReconnect()
    }
  }
}

const cleanupWebSocketListener = () => {
  // 清理 workflow WebSocket
  if (props.source === 'workflow' && workflowWebSocket) {
    workflowWebSocket.off('workflow_compress')
    workflowWebSocket.disconnect()
    console.log('工作流 WebSocket 监听器已清理')
  }
  
  // 清理 standalone WebSocket
  if (websocketListener && window.$websocket && window.$websocket.socket.value) {
    const socket = window.$websocket.socket.value
    socket.off('system_message', websocketListener)
    socket.off('disconnect')
    socket.off('connect')
    websocketListener = null
    console.log('独立模式 WebSocket 监听器已清理')
  }
  
  if (reconnectTimer) {
    clearTimeout(reconnectTimer)
    reconnectTimer = null
  }
}

const attemptReconnect = () => {
  if (reconnectAttempts >= maxReconnectAttempts) {
    console.error('WebSocket重连失败，已达到最大重试次数')
    if (compressionStatus.inProgress) {
      addCompressionMessage({
        level: 'error',
        message: '无法连接到服务器，请检查网络连接或刷新页面',
        timestamp: new Date().toISOString()
      })
    }
    return
  }
  
  reconnectAttempts++
  const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), 10000)
  reconnectTimer = setTimeout(() => {
    if (compressionStatus.inProgress) {
      console.log(`尝试第${reconnectAttempts}次重连 (${props.source} 模式)...`)
      setupWebSocketListener()
    }
  }, delay)
}

const completeCompression = () => {
  const selectedModel = selectedModelInfo.value
  const newModelName = generateCompressedModelName(
    selectedModel.name,
    compressionForm.algorithm,
    compressionForm.compressionRate
  )
  compressionStatus.completed = true
  compressionStatus.inProgress = false
  cleanupWebSocketListener()
  emit('compression-completed', { newModelName })
}

const handleModelChange = (modelId) => {
  compressionStatus.completed = false
  if (modelId) {
    ElMessage.success('模型选择成功，可以开始配置压缩参数')
  }
}

const resetForm = () => {
  compressionForm.selectedModel = null
  compressionForm.algorithm = 'quantization'
  compressionForm.compressionRate = '0.3'
  compressionForm.dataset = 'cityscapes'
  compressionForm.batchSize = 32
  compressionForm.precision = 'fp16'
  compressionStatus.completed = false
  compressionStatus.inProgress = false
  compressionStatus.progress = 0
  ElMessage.success('配置已重置')
}

const startCompression = async () => {
  if (!compressionForm.selectedModel) {
    ElMessage.warning('请先选择要压缩的模型')
    return
  }
  const selectedModel = selectedModelInfo.value
  if (!selectedModel) {
    ElMessage.error('选择的模型不存在')
    return
  }
  try {
    cleanupWebSocketListener()
    reconnectAttempts = 0
    compressionStatus.inProgress = true
    compressionStatus.completed = false
    clearMessages()

    // workflow 和 standalone 都建立 WebSocket 连接
    setupWebSocketListener()

    ElMessage.success('压缩任务已启动，正在连接后端服务...')

    let response

    if (props.source === 'workflow' && workflowApi) {
      // 使用 Workflow API
      const payload = {
        model_id: compressionForm.selectedModel,
        algorithm: compressionForm.algorithm,
        compression_rate: parseFloat(compressionForm.compressionRate),
        dataset: compressionForm.dataset,
        batch_size: compressionForm.batchSize,
        precision: compressionForm.precision
      }

      const task = await workflowApi.startCompression(payload)
      response = { ok: true, json: () => ({ status: 'success', data: task }) }
    } else if (props.source === 'standalone') {
      // 使用 useModelsApi 中的压缩 API
      response = await modelsApi.startCompression({
        model_id: compressionForm.selectedModel,
        algorithm: compressionForm.algorithm,
        compression_rate: parseFloat(compressionForm.compressionRate),
        dataset: compressionForm.dataset,
        batch_size: compressionForm.batchSize,
        precision: compressionForm.precision
      })
    } else {
      throw new Error('无法确定 API 类型')
    }

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    addCompressionMessage({
      level: 'info',
      message: '压缩任务已提交，等待后端处理...',
      timestamp: new Date().toISOString()
    })
  } catch (error) {
    console.error('压缩失败:', error)
    ElMessage.error(`压缩失败: ${error.message}`)
    compressionStatus.inProgress = false
    cleanupWebSocketListener()
    addCompressionMessage({
      level: 'error',
      message: `压缩启动失败: ${error.message}`,
      timestamp: new Date().toISOString()
    })
  }
}

const goToModelList = () => {
  if (props.source === 'standalone') {
    // 独立页面跳转到独立的模型列表或刷新当前页面
    navigateTo('/compression')
  } else {
    // 工作流程跳转到模型管理页面
    navigateTo('/models')
  }
}

const startNewCompression = () => {
  cleanupWebSocketListener()
  compressionForm.selectedModel = null
  compressionStatus.inProgress = false
  compressionStatus.completed = false
  compressionStatus.progress = 0
  clearMessages()
  ElMessage.success('已重置，可以开始新的压缩任务')
}

onMounted(() => {
  // workflow 和 standalone 都支持在服务器忙碌时建立连接
  if (props.serverStatus.status !== 'idle' && !props.serverStatus.canStartNewTask) {
    compressionStatus.inProgress = true
    setupWebSocketListener()
  }
})

onUnmounted(() => {
  cleanupWebSocketListener()
  compressionStatus.inProgress = false
  reconnectAttempts = 0
})
</script>

<style scoped>
.compression-page {
  display: flex;
  gap: 20px;
  width: 100%;
}

.compression-set {
  flex: 1;
  min-width: 0;
}

.compression-log {
  flex: 1;
  min-width: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h2 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.compression-hint {
  margin-top: 10px;
}

.compression-info {
  margin: 20px 0;
}

.model-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.model-info {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.model-name {
  font-weight: 500;
  color: #303133;
}

.selected-model-info {
  width: 100%;
  margin-top: 15px;
  padding: 15px;
  background-color: #f8f9fa;
  border-radius: 6px;
  border: 1px solid #e9ecef;
}

.message-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.message-header h2 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.messages-container {
  max-height: 400px;
  overflow-y: auto;
  padding: 10px;
  background-color: #f8f9fa;
  border-radius: 4px;
  border: 1px solid #e9ecef;
}

.message-item {
  margin-bottom: 8px;
  padding: 8px 12px;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
  font-size: 14px;
  line-height: 1.4;
}

.message-info {
  background-color: #e3f2fd;
  border-left: 4px solid #2196f3;
  color: #1976d2;
}

.message-success {
  background-color: #e8f5e8;
  border-left: 4px solid #4caf50;
  color: #2e7d32;
}

.message-warning {
  background-color: #fff3e0;
  border-left: 4px solid #ff9800;
  color: #f57c00;
}

.message-error {
  background-color: #ffebee;
  border-left: 4px solid #f44336;
  color: #c62828;
}

.message-timestamp {
  font-weight: bold;
  margin-right: 8px;
  opacity: 0.8;
}

.message-content {
  word-break: break-word;
}

.no-messages {
  text-align: center;
  color: #909399;
  font-style: italic;
  padding: 20px;
}

.compression-result {
  margin-top: 20px;
}

.result-actions {
  display: flex;
  gap: 10px;
  justify-content: center;
  margin-top: 20px;
}

/* 响应式设计 */
@media (max-width: 1024px) {
  .compression-page {
    flex-direction: column;
  }

  .compression-set,
  .compression-log {
    width: 100%;
  }
}
</style>