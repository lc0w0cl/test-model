import { ElMessage } from 'element-plus'

interface ApiError {
  code?: number
  message?: string
  data?: any
}

export const handleApiError = (error: any, defaultMessage: string = '操作失败') => {
  console.error('API Error:', error)
  
  // 如果是我们的API返回的错误格式
  if (error.data && error.data.code && error.data.message) {
    ElMessage.error(error.data.message)
    return
  }
  
  // 如果是fetch错误
  if (error.message) {
    ElMessage.error(error.message)
    return
  }
  
  // 默认错误消息
  ElMessage.error(defaultMessage)
}

export const isApiError = (error: any): error is ApiError => {
  return error && typeof error === 'object' && 'code' in error
}
