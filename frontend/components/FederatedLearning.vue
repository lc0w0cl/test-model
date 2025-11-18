<template>
  <div class="federation-page">
    <div class="content-layout">
      <!-- 左侧节点信息 -->
      <el-card class="nodes-card">
        <div class="nodes-header">
          <h2>节点 ({{ totalParticipants }})</h2>
          <div class="nodes-actions">
            <el-button type="primary" size="small" :disabled="federationStatus.is_running" @click="addNode">添加参与节点</el-button>
            <el-button type="danger" size="small" :disabled="!selectedNode || federationStatus.is_running" @click="removeNode">
              {{ selectedParticipant ? '删除选中参与者' : '删除选中节点' }}
            </el-button>
            <el-button type="success" size="small" :disabled="totalNodesCount < 2 || federationStatus.is_running" @click="startFederation">开始联邦学习</el-button>
            <el-button @click="loadParticipants" :loading="participantsLoading" size="small">
              <el-icon><Refresh /></el-icon>
              
            </el-button>
          </div>
        </div>
        
        <el-empty v-if="participants.length === 0 && !participantsLoading" description="暂无参与节点" />
        
        <div v-if="participantsLoading" class="loading-container">
          <el-skeleton :rows="3" animated />
        </div>
        
        <div class="participants-grid" v-if="participants.length > 0">
          <el-card class="participant-card" v-for="(participant, pIndex) in participants" :key="pIndex">
            <template #header>
              <div class="participant-header">
                <h3>{{ participant.dataname }}</h3>
                <el-tag type="info" size="small">{{ participant.total_count }} 个任务</el-tag>
              </div>
            </template>
            
            <div class="tasks-list">
              <div
                v-for="(task, tIndex) in participant.tasks"
                :key="tIndex"
                class="task-item"
                :class="{ 'selected-task': selectedTaskKey === `${pIndex}-${tIndex}` }"
                @click="selectTask(pIndex, tIndex)"
              >
                <div class="task-header">
                  <div class="task-name">
                    <el-icon><Monitor /></el-icon>
                    <span>{{ getTaskLabel(task.task) }}</span>
                  </div>
                  <div class="task-actions">
                    <el-tag size="small" type="success">{{ task.count }}</el-tag>
                    <el-button
                      type="info"
                      size="small"
                      @click.stop="openDataPreview(pIndex, tIndex)"
                    >
                      数据预览
                    </el-button>
                  </div>
                </div>
              </div>
            </div>
          </el-card>
        </div>
        
      </el-card>

      <!-- 右侧训练日志 -->
      <el-card class="terminal-card">

        <Terminal ref="terminalRef" />
      </el-card>
    </div>
    
    <!-- 节点编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      title="添加参与节点"
      width="50%"
    >
      <el-form :model="currentNode" label-width="120px">
        <el-form-item label="数据集">
          <el-select v-model="currentNode.dataset" placeholder="请选择数据集" @change="handleDatasetChange">
            <el-option label="pascalcontext" value="pascalcontext" />
            <el-option label="nyud" value="nyud"  />
          </el-select>
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="currentNode.taskType" placeholder="请选择任务类型">
            <el-option label="语义分割" value="semseg" />
            <el-option label="边缘检测" value="edge" />
            <el-option label="深度估计" value="depth" :disabled="currentNode.dataset === 'pascalcontext'" />
            <el-option label="法向量估计" value="normals" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveNode">确定</el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 数据预览对话框 -->
    <el-dialog
      v-model="dataPreviewVisible"
      title="数据预览"
      width="80%"
      top="5vh"
    >
      <div v-if="previewLoading" class="preview-loading">
        <el-skeleton :rows="5" animated />
      </div>
      
      <div v-else class="data-preview-container">
        <div v-for="(item, index) in previewImages" :key="index" class="preview-item">
          <div class="preview-header">
            <h3>{{ item.filename }}</h3>
          </div>
          <div class="preview-images">
            <div class="preview-image-item">
              <div class="image-label">原图</div>
              <el-image
                :src="item.imageUrl"
                fit="contain"
                :preview-src-list="[item.imageUrl]"
                loading="lazy"
              >
                <template #error>
                  <div class="image-error">加载失败</div>
                </template>
              </el-image>
            </div>
            <div class="preview-image-item">
              <div class="image-label">边缘检测</div>
              <el-image
                :src="item.edgeUrl"
                fit="contain"
                :preview-src-list="[item.edgeUrl]"
                loading="lazy"
              >
                <template #error>
                  <div class="image-error">加载失败</div>
                </template>
              </el-image>
            </div>
            <div class="preview-image-item">
              <div class="image-label">语义分割</div>
              <el-image
                :src="item.segmentationUrl"
                fit="contain"
                :preview-src-list="[item.segmentationUrl]"
                loading="lazy"
              >
                <template #error>
                  <div class="image-error">加载失败</div>
                </template>
              </el-image>
            </div>
          </div>
        </div>
      </div>

      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dataPreviewVisible = false">关闭</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { Refresh, Monitor } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useWebSocket, WebSocketConfigs } from '~/composables/useWebSocket'
