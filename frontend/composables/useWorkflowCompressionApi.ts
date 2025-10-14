// Workflow 模式压缩功能 API 接口定义
import { useApiConfig } from './useModelsApi'

// API 响应格式
interface ApiResponse<T> {
  status: string
  message: string
  data: T
}

// 压缩任务数据模型
export interface WorkflowCompressionTask {
  id: string
  model_name: string
  algorithm: 'prune_pt' | 'quantization' | 'distillation'
  compression_rate: number
  dataset: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  progress: number
  start_time: string
  estimated_duration: number
  result?: WorkflowCompressionResult
}

// 压缩结果数据模型
export interface WorkflowCompressionResult {
  original_model: string
  compressed_model: string
  original_size: number
  compressed_size: number
  compression_ratio: number
  performance_loss: number
  speedup_ratio: number
  metrics: {
    accuracy: number
    inference_time: number
    memory_usage: number
  }
}

// 压缩启动请求
export interface WorkflowCompressionStartRequest {
  model_id: string
  algorithm: 'prune_pt' | 'quantization' | 'distillation'
  compression_rate: number
  dataset: string
  batch_size?: number
  precision?: string
}

// 服务器状态
export interface WorkflowServerStatus {
  loading: boolean
  canStartNewTask: boolean
  status: 'idle' | 'compressing' | 'error' | 'unknown'
  message: string
  taskInfo?: WorkflowCompressionTask | null
}

export const useWorkflowCompressionApi = () => {
  // 使用统一的 API 配置
  const { EXTERNAL_ENDPOINTS } = useApiConfig()

  // 开始压缩任务
  const startCompression = async (request: WorkflowCompressionStartRequest): Promise<WorkflowCompressionTask> => {
    try {
      const response = await fetch(EXTERNAL_ENDPOINTS.WORKFLOW_COMPRESSION.START, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request)
      })
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }
      const result: ApiResponse<WorkflowCompressionTask> = await response.json()
      return result.data
    } catch (error) {
      console.error('启动压缩任务失败:', error)
      throw error
    }
  }

  // 获取任务状态
  const getTaskStatus = async (taskId: string): Promise<WorkflowCompressionTask> => {
    try {
      const response = await fetch(EXTERNAL_ENDPOINTS.WORKFLOW_COMPRESSION.STATUS(taskId))
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }
      const result: ApiResponse<WorkflowCompressionTask> = await response.json()
      return result.data
    } catch (error) {
      console.error('获取任务状态失败:', error)
      throw error
    }
  }

  // 获取压缩结果
  const getCompressionResult = async (taskId: string): Promise<WorkflowCompressionResult> => {
    try {
      const response = await fetch(EXTERNAL_ENDPOINTS.WORKFLOW_COMPRESSION.RESULT(taskId))
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }
      const result: ApiResponse<WorkflowCompressionResult> = await response.json()
      return result.data
    } catch (error) {
      console.error('获取压缩结果失败:', error)
      throw error
    }
  }

  // 检查服务器状态
  const checkServerStatus = async (): Promise<WorkflowServerStatus> => {
    try {
      const response = await fetch(EXTERNAL_ENDPOINTS.WORKFLOW_COMPRESSION.SERVER_STATUS)
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }
      const result: ApiResponse<WorkflowServerStatus> = await response.json()
      return result.data
    } catch (error) {
      console.error('检查服务器状态失败:', error)
      return {
        loading: false,
        canStartNewTask: false,
        status: 'error',
        message: '无法连接到服务器',
        taskInfo: null
      }
    }
  }

  return {
    startCompression,
    getTaskStatus,
    getCompressionResult,
    checkServerStatus
  }
}
