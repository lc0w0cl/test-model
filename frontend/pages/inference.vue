<template>
  <div class="inference-page">
    <div class="page-header">
      <h1>模型评估</h1>
      <el-button @click="loadModels" :loading="modelsLoading" size="small">
        <el-icon><Refresh /></el-icon>
        刷新模型
      </el-button>
    </div>

    <el-tabs v-model="activeTab" type="border-card" @tab-change="handleTabChange">
      <el-tab-pane label="模型推理" name="inference">
        <div class="unified-inference">
          <el-row :gutter="20">
            <!-- 左侧输入区域 -->
            <el-col :span="12">
              <div class="input-panel">
                <h2>输入</h2>
                <el-form label-width="100px" label-position="top">
                  <el-form-item label="选择模型">
                    <client-only>
                      <el-select
                        v-model="selectedModel"
                        placeholder="请选择推理模型"
                        style="width: 100%"
                        :loading="modelsLoading"
                      >
                        <el-option
                          v-for="model in allModels"
                          :key="model.path"
                          :label="model.name"
                          :value="model.path"
                        />
                      </el-select>
                    </client-only>
                    <div v-if="selectedModelDetails" class="tip-text" style="margin-top: 8px;">
                      模型大小: {{ selectedModelDetails.size_mb.toFixed(2) }} MB
                    </div>
                  </el-form-item>

                  <el-form-item label="输入文字">
                    <el-input
                      v-model="textInput"
                      type="textarea"
                      :rows="5"
                      placeholder="请输入任务类型（例如：语义分割、边缘检测、深度检测等）。如果为空则默认进行深度推理。"
                    />
                  </el-form-item>

                  <el-form-item label="选择图片 (可选)">
                    <div class="image-gallery">
                      <div
                        v-for="image in imageList"
                        :key="image.filename"
                        class="gallery-item"
                        :class="{ 'selected': selectedImage === image.filename }"
                        @click="selectImage(image.filename)"
                      >
                        <img :src="image.url" :alt="image.filename" class="gallery-image" />
                      </div>
                      <div class="gallery-item add-button" @click="handleAddImage">
                        <el-icon class="add-icon" :size="32"><Plus /></el-icon>
            
                      </div>
                      <el-empty v-if="imageList.length === 0" description="暂无图片" />
                    </div>
                  </el-form-item>

                  <el-form-item>
                    <el-button
                      type="primary"
                      @click="startInference"
                      :loading="processing"
                      :disabled="isStartButtonDisabled"
                      style="width: 100%"
                    >
                      {{ processing ? '推理中...' : '开始推理' }}
                    </el-button>
                    <div v-if="!selectedModel" class="tip-text">
                      请先选择一个模型
                    </div>
                  </el-form-item>
                </el-form>
              </div>
            </el-col>

            <!-- 右侧结果区域 -->
            <el-col :span="12">
              <div class="result-panel">
                <h2>推理结果</h2>
                <div class="result-container">
                  <el-empty v-if="!result" description="暂无推理结果" />
                  <div v-else>
                    <el-tag type="info" size="small" style="margin-bottom: 15px;">
                      使用模型: {{ getSelectedModelName(result.modelId, allModels) }}
                    </el-tag>
                    <div v-if="result.type === 'text'" class="text-result">
                      <pre>{{ result.data }}</pre>
                    </div>
                    <div v-if="result.type === 'image'" class="image-result">
                      <img :src="result.data" class="result-image" />
                    </div>
                  </div>
                </div>
              </div>
              
              <!-- 推理日志终端 -->
              <div class="terminal-panel">
                <Terminal ref="inferenceTerminal" title="推理日志" />
              </div>
            </el-col>
          </el-row>
        </div>
      </el-tab-pane>

      <el-tab-pane label="性能评估" name="evaluation">
        <div class="performance-evaluation">
          <el-row :gutter="20">
            <el-col :span="8">
              <h2>模型性能评估</h2>
              <el-form label-width="120px" label-position="top">
                <el-form-item label="选择模型">
                  <client-only>
                    <el-select
                      v-model="selectedEvalModel"
                      placeholder="请选择评估模型"
                      style="width: 100%"
                      :loading="modelsLoading"
                    >
                      <el-option
                        v-for="model in allModels"
                        :key="model.path"
                        :label="model.name"
                        :value="model.path"
                      />
                    </el-select>
                  </client-only>
                  <div v-if="selectedEvalModelDetails" class="tip-text" style="margin-top: 8px;">
                    模型大小: {{ selectedEvalModelDetails.size_mb.toFixed(2) }} MB
                  </div>
                </el-form-item>
                
                <el-form-item label="选择任务">
                  <el-select
                    v-model="selectedTask"
                    placeholder="请选择评估任务"
                    style="width: 100%"
                  >
                    <el-option label="语义分割" value="semseg" />
                    <el-option label="深度估计" value="depth" />
                    <el-option label="边缘检测" value="edge" />
                  </el-select>
                </el-form-item>
                
                <el-form-item label="选择数据集">
                  <el-select
                    v-model="selectedDataset"
                    placeholder="请选择评估数据集"
                    style="width: 100%"
                  >
                    <el-option
                      v-for="dataset in datasets"
                      :key="dataset.id"
                      :label="dataset.name"
                      :value="dataset.id"
                    >
                      <div class="dataset-option">
                        <span>{{ dataset.name }}</span>
                        <el-tag type="info" size="small" style="margin-left: 8px">
                          {{ dataset.samples }} 样本
                        </el-tag>
                      </div>
                    </el-option>
                  </el-select>
                </el-form-item>
                
                <el-form-item>
                  <el-button
                    type="primary"
                    @click="startEvaluation"
                    :loading="evaluating"
                    :disabled="!selectedEvalModel || !selectedTask || !selectedDataset || evaluating"
                  >
                    {{ evaluating ? '评估中...' : '开始评估' }}
                  </el-button>
                  <el-button
                    v-if="evaluating"
                    type="danger"
                    @click="stopEvaluation"
                  >
                    停止评估
                  </el-button>
                </el-form-item>
              </el-form>
            </el-col>
            <el-col :span="16">
              <Terminal ref="evaluationTerminal" title="性能评估日志" />
            </el-col>
          </el-row>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { Plus, Refresh, Picture } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import Terminal from '~/components/Terminal.vue'
