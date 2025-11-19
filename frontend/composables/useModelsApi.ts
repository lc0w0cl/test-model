import { ApiServerConfigs } from './useWebSocket'

// API配置
const API_CONFIG = {
  // 外部API基础URL配置
  EXTERNAL_API_BASE_URL: ApiServerConfigs.MAIN_SERVER,
  // 联邦学习API基础URL配置
  FEDERATION_API_BASE_URL: ApiServerConfigs.FEDERATION_SERVER,
  // 内部API基础URL（Nuxt服务端API）
  INTERNAL_API_BASE_URL: '/api'
}

// 外部API端点
const EXTERNAL_ENDPOINTS = {
  // 压缩相关
  COMPRESSION: {
    COMPRESS: `${API_CONFIG.EXTERNAL_API_BASE_URL}/api/compression/compress`,
    STATUS: `${API_CONFIG.EXTERNAL_API_BASE_URL}/api/compression/status`,
    RESULT: `${API_CONFIG.EXTERNAL_API_BASE_URL}/api/compression/result`
  },
  // 推理相关
  INFERENCE: {
    PREDICT: `${API_CONFIG.EXTERNAL_API_BASE_URL}/api/inference/predict`,
    BATCH: `${API_CONFIG.EXTERNAL_API_BASE_URL}/api/inference/batch`,
    RUN: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/inference/run`,
    RANDOM_IMAGES: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/inference/random-images`,
    GET_IMAGE: (filename: string) => `${API_CONFIG.FEDERATION_API_BASE_URL}/api/inference/images/${filename}`
  },
  // 模型相关
  MODELS: {
    LIST: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/models`,
    DETAIL: (id: string) => `${API_CONFIG.EXTERNAL_API_BASE_URL}/api/models/${id}`,
    DEPLOY: (id: string) => `${API_CONFIG.EXTERNAL_API_BASE_URL}/api/models/${id}/deploy`,
    STOP: (id: string) => `${API_CONFIG.EXTERNAL_API_BASE_URL}/api/models/${id}/stop`,
    EVALUATE: (id: string) => `${API_CONFIG.EXTERNAL_API_BASE_URL}/api/models/${id}/evaluate`
  },
  // 联邦学习相关
  FEDERATED_LEARNING: {
    STATUS: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/federated-learning/status`,
    PARTICIPANTS: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/federated-learning/participants`,
    ADD_PARTICIPANT: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/federated-learning/add-participant`,
    REMOVE_PARTICIPANT: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/federated-learning/remove-participant`,
    QUICK_START: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/federated-learning/quick-start`
  },
  // Workflow 联邦学习相关
  WORKFLOW_FEDERATION: {
    PARTICIPANTS: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/workflow/federation/participants`,
    ADD_PARTICIPANT: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/workflow/federation/add-participant`,
    REMOVE_PARTICIPANT: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/workflow/federation/remove-participant`
  },
  // Workflow 压缩相关
  WORKFLOW_COMPRESSION: {
    START: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/workflow/compression/start`,
    STATUS: (taskId: string) => `${API_CONFIG.FEDERATION_API_BASE_URL}/api/workflow/compression/status/${taskId}`,
    RESULT: (taskId: string) => `${API_CONFIG.FEDERATION_API_BASE_URL}/api/workflow/compression/result/${taskId}`,
    SERVER_STATUS: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/workflow/compression/server-status`
  },
  PERFORMANCE: {
    EVALUATE: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/performance/evaluate`,
    STOP: `${API_CONFIG.FEDERATION_API_BASE_URL}/api/performance/stop`,
  }
}

// 内部API端点
const INTERNAL_ENDPOINTS = {
  MODELS: `${API_CONFIG.INTERNAL_API_BASE_URL}/models`,
  COMPRESSION: `${API_CONFIG.INTERNAL_API_BASE_URL}/compression`,
  INFERENCE: `${API_CONFIG.INTERNAL_API_BASE_URL}/inference`
}

// 实际API响应的模型类型定义
interface ApiModel {
  name: string
  path: string
  size_mb: number
  miou: number
  sigma_1_25: number
}

// API响应格式
interface ApiResponse<T> {
  status: string
  message: string
  data: T
}

// 模型列表响应类型
type ModelsListResponse = ApiModel[]