import { useFederatedLearningApi, useInferenceApi } from '~/composables/useModelsApi'
import { useRoute } from 'vue-router'
import Terminal from './Terminal.vue'

// 定义 props
const props = defineProps({
  source: {
    type: String,
    default: 'federation',
    validator: (value) => ['federation', 'workflow'].includes(value)
  }
})

const federatedLearningApi = useFederatedLearningApi()
const inferenceApi = useInferenceApi()
const route = useRoute()

// 参与者数据
const participants = ref([])
const participantsLoading = ref(false)
const totalParticipants = ref(0)
const selectedTaskKey = ref(null)
const selectedParticipant = ref(null)

const selectedNode = computed(() => {
  if (selectedParticipant.value !== null) {
    return selectedParticipant.value
  }
  return null
})

// 计算总节点数
const totalNodesCount = computed(() => {
  return participants.value.reduce((sum, p) => sum + p.total_count, 0)
})

// 节点对话框
const dialogVisible = ref(false)
const currentNode = ref({
  dataset: 'pascalcontext',
  taskType: 'semseg'
})

// 数据预览对话框
const dataPreviewVisible = ref(false)
const previewLoading = ref(false)
const previewImages = ref([])

// 联邦学习运行状态
const federationStatus = ref({
  is_running: false,
  timestamp: null
})
const statusCheckInterval = ref(null)

// 训练终端
const terminalRef = ref(null)

// 查询联邦学习状态
const checkFederationStatus = async () => {
  try {
    const result = await federatedLearningApi.getFederationStatus()
    if (result.status === 'success') {
      federationStatus.value = {
        is_running: result.data.is_running || false,
        timestamp: result.data.timestamp || null
      }
    } else {
      console.warn('状态查询失败:', result.message)
    }
  } catch (error) {
    console.error('查询联邦学习状态失败:', error)
  }
}

// 开始状态查询定时器
const startStatusCheck = () => {
  checkFederationStatus()
  statusCheckInterval.value = setInterval(() => {
    checkFederationStatus()
  }, 5000)
}

// 停止状态查询定时器
const stopStatusCheck = () => {
  if (statusCheckInterval.value) {
    clearInterval(statusCheckInterval.value)
    statusCheckInterval.value = null
  }
}

// 加载参与者列表
const loadParticipants = async () => {
  try {
    participantsLoading.value = true
    let result
    if (props.source === 'workflow') {
      result = await federatedLearningApi.getWorkflowParticipants()
    } else {
      result = await federatedLearningApi.getParticipants()
    }
    if (result.status === 'success') {
      participants.value = result.data.participants || []
      totalParticipants.value = result.data.total_participants || 0
    } else {
      throw new Error(result.message || '参与者加载失败')
    }
  } catch (error) {
    console.error('加载参与者列表失败:', error)
    ElMessage.error(`加载参与者列表失败: ${error.message}`)
  } finally {
    participantsLoading.value = false
  }
}

// 暴露方法给父组件
defineExpose({
  loadParticipants
})

// 选择任务
const selectTask = (participantIndex, taskIndex) => {
  const taskKey = `${participantIndex}-${taskIndex}`
  if (selectedTaskKey.value === taskKey) {
    selectedTaskKey.value = null
    selectedParticipant.value = null
  } else {
    selectedTaskKey.value = taskKey
    const participant = participants.value[participantIndex]
    const task = participant.tasks[taskIndex]
    selectedParticipant.value = {
      participantIndex,
      taskIndex,
      dataname: participant.dataname,
      task: task.task
    }
  }
}

// 获取任务标签
const getTaskLabel = (task) => {
  const taskMap = {
    'edge': '边缘检测',
    'semseg': '语义分割',
    'depth': '深度估计',
    'normals': '法向量估计',
    'classification': '分类',
    'detection': '检测',
    'segmentation': '分割',
    'recognition': '识别'
  }
  return taskMap[task] || task
}

// 处理数据集变化
const handleDatasetChange = (dataset) => {
  // 如果选择了pascalcontext且当前任务类型是depth，自动切换到semseg
  if (dataset === 'pascalcontext' && currentNode.value.taskType === 'depth') {
    currentNode.value.taskType = 'semseg'
    ElMessage.info('pascalcontext数据集不支持深度估计，已自动切换为语义分割')
  }
}

