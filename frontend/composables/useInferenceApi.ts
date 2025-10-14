interface ApiResponse<T> {
  code: number
  message: string
  data: T
}

interface TextInferenceRequest {
  text: string
  modelId: number
}

interface TextInferenceResult {
  id: number
  modelId: number
  inputText: string
  outputText: string
  confidence: number
  processingTime: number
  createdAt: string
}

interface ImageInferenceRequest {
  imageData: string
  modelId: number
}

interface Detection {
  label: string
  confidence: number
  bbox: {
    x: number
    y: number
    width: number
    height: number
  }
}

interface ImageInferenceResult {
  id: number
  modelId: number
  inputImage: string
  outputImage: string
  detections: Detection[]
  description: string
  processingTime: number
  createdAt: string
}

export const useInferenceApi = () => {
  // 文本推理
  const inferText = async (request: TextInferenceRequest) => {
    const { data } = await $fetch<ApiResponse<TextInferenceResult>>('/api/inference/text', {
      method: 'POST',
      body: request
    })
    return data
  }

  // 图像推理
  const inferImage = async (request: ImageInferenceRequest) => {
    const { data } = await $fetch<ApiResponse<ImageInferenceResult>>('/api/inference/image', {
      method: 'POST',
      body: request
    })
    return data
  }

  return {
    inferText,
    inferImage
  }
}