import { useWebSocket, WebSocketConfigs } from '~/composables/useWebSocket.js'

definePageMeta({
  layout: 'default'
})

// API composables
const modelsApi = useModelsApi()
const inferenceApi = useInferenceApi()

// 页面状态
const activeTab = ref('inference')

// 模型相关
const allModels = ref([])
const modelsLoading = ref(false)
const selectedModel = ref(null)

// 统一推理相关
const textInput = ref('')
const imageFile = ref(null)
const processing = ref(false)
const result = ref(null)
const imageList = ref([]) // Will store { filename, url }
const selectedImage = ref(null) // Holds the filename of the selected image

// 性能评估相关
const selectedEvalModel = ref(null)
const selectedTask = ref('semseg')
const selectedDataset = ref(null)
const evaluating = ref(false)
const evaluationResult = ref(null)
const datasets = ref([
  { id: 'CIFAR-10', name: 'CIFAR-10' },
  { id: 'Sentiment140', name: 'Sentiment140' },
])
const evaluationTerminal = ref(null)
const currentEvalTaskId = ref(null)
const inferenceTerminal = ref(null)

const handleTabChange = (paneName) => {
  if (paneName === 'evaluation') {
    nextTick(() => {
      evaluationTerminal.value?.fit()
    })
  }
}

// WebSocket for evaluation
const { connect: connectEvalWs, on: onEval, disconnect: disconnectEvalWs } = useWebSocket({
  ...WebSocketConfigs.federation,
  autoConnect: false,
  showMessages: false,
});

// WebSocket for inference logs
const { connect: connectInferenceWs, on: onInference, disconnect: disconnectInferenceWs } = useWebSocket({
  ...WebSocketConfigs.federation,
  autoConnect: false,
  showMessages: false,
});

// 计算属性
const isStartButtonDisabled = computed(() => {
  return !selectedModel.value || (!textInput.value.trim() && !selectedImage.value) || processing.value
})

const selectedModelDetails = computed(() => {
  if (!selectedModel.value) return null;
  return allModels.value.find(m => m.path === selectedModel.value);
});