// 添加节点
const addNode = () => {
  currentNode.value = {
    dataset: 'pascalcontext',
    taskType: 'semseg'
  }
  dialogVisible.value = true
}

// 保存节点
const saveNode = async () => {
  await addParticipant()
}

// 添加参与者
const addParticipant = async () => {
  try {
    let result
    if (props.source === 'workflow') {
      result = await federatedLearningApi.addWorkflowParticipant({
        dataname: currentNode.value.dataset,
        task: currentNode.value.taskType
      })
    } else {
      result = await federatedLearningApi.addParticipant({
        dataname: currentNode.value.dataset,
        task: currentNode.value.taskType
      })
    }
    if (result.status === 'success') {
      ElMessage.success(result.message || '参与者添加成功')
      dialogVisible.value = false
      await loadParticipants()
    } else {
      throw new Error(result.message || '添加失败')
    }
  } catch (error) {
    console.error('添加参与者失败:', error)
    ElMessage.error(`添加参与者失败: ${error.message}`)
  }
}

// 删除参与者
const removeParticipant = async () => {
  if (!selectedParticipant.value) return
  try {
    const config_type = props.source === 'workflow' ? 'workflow' : 'default'
    const result = await federatedLearningApi.removeParticipant({
      dataname: selectedParticipant.value.dataname,
      task: selectedParticipant.value.task,
      config_type: config_type
    })
    if (result.status === 'success') {
      ElMessage.success(result.message || '参与者删除成功')
      selectedTaskKey.value = null
      selectedParticipant.value = null
      await loadParticipants()
    } else {
      throw new Error(result.message || '删除失败')
    }
  } catch (error) {
    console.error('删除参与者失败:', error)
    ElMessage.error(`删除参与者失败: ${error.message}`)
  }
}

// 删除选中节点
const removeNode = async () => {
  if (selectedParticipant.value !== null) {
    await removeParticipant()
  }
}

// 打开数据预览对话框
const openDataPreview = async (participantIndex, taskIndex) => {
  const participant = participants.value[participantIndex]
  const task = participant.tasks[taskIndex]
  
  dataPreviewVisible.value = true
  previewLoading.value = true
  previewImages.value = []
  
  try {
    // 1. 获取随机图片列表
    const filenames = await inferenceApi.getRandomImages()
    if (!filenames || filenames.length === 0) {
      throw new Error('获取随机图片失败')
    }
    
    // 2. 为每张图片构建URL
    const baseUrl = 'http://localhost:5002'
    previewImages.value = filenames.map((filename) => {
      return {
        filename,
        imageUrl: `${baseUrl}/api/inference/images/${filename}?type=images`,
        edgeUrl: `${baseUrl}/api/inference/images/${filename}?type=edge`,
        segmentationUrl: `${baseUrl}/api/inference/images/${filename}?type=segmentation`
      }
    })
    
  } catch (error) {
    console.error('加载数据预览失败:', error)
    ElMessage.error(`加载数据预览失败: ${error.message}`)
  } finally {
    previewLoading.value = false
  }
}

// 开始联邦学习
const startFederation = async () => {
  const totalNodes = participants.value.reduce((sum, p) => sum + p.total_count, 0)
  if (totalNodes < 2) {
    ElMessage.warning('至少需要2个节点才能开始联邦学习')
    return
  }
  if (terminalRef.value) {
    terminalRef.value.clear()
  }
  setupTrainingWebSocketListener()
  try {
    // 根据 source 决定是否传入 type 参数
    const type = props.source === 'workflow' ? 'workflow' : ''
    const result = await federatedLearningApi.startFederation(type)
    if (result.status === 'success') {
      ElMessage.success(result.message || '等待联邦训练开始...............')
    } else {
      throw new Error(result.message || '启动失败')
    }
  } catch (error) {
    console.error('启动联邦学习失败:', error)
    ElMessage.error(`启动联邦学习失败: ${error.message}`)
  }
}

// 使用联邦学习WebSocket连接
const {
  socket: federationSocket,
  isConnected: federationConnected,
  connect: connectFederation,
  disconnect: disconnectFederation,
} = useWebSocket({
  ...WebSocketConfigs.federation,
  events: {
    onConnect: () => {
      console.log('联邦学习WebSocket连接成功')
      if (terminalRef.value) {
        terminalRef.value.writeln('联邦学习WebSocket连接成功')
      }
    },
    onDisconnect: () => {
      console.log('联邦学习WebSocket连接断开')
      if (terminalRef.value) {
        terminalRef.value.writeln('警告: 联邦学习WebSocket连接断开')
      }
    },
    onError: (error) => {
      console.error('联邦学习WebSocket错误:', error)
      if (terminalRef.value) {
        terminalRef.value.writeln(`错误: WebSocket连接错误: ${error}`)
      }
    },
    customEvents: {
      'federation': (data) => {
        console.log('收到 federation 事件:', data)
        try {
          // 处理联邦学习消息
          if (data && data.content) {
            if (terminalRef.value) {
              terminalRef.value.writeln(data.content)
            }
          } else {
            console.warn('收到无效的消息格式:', data)
          }
        } catch (error) {
          console.error('处理训练消息失败:', error)
          if (terminalRef.value) {
            terminalRef.value.writeln(`错误: 消息处理失败: ${JSON.stringify(data)}`)
          }
        }
      }
    }
  }
})