// 查询参数接口
interface ModelsQueryParams {
  page?: number
  pageSize?: number
  search?: string
  status?: string
  type?: string
  dataset?: string
  framework?: string
  source?: string
}

// API配置函数（保持向后兼容性）
export const useApiConfig = () => {
  return {
    EXTERNAL_API_BASE_URL: API_CONFIG.EXTERNAL_API_BASE_URL,
    INTERNAL_API_BASE_URL: API_CONFIG.INTERNAL_API_BASE_URL,
    EXTERNAL_ENDPOINTS,
    INTERNAL_ENDPOINTS
  }
}

export const useModelsApi = () => {
  // 获取模型列表
  const getModels = async (params: ModelsQueryParams = {}) => {
    const response = await $fetch<ApiResponse<ModelsListResponse>>(EXTERNAL_ENDPOINTS.MODELS.LIST, {
      method: 'GET',
      query: params
    })
    return response.data
  }

  // 获取单个模型详情
  const getModel = async (id: string) => {
    const { data } = await $fetch<ApiResponse<ApiModel>>(EXTERNAL_ENDPOINTS.MODELS.DETAIL(id), {
      method: 'GET'
    })
    return data
  }

  // 创建模型
  const createModel = async (modelData: Partial<ApiModel>) => {
    const { data } = await $fetch<ApiResponse<ApiModel>>(EXTERNAL_ENDPOINTS.MODELS.LIST, {
      method: 'POST',
      body: modelData
    })
    return data
  }

  // 更新模型
  const updateModel = async (id: string, modelData: Partial<ApiModel>) => {
    const { data } = await $fetch<ApiResponse<ApiModel>>(EXTERNAL_ENDPOINTS.MODELS.DETAIL(id), {
      method: 'PUT',
      body: modelData
    })
    return data
  }

  // 删除模型
  const deleteModel = async (id: string) => {
    const { data } = await $fetch<ApiResponse<ApiModel>>(EXTERNAL_ENDPOINTS.MODELS.DETAIL(id), {
      method: 'DELETE'
    })
    return data
  }

  // 部署模型
  const deployModel = async (id: string) => {
    const { data } = await $fetch<ApiResponse<ApiModel>>(EXTERNAL_ENDPOINTS.MODELS.DEPLOY(id), {
      method: 'POST'
    })
    return data
  }

  // 停止模型
  const stopModel = async (id: string) => {
    const { data } = await $fetch<ApiResponse<ApiModel>>(EXTERNAL_ENDPOINTS.MODELS.STOP(id), {
      method: 'POST'
    })
    return data
  }

  // 性能评估
  const evaluateModel = async (id: string, config: any = {}) => {
    const { data } = await $fetch<ApiResponse<any>>(EXTERNAL_ENDPOINTS.MODELS.EVALUATE(id), {
      method: 'POST',
      body: {
        type: config.type || 'comprehensive',
        dataset: config.dataset || 'cifar10',
        sampleSize: config.sampleSize || '5000'
      }
    })
    return data
  }

  // 性能预估
  const estimateCompression = async (request: {
    modelId: number
    algorithm: string
    compressionRate: string
  }) => {
    const response = await fetch(`${API_CONFIG.EXTERNAL_API_BASE_URL}/api/compression/estimate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request)
    })
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    const result = await response.json()
    return result.data
  }

  // 开始压缩
  const startCompression = async (request: {
    model_id?: string
    modelId?: number
    algorithm: string
    compression_rate?: number
    compressionRate?: string
    dataset?: string
    batch_size?: number
    batchSize?: number
    precision?: string
  }) => {
    const response = await fetch(EXTERNAL_ENDPOINTS.COMPRESSION.COMPRESS, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request)
    })
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    return response
  }

  // 完成压缩并创建新模型
  const completeCompression = async (originalModelId: number, compressionConfig: any) => {
    const response = await fetch(`${API_CONFIG.EXTERNAL_API_BASE_URL}/api/compression/complete`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        originalModelId,
        compressionConfig
      })
    })
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    const result = await response.json()
    return result.data
  }

  const startEvaluation = async (model_path: string, dataset: string, task?: string) => {
    const response = await $fetch<ApiResponse<any>>(EXTERNAL_ENDPOINTS.PERFORMANCE.EVALUATE, {
      method: 'POST',
      body: {
        model_path,
        dataset,
        task: task || 'semseg',
      }
    })
    return response
  }

  const stopEvaluation = async (task_id: string) => {
    const response = await $fetch<ApiResponse<any>>(EXTERNAL_ENDPOINTS.PERFORMANCE.STOP, {
      method: 'POST',
      body: {
        task_id,
      }
    })
    return response
  }

  return {
    getModels,
    getModel,
    createModel,
    updateModel,
    deleteModel,
    deployModel,
    stopModel,
    evaluateModel,
    estimateCompression,
    startCompression,
    completeCompression,
    startEvaluation,
    stopEvaluation,
  }
}

// 联邦学习API
export const useFederatedLearningApi = () => {
  // 查询联邦学习状态
  const getFederationStatus = async () => {
    const response = await fetch(EXTERNAL_ENDPOINTS.FEDERATED_LEARNING.STATUS, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      }
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return await response.json()
  }

  // 获取参与者列表
  const getParticipants = async () => {
    const response = await fetch(EXTERNAL_ENDPOINTS.FEDERATED_LEARNING.PARTICIPANTS, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      }
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return await response.json()
  }

  // 添加参与者
  const addParticipant = async (participantData: { dataname: string; task: string }) => {
    const response = await fetch(EXTERNAL_ENDPOINTS.FEDERATED_LEARNING.ADD_PARTICIPANT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(participantData)
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return await response.json()
  }

  // 删除参与者
  const removeParticipant = async (participantData: { dataname: string; task: string }) => {
    const response = await fetch(EXTERNAL_ENDPOINTS.FEDERATED_LEARNING.REMOVE_PARTICIPANT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(participantData)
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return await response.json()
  }

  // 快速开始联邦学习
  const quickStart = async () => {
    const response = await fetch(EXTERNAL_ENDPOINTS.FEDERATED_LEARNING.QUICK_START, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      }
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return await response.json()
  }

  // 开始联邦学习训练
  const startFederation = async (type?: string) => {
    const response = await fetch(`${API_CONFIG.FEDERATION_API_BASE_URL}/api/federated-learning/start`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        type: type || ''
      })
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return await response.json()
  }

  // Workflow 专用:获取参与者列表
  const getWorkflowParticipants = async () => {
    const response = await fetch(EXTERNAL_ENDPOINTS.WORKFLOW_FEDERATION.PARTICIPANTS, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      }
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return await response.json()
  }

  // Workflow 专用:添加参与者
  const addWorkflowParticipant = async (participantData: { dataname: string; task: string }) => {
    const response = await fetch(EXTERNAL_ENDPOINTS.WORKFLOW_FEDERATION.ADD_PARTICIPANT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(participantData)
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return await response.json()
  }

  // Workflow 专用:删除参与者
  const removeWorkflowParticipant = async (participantData: { dataname: string; task: string }) => {
    const response = await fetch(EXTERNAL_ENDPOINTS.WORKFLOW_FEDERATION.REMOVE_PARTICIPANT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(participantData)
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return await response.json()
  }

  return {
    getFederationStatus,
    getParticipants,
    addParticipant,
    removeParticipant,
    quickStart,
    startFederation,
    // Workflow 专用方法
    getWorkflowParticipants,
    addWorkflowParticipant,
    removeWorkflowParticipant
  }
}

// 推理 API
export const useInferenceApi = () => {
  const runInference = async (inferenceData: object) => {
    const response = await fetch(EXTERNAL_ENDPOINTS.INFERENCE.RUN, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(inferenceData)
    })

    if (!response.ok) {
      const errorText = await response.text()
      console.error('Inference service error response:', errorText)
      throw new Error(`推理服务返回错误 (状态: ${response.status})`)
    }

    return response.blob()
  }

  const getRandomImages = async () => {
    const response = await $fetch<{ filenames: string[] }>(EXTERNAL_ENDPOINTS.INFERENCE.RANDOM_IMAGES, {
      method: 'GET'
    })
    return response.filenames
  }

  const getImage = async (filename: string) => {
    const response = await fetch(EXTERNAL_ENDPOINTS.INFERENCE.GET_IMAGE(filename))
    if (!response.ok) {
      throw new Error(`获取图片失败 (状态: ${response.status})`)
    }
    return response.blob()
  }

  return {
    runInference,
    getRandomImages,
    getImage
  }
}