const selectedEvalModelDetails = computed(() => {
  if (!selectedEvalModel.value) return null;
  return allModels.value.find(m => m.path === selectedEvalModel.value);
});

// 加载模型列表
const loadModels = async () => {
  try {
    modelsLoading.value = true
    const response = await modelsApi.getModels()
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

const getSelectedModelName = (modelId, modelList) => {
  if (!modelId) return '未知模型';
  // 从完整路径中提取文件名
  return modelId.split('/').pop();
}

// 选择图片
const selectImage = (filename) => {
  if (selectedImage.value === filename) {
    selectedImage.value = null
  } else {
    selectedImage.value = filename
  }
  result.value = null // 清空之前的结果
}

// 加载可用图片列表
const loadAvailableImages = async () => {
  try {
    const filenames = await inferenceApi.getRandomImages()
    const { EXTERNAL_ENDPOINTS } = useApiConfig()
    imageList.value = filenames.map(name => ({
      filename: name,
      url: EXTERNAL_ENDPOINTS.INFERENCE.GET_IMAGE(name)
    }))
  } catch (error) {
    console.error('加载可用图片列表失败:', error)
    ElMessage.error('加载可用图片列表失败')
  }
}

// 开始统一推理
const startInference = async () => {
  if (isStartButtonDisabled.value) return

  processing.value = true
  result.value = null

  // 清空终端并连接WebSocket
  inferenceTerminal.value?.clear()
  inferenceTerminal.value?.writeln('正在连接推理服务...')

  try {
    // 连接WebSocket接收推理日志
    await connectInferenceWs();
    onInference('federation', (data) => {
      console.log('Received inference data:', data)
      if (data && data.content) {
        inferenceTerminal.value?.writeln(data.content);
      }
    });

    const payload = {
      model_id: selectedModel.value,
      task_text: textInput.value.trim() || '深度', // 如果文本为空，提供默认值
      filename: selectedImage.value
    }

    inferenceTerminal.value?.writeln('开始推理任务...')
    const imageBlob = await inferenceApi.runInference(payload)
    const imageUrl = URL.createObjectURL(imageBlob)

    result.value = {
      type: 'image',
      data: imageUrl,
      modelId: selectedModel.value,
    }

    inferenceTerminal.value?.writeln('推理任务完成')
    ElMessage.success('推理完成')
  } catch (error) {
    console.error('推理失败:', error)
    inferenceTerminal.value?.writeln(`错误: ${error.message || '未知错误'}`)
    ElMessage.error(error.message || '推理失败，请检查控制台获取更多信息。')
  } finally {
    processing.value = false
  }
}

// 开始性能评估
const startEvaluation = async () => {
  if (!selectedEvalModel.value || !selectedTask.value || !selectedDataset.value) {
    ElMessage.warning('请选择模型、任务和数据集')
    return
  }

  evaluating.value = true
  evaluationTerminal.value?.clear()
  evaluationTerminal.value?.writeln('正在连接评估服务...')

  try {
    await connectEvalWs();
    onEval('evaluation', (data) => {
      if (data && data.log) {
        const logMessage = data.log;
        evaluationTerminal.value?.writeln(logMessage);
        
        // 检测评估任务完成或失败的消息
        if (logMessage.includes('评估任务成功完成') || logMessage.includes('评估任务失败')) {
          evaluating.value = false;
          disconnectEvalWs();
          currentEvalTaskId.value = null;
        }
      }
    });

    const response = await modelsApi.startEvaluation(selectedEvalModel.value, selectedDataset.value, selectedTask.value)
    if (response.data && response.data.task_id) {
      currentEvalTaskId.value = response.data.task_id;
      ElMessage.success(`性能评估任务 ${currentEvalTaskId.value} 已启动`)
    } else {
      ElMessage.success('性能评估任务已启动')
    }
  } catch (error) {
    console.error('性能评估失败:', error)
    ElMessage.error('性能评估失败，请查看控制台获取更多信息。')
    evaluationTerminal.value?.writeln(`错误: ${error.message || '未知错误'}`);
    evaluating.value = false; // Stop loading on error
  }
}

const stopEvaluation = async () => {
  if (!currentEvalTaskId.value) {
    ElMessage.warning('没有正在运行的评估任务可停止。');
    // Fallback for safety
    evaluating.value = false;
    disconnectEvalWs();
    return;
  }
  try {
    await modelsApi.stopEvaluation(currentEvalTaskId.value);
    ElMessage.success(`请求停止任务 ${currentEvalTaskId.value} 已发送。`);
    // The backend will send a final message, and the frontend will react to it.
    // We can also force-stop here.
    evaluating.value = false;
    disconnectEvalWs();
  } catch (error) {
    console.error('停止评估任务失败:', error);
    ElMessage.error('停止评估任务失败，请查看控制台。');
    // Force stop UI loading state anyway
    evaluating.value = false;
    disconnectEvalWs();
  } finally {
    currentEvalTaskId.value = null;
  }
}

const getSelectedDatasetName = (datasetId) => {
  const dataset = datasets.value.find(d => d.id === datasetId)
  return dataset ? dataset.name : '未知数据集'
}

// 处理添加图片按钮点击
const handleAddImage = () => {
  ElMessage.info('图片上传功能开发中...')
}

onMounted(() => {
  loadModels()
  loadAvailableImages()
})
</script>

<style scoped>
.inference-page {
  padding: 20px;
  max-width: 1400px;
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
  font-size: 24px;
}

.input-panel, .result-panel, .terminal-panel {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 20px;
  background-color: #fff;
}

.result-panel {
  height: auto;
  margin-bottom: 20px;
}

.terminal-panel {
  height: 400px;
}

.input-panel h2, .result-panel h2 {
  margin-top: 0;
  margin-bottom: 20px;
  font-size: 18px;
  font-weight: 600;
}

.image-uploader {
  width: 100%;
  display: flex;
  justify-content: center;
}

.image-uploader-icon {
  font-size: 28px;
  color: #8c939d;
  width: 100%;
  height: 178px;
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  display: flex;
  justify-content: center;
  align-items: center;
}

.uploaded-image {
  max-width: 100%;
  max-height: 178px;
  display: block;
  border-radius: 6px;
}

.result-container {
  min-height: 300px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  border: 1px dashed #dcdfe6;
  border-radius: 6px;
  padding: 20px;
}

.result-image {
  max-width: 100%;
  max-height: 350px;
  border-radius: 4px;
}

.text-result pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  font-size: 14px;
  background-color: #f5f7fa;
  padding: 15px;
  border-radius: 4px;
}

.model-option, .dataset-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.tip-text {
  color: #909399;
  font-size: 12px;
  margin-top: 5px;
  display: block;
}

.performance-evaluation {
  padding: 10px;
}

.evaluation-result {
  margin-top: 20px;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}

.metric-item {
  padding: 16px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  text-align: center;
}

.metric-label {
  font-size: 14px;
  color: #606266;
  margin-bottom: 8px;
}

.metric-value {
  font-size: 20px;
  font-weight: bold;
}

.result-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 15px;
}


.image-uploader ::v-deep .el-upload{
  width: 100% !important;
}

.image-gallery {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(100px, 1fr));
  gap: 10px;
  border: 1px solid #ebeef5;
  padding: 10px;
  border-radius: 6px;
  min-height: 150px;
  max-height: 300px;
  overflow-y: auto;
}

.gallery-item {
  position: relative;
  cursor: pointer;
  border: 2px solid transparent;
  border-radius: 4px;
  overflow: hidden;
  aspect-ratio: 1 / 1;
}

.gallery-item:hover {
  border-color: #c0c4cc;
}

.gallery-item.selected {
  border-color: #409eff;
  box-shadow: 0 0 5px rgba(64, 158, 255, 0.5);
}

.gallery-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.gallery-item.add-button {
  border: 2px dashed #dcdfe6;
  background-color: #fafafa;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all 0.3s;
}

.gallery-item.add-button:hover {
  border-color: #409eff;
  background-color: #f0f7ff;
}

.add-icon {
  color: #909399;
}

.gallery-item.add-button:hover .add-icon {
  color: #409eff;
}

.add-text {
  font-size: 12px;
  color: #909399;
}

.gallery-item.add-button:hover .add-text {
  color: #409eff;
}
</style>