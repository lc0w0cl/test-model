<template>
  <div class="federation-page">
    <el-card class="main-card">
      <div class="control-panel">
        <el-row :gutter="20" class="control-row">
          <el-col :span="18">
            <el-button type="primary" :disabled="federationStatus.is_running" @click="addNode">添加参与节点</el-button>
            <el-button type="danger" :disabled="!selectedNode || federationStatus.is_running" @click="removeNode">
              {{ selectedParticipant ? '删除选中参与者' : '删除选中节点' }}
            </el-button>
          </el-col>
          <el-col :span="6" class="text-right">
            <el-button type="success" :disabled="totalNodesCount < 2 || federationStatus.is_running" @click="startFederation">开始联邦学习</el-button>
          </el-col>
        </el-row>
      </div>
      
      <div class="nodes-container" v-show="!federationStatus.is_running">
        <div class="nodes-header">
          <h2>参与节点 ({{ totalParticipants }})</h2>
          <el-button @click="loadParticipants" :loading="participantsLoading" size="small">
            <el-icon><Refresh /></el-icon>
            刷新节点列表
          </el-button>
        </div>
        
        <el-empty v-if="participants.length === 0 && !participantsLoading" description="暂无参与节点" />
        
        <div v-if="participantsLoading" class="loading-container">
          <el-skeleton :rows="3" animated />
        </div>
        
        <el-row :gutter="20" v-else-if="participants.length > 0">
          <el-col :xs="24" :sm="12" :md="8" :lg="6" v-for="(participant, pIndex) in participants" :key="pIndex" class="participant-col">
            <el-card class="participant-card">
              <template #header>
                <div class="participant-header">
                  <h3>数据集: {{ participant.dataname }}</h3>
                  <el-tag type="info">{{ participant.total_count }} 个任务</el-tag>
                </div>
              </template>
              
              <div class="tasks-container">
                <div v-for="(task, tIndex) in participant.tasks" :key="tIndex" class="task-item">
                  <el-card 
                    class="task-card" 
                    :class="{ 'selected-task': selectedTaskKey === `${pIndex}-${tIndex}` }"
                    @click="selectTask(pIndex, tIndex)"
                    shadow="hover"
                  >
                    <div class="task-info">
                      <div class="task-name">
                        <el-icon><Monitor /></el-icon>
                        <span>{{ getTaskLabel(task.task) }}</span>
                      </div>
                      <el-tag size="small" type="success">{{ task.count }} 个节点</el-tag>
                    </div>
                    <div class="task-details">
                      <el-descriptions :column="1" size="small">
                        <el-descriptions-item label="任务类型">{{ getTaskLabel(task.task) }}</el-descriptions-item>
                        <el-descriptions-item label="数据集">{{ participant.dataname }}</el-descriptions-item>
                        <el-descriptions-item label="节点数量">{{ task.count }}</el-descriptions-item>
                      </el-descriptions>
                    </div>
                  </el-card>
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>
        
        <!-- 模拟节点部分 -->
        <div class="simulated-nodes-section" v-if="nodes.length > 0">
          <el-divider content-position="left">模拟节点</el-divider>
          <el-row :gutter="20">
            <el-col :xs="24" :sm="12" :md="8" :lg="6" v-for="(node, index) in nodes" :key="`sim-${index}`" class="node-col">
              <el-card 
                class="node-card" 
                :class="{ 'selected-node': selectedNodeIndex === index }"
                @click="selectNode(index)"
              >
                <template #header>
                  <div class="node-header">
                    <h3>节点 {{ node.id }}</h3>
                    <el-tag :type="nodeStatusType(node.status)">{{ nodeStatusText(node.status) }}</el-tag>
                  </div>
                </template>
                
                <el-descriptions :column="1">
                  <el-descriptions-item label="数据集">
                    {{ node.dataset }}
                  </el-descriptions-item>
                  <el-descriptions-item label="任务类型">
                    {{ getTaskTypeLabel(node.taskType) }}
                  </el-descriptions-item>
                </el-descriptions>

                <div class="node-actions">
                  <el-button size="small" @click.stop="editNode(index)">编辑</el-button>
                  <el-button size="small" type="danger" @click.stop="removeNodeAt(index)">删除</el-button>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </div>
      </div>

      <div class="federation-results" v-if="showTrainingResults">
        <h2>联邦学习训练</h2>
        <el-card class="training-messages-card">
          <div class="messages-header">
            <h3>训练日志</h3>
            <div class="header-buttons">
              <el-button @click="clearTrainingMessages" size="small" type="info">
                清空日志
              </el-button>
              <el-button @click="closeTrainingResults" size="small" type="warning" v-if="!federationStatus.is_running">
                关闭日志
              </el-button>
            </div>
          </div>
          
          <div class="training-messages-container" ref="trainingMessagesContainer">
            <div v-if="trainingMessages.length === 0" class="no-messages">
              暂无训练消息
            </div>
            <div 
              v-for="(message, index) in trainingMessages" 
              :key="index" 
              class="training-message"
              :class="getFederationMessageClass(message.type)"
            >
              <div class="message-header">
                <span class="message-type">{{ getMessageTypeLabel(message.type) }}</span>
                <span class="message-timestamp">{{ formatTimestamp(message.timestamp) }}</span>
              </div>
              <div class="message-content">{{ message.content }}</div>
            </div>
          </div>
        </el-card>
      </div>
    </el-card>
    
    <!-- 节点编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogType === 'add' ? '添加参与节点' : '编辑模拟节点'"
      width="50%"
    >
      <el-form :model="currentNode" label-width="120px">
        <el-form-item label="数据集">
          <el-select v-model="currentNode.dataset" placeholder="请选择数据集">
            <el-option label="pascalcontext" value="pascalcontext" />
            <el-option label="nyud" value="nyud"  />
          </el-select>
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="currentNode.taskType" placeholder="请选择任务类型">
            <el-option label="语义分割" value="semseg" />
            <el-option label="边缘检测" value="edge" />
            <el-option label="深度估计" value="depth" />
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
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { Refresh, Monitor } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useWebSocket, WebSocketConfigs } from '~/composables/useWebSocket'
import { useFederatedLearningApi } from '~/composables/useModelsApi'
import { useRoute } from 'vue-router'