// 设置WebSocket监听训练消息
const setupTrainingWebSocketListener = async () => {
  try {
    if (federationConnected.value) {
      console.log('WebSocket已连接，跳过重复连接')
      return
    }
    await connectFederation()
    console.log(`联邦学习WebSocket训练消息监听已设置 (来源: ${props.source})`)
  } catch (error) {
    console.error('设置联邦学习WebSocket失败:', error)
    if (terminalRef.value) {
      terminalRef.value.writeln(`错误: WebSocket设置失败: ${error.message}`)
    }
  }
}


// 清空训练日志
const clearTrainingMessages = () => {
  if (terminalRef.value) {
    terminalRef.value.clear()
  }
}


// 断开联邦学习WebSocket连接
const disconnectFederationWebSocket = () => {
  disconnectFederation()
  console.log('联邦学习WebSocket连接已断开')
}

onMounted(() => {
  loadParticipants()
  startStatusCheck()
  // 无论是哪个页面都建立WebSocket连接
  setupTrainingWebSocketListener()
})

// 监听路由变化，根据来源管理WebSocket连接
watch(() => route.name, (newRouteName) => {
  // 判断是否应该保持连接
  const shouldConnect =
    (props.source === 'federation' && newRouteName === 'federation') ||
    (props.source === 'workflow' && newRouteName === 'workflow')
  
  if (shouldConnect) {
    // 应该保持连接，如果未连接则建立连接
    if (!federationConnected.value) {
      setupTrainingWebSocketListener()
    }
  } else {
    // 不应该保持连接，如果已连接则断开
    if (federationConnected.value) {
      disconnectFederationWebSocket()
    }
  }
})

onUnmounted(() => {
  console.log('组件卸载，清理资源...')
  disconnectFederationWebSocket()
  stopStatusCheck()
})
</script>

<style scoped>
.federation-page {
  padding: 20px;
}

.content-layout {
  display: flex;
  gap: 20px;
  width: 100%;
}

.nodes-card {
  flex: 0.6;
  min-width: 0;
  max-height: calc(100vh - 200px);
  overflow-y: auto;
}

.terminal-card {
  flex: 1;
  min-width: 0;
}

.terminal-card :deep(.el-card__body) {
  padding: 0;
  height: calc(100vh - 280px);
}

.nodes-container {
  padding: 0;
}

.nodes-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.nodes-header h2 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.nodes-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.loading-container {
  padding: 20px;
}

.participants-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.participant-card {
  transition: all 0.3s;
}

.participant-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.participant-header h3 {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.tasks-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.task-item {
  padding: 12px;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.3s;
  background-color: #fff;
}

.task-item:hover {
  border-color: #409eff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.15);
}

.task-item.selected-task {
  border-color: #409eff;
  background-color: #f0f7ff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.25);
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.task-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  font-size: 14px;
  color: #303133;
}

.task-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 响应式设计 */
@media (max-width: 1024px) {
  .content-layout {
    flex-direction: column;
  }

  .nodes-card,
  .terminal-card {
    width: 100%;
    max-height: none;
  }
}


.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

/* 数据预览样式 */
.preview-loading {
  padding: 40px;
}

.data-preview-container {
  max-height: 70vh;
  overflow-y: auto;
}

.preview-item {
  margin-bottom: 30px;
  padding-bottom: 30px;
  border-bottom: 1px solid #ebeef5;
}

.preview-item:last-child {
  border-bottom: none;
}

.preview-header {
  margin-bottom: 15px;
}

.preview-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.preview-images {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}

.preview-image-item {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.image-label {
  font-size: 14px;
  font-weight: 500;
  color: #606266;
  text-align: center;
}

.preview-image-item :deep(.el-image) {
  width: 100%;
  height: 200px;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  overflow: hidden;
}

.image-error {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  background-color: #f5f7fa;
  color: #909399;
  font-size: 14px;
}

/* 响应式设计 */
@media (max-width: 1024px) {
  .preview-images {
    grid-template-columns: 1fr;
  }
}
</style>