// 定义 props
const props = defineProps({
  source: {
    type: String,
    default: 'federation',
    validator: (value) => ['federation', 'workflow'].includes(value)
  }
})

const federatedLearningApi = useFederatedLearningApi()
const route = useRoute()

// 参与者数据
const participants = ref([])
const participantsLoading = ref(false)
const totalParticipants = ref(0)
const selectedTaskKey = ref(null)
const selectedParticipant = ref(null)

// 模拟节点列表
const nodes = ref([])
const selectedNodeIndex = ref(null)
const selectedNode = computed(() => {
  if (selectedNodeIndex.value !== null) {
    return nodes.value[selectedNodeIndex.value]
  }
  if (selectedParticipant.value !== null) {
    return selectedParticipant.value
  }
  return null
})

// 计算总节点数
const totalNodesCount = computed(() => {
  const participantNodes = participants.value.reduce((sum, p) => sum + p.total_count, 0)
  return participantNodes + nodes.value.length
})

// 节点对话框
const dialogVisible = ref(false)
const dialogType = ref('add')
const currentNode = ref({
  id: '',
  dataset: 'pascalcontext',
  taskType: 'semseg',
  status: 'idle',
  trainingProgress: 0
})

// 联邦学习运行状态
const federationStatus = ref({
  is_running: false,
  timestamp: null
})
const statusCheckInterval = ref(null)

// 训练消息
const trainingMessages = ref([])
const trainingMessagesContainer = ref(null)
const showTrainingResults = ref(false)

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
    selectedNodeIndex.value = null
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

// 添加节点
const addNode = () => {
  dialogType.value = 'add'
  currentNode.value = {
    id: `节点${nodes.value.length + 1}`,
    dataset: 'pascalcontext',
    taskType: 'semseg',
    status: 'idle',
    trainingProgress: 0
  }
  dialogVisible.value = true
}

// 编辑节点
const editNode = (index) => {
  dialogType.value = 'edit'
  currentNode.value = { ...nodes.value[index] }
  dialogVisible.value = true
  selectedNodeIndex.value = index
}

// 保存节点
const saveNode = async () => {
  if (dialogType.value === 'add') {
    await addParticipant()
  } else {
    nodes.value[selectedNodeIndex.value] = { ...currentNode.value }
    dialogVisible.value = false
  }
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
    let result
    if (props.source === 'workflow') {
      result = await federatedLearningApi.removeWorkflowParticipant({
        dataname: selectedParticipant.value.dataname,
        task: selectedParticipant.value.task
      })
    } else {
      result = await federatedLearningApi.removeParticipant({
        dataname: selectedParticipant.value.dataname,
        task: selectedParticipant.value.task
      })
    }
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

// 选择节点
const selectNode = (index) => {
  selectedNodeIndex.value = index === selectedNodeIndex.value ? null : index
  if (selectedNodeIndex.value !== null) {
    selectedTaskKey.value = null
    selectedParticipant.value = null
  }
}

// 删除选中节点
const removeNode = async () => {
  if (selectedNodeIndex.value !== null) {
    removeNodeAt(selectedNodeIndex.value)
  } else if (selectedParticipant.value !== null) {
    await removeParticipant()
  }
}

// 删除特定索引的节点
const removeNodeAt = (index) => {
  nodes.value.splice(index, 1)
  if (selectedNodeIndex.value === index) {
    selectedNodeIndex.value = null
  } else if (selectedNodeIndex.value > index) {
    selectedNodeIndex.value--
  }
}

// 开始联邦学习
const startFederation = async () => {
  const totalNodes = participants.value.reduce((sum, p) => sum + p.total_count, 0) + nodes.value.length
  if (totalNodes < 2) {
    ElMessage.warning('至少需要2个节点才能开始联邦学习')
    return
  }
  trainingMessages.value = []
  showTrainingResults.value = true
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
      addTrainingMessage('success', '联邦学习WebSocket连接成功', new Date().toISOString())
    },
    onDisconnect: () => {
      console.log('联邦学习WebSocket连接断开')
      addTrainingMessage('warning', '联邦学习WebSocket连接断开', new Date().toISOString())
    },
    onError: (error) => {
      console.error('联邦学习WebSocket错误:', error)
      addTrainingMessage('error', `WebSocket连接错误: ${error}`, new Date().toISOString())
    },
    customEvents: {
      'output': (data) => {
        console.log('收到 output 事件:', data)
        try {
          // 后台直接发送的是对象，不需要再解析
          const messageType = data.type || 'info'
          const messageContent = data.content || ''
          const messageTimestamp = data.timestamp || new Date().toISOString()
          addTrainingMessage(messageType, messageContent, messageTimestamp)
        } catch (error) {
          console.error('处理训练消息失败:', error)
          addTrainingMessage('error', `消息处理失败: ${JSON.stringify(data)}`, new Date().toISOString())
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
    addTrainingMessage('error', `WebSocket设置失败: ${error.message}`, new Date().toISOString())
  }
}

// 添加训练消息
const addTrainingMessage = (type, content, timestamp) => {
  const message = {
    type: type || 'info',
    content: content || '',
    timestamp: timestamp || new Date().toISOString()
  }
  const isProgressMessage = content && content.includes('%') && (
    content.includes('s/it') ||
    content.includes('it/s') ||
    content.includes('?it/s') ||
    content.includes('█') || 
    /\d+\/\d+/.test(content)
  )
  
  if (isProgressMessage) {
    let trainingKey = null
    const trainingMatch = content.match(/CR\s+(\d+)\s+Local\s+Epoch\s+(\d+)\s+Net\s+(\d+)\s+Task:\s+(\w+)/)
    if (trainingMatch) {
      const [, cr, epoch, net, taskName] = trainingMatch
      trainingKey = `CR${cr}_Epoch${epoch}_Net${net}_Task${taskName}`
    }
    const evaluatingMatch = content.match(/Evaluating\s+Net\s+(\d+)\s+Task:\s+(\w+)/)
    if (evaluatingMatch) {
      const [, net, taskName] = evaluatingMatch
      trainingKey = `Evaluating_Net${net}_Task${taskName}`
    }
    
    if (trainingKey) {
      const lastProgressIndex = trainingMessages.value.findLastIndex(msg => {
        let msgTrainingKey = null
        const msgTrainingMatch = msg.content.match(/CR\s+(\d+)\s+Local\s+Epoch\s+(\d+)\s+Net\s+(\d+)\s+Task:\s+(\w+)/)
        if (msgTrainingMatch) {
          const [, msgCr, msgEpoch, msgNet, msgTaskName] = msgTrainingMatch
          msgTrainingKey = `CR${msgCr}_Epoch${msgEpoch}_Net${msgNet}_Task${msgTaskName}`
        }
        const msgEvaluatingMatch = msg.content.match(/Evaluating\s+Net\s+(\d+)\s+Task:\s+(\w+)/)
        if (msgEvaluatingMatch) {
          const [, msgNet, msgTaskName] = msgEvaluatingMatch
          msgTrainingKey = `Evaluating_Net${msgNet}_Task${msgTaskName}`
        }
        return msgTrainingKey === trainingKey && msg.content.includes('%') && (msg.content.includes('█') || /\d+\/\d+/.test(msg.content) || msg.content.includes('it/s'))
      })
      
      if (lastProgressIndex !== -1) {
        trainingMessages.value[lastProgressIndex] = message
      } else {
        trainingMessages.value.push(message)
      }
    } else {
      trainingMessages.value.push(message)
    }
  } else {
    trainingMessages.value.push(message)
  }
  
  nextTick(() => {
    if (trainingMessagesContainer.value) {
      trainingMessagesContainer.value.scrollTop = trainingMessagesContainer.value.scrollHeight
    }
  })
}

// 清空训练消息
const clearTrainingMessages = () => {
  trainingMessages.value = []
}

// 关闭训练结果窗口
const closeTrainingResults = () => {
  showTrainingResults.value = false
  trainingMessages.value = []
}

// 获取消息类型标签
const getMessageTypeLabel = (type) => {
  const typeMap = {
    'info': '信息',
    'success': '成功',
    'warning': '警告',
    'error': '错误'
  }
  return typeMap[type] || type
}

// 获取消息样式类
const getFederationMessageClass = (type) => {
  return `message-${type}`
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

// 获取任务类型标签
const getTaskTypeLabel = (taskType) => {
  const taskTypeMap = {
    'depth': '深度估计',
    'edge': '边缘检测',
    'normals': '法向量估计',
    'semseg': '语义分割'
  }
  return taskTypeMap[taskType] || taskType
}

// 节点状态样式
const nodeStatusType = (status) => {
  switch (status) {
    case 'training': return 'warning'
    case 'completed': return 'success'
    case 'failed': return 'danger'
    default: return 'info'
  }
}

// 节点状态文本
const nodeStatusText = (status) => {
  switch (status) {
    case 'training': return '训练中'
    case 'completed': return '已完成'
    case 'failed': return '失败'
    default: return '空闲'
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

.main-card {
  min-height: 600px;
}

.control-panel {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.control-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.text-right {
  text-align: right;
}

.nodes-container {
  margin-bottom: 20px;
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

.loading-container {
  padding: 20px;
}

.participant-col {
  margin-bottom: 16px;
}

.participant-card {
  height: 100%;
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
}

.tasks-container {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.task-item {
  margin-bottom: 0;
}

.task-card {
  cursor: pointer;
  transition: all 0.3s;
  border: 2px solid transparent;
}

.task-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.2);
}

.task-card.selected-task {
  border-color: #409eff;
  background-color: #f0f7ff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.3);
}

.task-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #ebeef5;
}

.task-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 14px;
}

.task-details {
  margin-top: 0;
}

.simulated-nodes-section {
  margin-top: 30px;
}

.node-col {
  margin-bottom: 16px;
}

.node-card {
  cursor: pointer;
  transition: all 0.3s;
  border: 2px solid transparent;
  height: 100%;
}

.node-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.2);
}

.node-card.selected-node {
  border-color: #409eff;
  background-color: #f0f7ff;
  box-shadow: 0 2px 12px rgba(64, 158, 255, 0.3);
}

.node-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.node-header h3 {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}

.node-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
}

.federation-results {
  margin-top: 30px;
  padding: 20px 0;
  border-top: 2px solid #ebeef5;
}

.federation-results h2 {
  margin-top: 0;
  margin-bottom: 20px;
  font-size: 20px;
  font-weight: 600;
}

.training-messages-card {
  border: 1px solid #ebeef5;
  border-radius: 8px;
}

.messages-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.messages-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}

.header-buttons {
  display: flex;
  gap: 8px;
}

.training-messages-container {
  min-height: 300px;
  max-height: 500px;
  overflow-y: auto;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  padding: 12px;
  background-color: #fafafa;
}

.no-messages {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 300px;
  color: #909399;
  font-size: 14px;
}

.training-message {
  padding: 12px;
  margin-bottom: 12px;
  border-radius: 4px;
  border-left: 4px solid #909399;
  background-color: #fff;
  font-size: 13px;
}

.message-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.message-type {
  font-weight: 600;
  font-size: 12px;
}

.message-timestamp {
  color: #909399;
  font-size: 12px;
}

.message-content {
  color: #333;
  word-break: break-word;
  white-space: pre-wrap;
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  line-height: 1.5;
}

/* 消息类型样式 */
.training-message.message-info {
  border-left-color: #409eff;
  background-color: #f0f7ff;
}

.training-message.message-info .message-type {
  color: #409eff;
}

.training-message.message-success {
  border-left-color: #67c23a;
  background-color: #f0f9ff;
}

.training-message.message-success .message-type {
  color: #67c23a;
}

.training-message.message-warning {
  border-left-color: #e6a23c;
  background-color: #fdf6ec;
}

.training-message.message-warning .message-type {
  color: #e6a23c;
}

.training-message.message-error {
  border-left-color: #f56c6c;
  background-color: #fef0f0;
}

.training-message.message-error .message-type {
  color: #f56c6c;
}

/* 进度消息样式 */
.training-message.message-progress {
  border-left-color: #409eff;
  background-color: #f0f7ff;
}

.training-message.message-progress .message-type {
  color: #409eff;
}

.training-message.message-output {
  border-left-color: #909399;
  background-color: #f5f7fa;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>