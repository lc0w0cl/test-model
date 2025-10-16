<template>
  <div class="models-page">
    <div class="page-header">
      <h1>模型管理</h1>
      <el-button type="primary" @click="showAddDialog = true">
        <el-icon><Plus /></el-icon>
        添加模型
      </el-button>
    </div>

    <!-- 搜索和筛选 -->
    <div class="search-section">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-input
            v-model="searchQuery"
            placeholder="搜索模型名称或描述"
            clearable
            @input="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-col>
        <!-- 状态筛选已移除 -->
        <el-col :span="6">
          <el-select v-model="typeFilter" placeholder="类型筛选" clearable @change="handleFilter">
            <el-option label="全部" value="" />
            <el-option label="文本生成" value="text-generation" />
            <el-option label="图像识别" value="image-recognition" />
            <el-option label="语音识别" value="speech-recognition" />
            <el-option label="多模态" value="multimodal" />
          </el-select>
        </el-col>
        <el-col :span="4">
          <el-button @click="refreshModels">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </el-col>
      </el-row>
    </div>

    <!-- 模型列表 -->
    <div class="models-list">
      <el-table :data="filteredModels" style="width: 100%" v-loading="loading">
        <el-table-column prop="name" label="模型名称" width="200">
          <template #default="scope">
            <div class="model-name">
              <el-icon class="model-icon"><Document /></el-icon>
              <span>{{ scope.row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="250" />
        <el-table-column prop="type" label="类型" width="120">
          <template #default="scope">
            <el-tag :type="getTypeTagType(scope.row.type)">
              {{ getTypeLabel(scope.row.type) }}
            </el-tag>
          </template>
        </el-table-column>
        <!-- 状态列已移除 -->
        <el-table-column prop="version" label="版本" width="100" />
        <el-table-column prop="createdAt" label="创建时间" width="180">
          <template #default="scope">
            {{ formatDate(scope.row.createdAt) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="scope">
            <el-button-group>
              <el-button size="small" @click="viewModel(scope.row)">
                <el-icon><View /></el-icon>
              </el-button>
              <el-button 
                size="small" 
                type="primary" 
                @click="deployModel(scope.row)"
              >
                <el-icon><VideoPlay /></el-icon>
              </el-button>
              <el-button 
                size="small" 
                type="warning" 
                @click="stopModel(scope.row)"
              >
                <el-icon><VideoPause /></el-icon>
              </el-button>
              <el-button size="small" @click="evaluateModel(scope.row)">
                <el-icon><DataAnalysis /></el-icon>
              </el-button>
              <el-button size="small" @click="editModel(scope.row)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button size="small" type="danger" @click="deleteModel(scope.row)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 分页 -->
    <div class="pagination-section">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="totalModels"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>

    <!-- 添加模型对话框 -->
    <el-dialog v-model="showAddDialog" title="添加模型" width="600px">
      <el-form :model="newModel" :rules="modelRules" ref="modelFormRef" label-width="100px">
        <el-form-item label="模型名称" prop="name">
          <el-input v-model="newModel.name" placeholder="请输入模型名称" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input 
            v-model="newModel.description" 
            type="textarea" 
            :rows="3"
            placeholder="请输入模型描述"
          />
        </el-form-item>
        <el-form-item label="模型类型" prop="type">
          <el-select v-model="newModel.type" placeholder="请选择模型类型">
            <el-option label="文本生成" value="text-generation" />
            <el-option label="图像识别" value="image-recognition" />
            <el-option label="语音识别" value="speech-recognition" />
            <el-option label="多模态" value="multimodal" />
          </el-select>
        </el-form-item>
        <el-form-item label="版本" prop="version">
          <el-input v-model="newModel.version" placeholder="例如: v1.0.0" />
        </el-form-item>
        <el-form-item label="模型文件" prop="file">
          <el-upload
            class="upload-demo"
            drag
            action="#"
            :auto-upload="false"
            :on-change="handleFileChange"
            :show-file-list="false"
          >
            <el-icon class="el-icon--upload"><upload-filled /></el-icon>
            <div class="el-upload__text">
              将文件拖到此处，或<em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                支持 .pkl, .pt, .onnx, .h5 等格式的模型文件
              </div>
            </template>
          </el-upload>
          <div v-if="newModel.fileName" class="uploaded-file">
            <el-icon><Document /></el-icon>
            <span>{{ newModel.fileName }}</span>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="showAddDialog = false">取消</el-button>
          <el-button type="primary" @click="addModel" :loading="addingModel">
            确定
          </el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 模型详情对话框 -->
    <el-dialog v-model="showDetailDialog" title="模型详情" width="800px">
      <div v-if="selectedModel" class="model-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="模型名称">{{ selectedModel.name }}</el-descriptions-item>
          <el-descriptions-item label="版本">{{ selectedModel.version }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ getTypeLabel(selectedModel.type) }}</el-descriptions-item>
          <!-- 状态显示已移除 -->
          <el-descriptions-item label="创建时间" :span="2">
            {{ formatDate(selectedModel.createdAt) }}
          </el-descriptions-item>
          <el-descriptions-item label="描述" :span="2">
            {{ selectedModel.description }}
          </el-descriptions-item>
        </el-descriptions>

        <div class="model-metrics" v-if="selectedModel.metrics">
          <h3>性能指标</h3>
          <el-row :gutter="20">
            <el-col :span="8">
              <el-statistic title="准确率" :value="selectedModel.metrics.accuracy" suffix="%" />
            </el-col>
            <el-col :span="8">
              <el-statistic title="推理速度" :value="selectedModel.metrics.inferenceSpeed" suffix="ms" />
            </el-col>
            <el-col :span="8">
              <el-statistic title="内存使用" :value="selectedModel.metrics.memoryUsage" suffix="MB" />
            </el-col>
          </el-row>
        </div>
      </div>
    </el-dialog>

    <!-- 性能评估对话框 -->
    <el-dialog v-model="showEvaluationDialog" title="性能评估" width="1000px" :close-on-click-modal="false">
      <!-- 评估配置阶段 -->
      <div v-if="!evaluating && !evaluationResult" class="evaluation-config">
        <h3>评估配置</h3>
        <el-form :model="evaluationConfig" label-width="120px">
          <el-form-item label="选择数据集">
            <el-select v-model="evaluationConfig.dataset" placeholder="请选择评估数据集" style="width: 100%">
              <el-option
                v-for="dataset in availableDatasets"
                :key="dataset.value"
                :label="dataset.label"
                :value="dataset.value"
              >
                <div class="dataset-option">
                  <div class="dataset-name">{{ dataset.label }}</div>
                  <div class="dataset-desc">{{ dataset.description }}</div>
                </div>
              </el-option>
            </el-select>
          </el-form-item>

          <el-form-item label="评估类型">
            <el-radio-group v-model="evaluationConfig.type">
              <el-radio value="comprehensive">全面评估</el-radio>
              <el-radio value="accuracy">准确率测试</el-radio>
              <el-radio value="speed">速度测试</el-radio>
              <el-radio value="memory">内存测试</el-radio>
            </el-radio-group>
          </el-form-item>

          <el-form-item label="样本数量">
            <el-select v-model="evaluationConfig.sampleSize" placeholder="选择测试样本数量">
              <el-option label="1,000 样本（快速）" value="1000" />
              <el-option label="5,000 样本（标准）" value="5000" />
              <el-option label="10,000 样本（完整）" value="10000" />
              <el-option label="全部样本（最准确）" value="all" />
            </el-select>
          </el-form-item>

          <el-form-item>
            <el-button
              type="primary"
              @click="startEvaluation"
              :disabled="!evaluationConfig.dataset"
            >
              开始评估
            </el-button>
            <el-button @click="showEvaluationDialog = false">取消</el-button>
          </el-form-item>
        </el-form>

        <!-- 数据集信息 -->
        <div v-if="selectedDatasetInfo" class="dataset-info">
          <h4>数据集详情</h4>
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="数据集名称">{{ selectedDatasetInfo.label }}</el-descriptions-item>
            <el-descriptions-item label="数据类型">{{ selectedDatasetInfo.type }}</el-descriptions-item>
            <el-descriptions-item label="样本总数">{{ selectedDatasetInfo.totalSamples }}</el-descriptions-item>
            <el-descriptions-item label="类别数量">{{ selectedDatasetInfo.classes }}</el-descriptions-item>
            <el-descriptions-item label="适用模型" :span="2">{{ selectedDatasetInfo.suitableModels }}</el-descriptions-item>
            <el-descriptions-item label="描述" :span="2">{{ selectedDatasetInfo.description }}</el-descriptions-item>
          </el-descriptions>
        </div>
      </div>

      <!-- 评估进行中 -->
      <div v-if="evaluating" class="evaluation-loading">
        <el-skeleton :rows="8" animated />
        <div class="loading-text">
          正在使用 {{ getDatasetLabel(evaluationConfig.dataset) }} 数据集进行性能评估，请稍候...
        </div>
        <div class="evaluation-progress">
          <el-progress :percentage="evaluationProgress" :status="evaluationProgress === 100 ? 'success' : null" />
          <p class="progress-text">{{ evaluationProgressText }}</p>
        </div>
      </div>

      <div v-else-if="evaluationResult" class="evaluation-result">
        <!-- 评估概览 -->
        <div class="evaluation-header">
          <h3>{{ selectedModel && selectedModel.name ? selectedModel.name : '未知模型' }} 性能评估报告</h3>
          <div class="evaluation-score">
            <el-statistic title="综合评分" :value="evaluationResult.score" suffix="/100">
              <template #title>
                <div style="display: inline-flex; align-items: center">
                  综合评分
                  <el-tooltip content="基于准确率、速度和内存使用的综合评分" placement="top">
                    <el-icon style="margin-left: 4px"><QuestionFilled /></el-icon>
                  </el-tooltip>
                </div>
              </template>
            </el-statistic>
          </div>
        </div>

        <!-- 评估数据集信息 -->
        <div class="dataset-info-section">
          <h4>评估数据集</h4>
          <el-descriptions :column="3" border size="small">
            <el-descriptions-item label="数据集名称">{{ evaluationResult.dataset.name }}</el-descriptions-item>
            <el-descriptions-item label="数据类型">{{ evaluationResult.dataset.type }}</el-descriptions-item>
            <el-descriptions-item label="测试样本">{{ evaluationResult.dataset.sampleSize.toLocaleString() }}</el-descriptions-item>
            <el-descriptions-item label="总样本数">{{ evaluationResult.dataset.totalSamples.toLocaleString() }}</el-descriptions-item>
            <el-descriptions-item label="类别数量">{{ evaluationResult.dataset.classes }}</el-descriptions-item>
            <el-descriptions-item label="评估类型">{{ getEvaluationTypeLabel(evaluationResult.evaluationType) }}</el-descriptions-item>
          </el-descriptions>
        </div>

        <!-- 核心指标 -->
        <div class="metrics-section">
          <h4>核心性能指标</h4>
          <el-row :gutter="20">
            <el-col :span="6">
              <el-card class="metric-card">
                <el-statistic
                  title="准确率"
                  :value="evaluationResult.metrics.accuracy.value"
                  :precision="1"
                  suffix="%"
                />
                <div class="metric-desc">{{ evaluationResult.metrics.accuracy.description }}</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="metric-card">
                <el-statistic
                  title="推理速度"
                  :value="evaluationResult.metrics.inferenceSpeed.value"
                  :precision="0"
                  suffix="ms"
                />
                <div class="metric-desc">{{ evaluationResult.metrics.inferenceSpeed.description }}</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="metric-card">
                <el-statistic
                  title="内存占用"
                  :value="evaluationResult.metrics.memoryUsage.value"
                  :precision="0"
                  suffix="MB"
                />
                <div class="metric-desc">{{ evaluationResult.metrics.memoryUsage.description }}</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="metric-card">
                <el-statistic
                  title="吞吐量"
                  :value="evaluationResult.metrics.throughput.value"
                  :precision="0"
                  suffix="req/s"
                />
                <div class="metric-desc">{{ evaluationResult.metrics.throughput.description }}</div>
              </el-card>
            </el-col>
          </el-row>
        </div>

        <!-- 性能基准 -->
        <div class="benchmarks-section">
          <h4>性能基准测试</h4>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-card>
                <template #header>延迟分布</template>
                <el-descriptions :column="1" size="small">
                  <el-descriptions-item label="P50 (中位数)">
                    {{ evaluationResult.benchmarks.latency.p50.toFixed(1) }}ms
                  </el-descriptions-item>
                  <el-descriptions-item label="P95">
                    {{ evaluationResult.benchmarks.latency.p95.toFixed(1) }}ms
                  </el-descriptions-item>
                  <el-descriptions-item label="P99">
                    {{ evaluationResult.benchmarks.latency.p99.toFixed(1) }}ms
                  </el-descriptions-item>
                </el-descriptions>
              </el-card>
            </el-col>
            <el-col :span="12">
              <el-card>
                <template #header>资源使用率</template>
                <el-descriptions :column="1" size="small">
                  <el-descriptions-item label="CPU使用率">
                    {{ evaluationResult.benchmarks.resourceUsage.cpu.toFixed(1) }}%
                  </el-descriptions-item>
                  <el-descriptions-item label="GPU使用率">
                    {{ evaluationResult.benchmarks.resourceUsage.gpu.toFixed(1) }}%
                  </el-descriptions-item>
                  <el-descriptions-item label="内存使用率">
                    {{ evaluationResult.benchmarks.resourceUsage.memory.toFixed(0) }}MB
                  </el-descriptions-item>
                </el-descriptions>
              </el-card>
            </el-col>
          </el-row>
        </div>

        <!-- 压缩对比 -->
        <div v-if="evaluationResult.comparison" class="comparison-section">
          <h4>压缩效果对比</h4>
          <el-alert
            title="该模型是压缩模型，以下是与原始模型的对比结果"
            type="info"
            :closable="false"
            style="margin-bottom: 15px"
          />
          <el-row :gutter="20">
            <el-col :span="8">
              <el-statistic
                title="大小减少"
                :value="evaluationResult.comparison.improvements.sizeReduction"
              />
            </el-col>
            <el-col :span="8">
              <el-statistic
                title="速度提升"
                :value="evaluationResult.comparison.improvements.speedImprovement"
              />
            </el-col>
            <el-col :span="8">
              <el-statistic
                title="准确率损失"
                :value="evaluationResult.comparison.improvements.accuracyLoss"
              />
            </el-col>
          </el-row>
        </div>

        <!-- 建议和优化 -->
        <div class="recommendations-section">
          <h4>优化建议</h4>
          <div v-for="(rec, index) in evaluationResult.recommendations" :key="index">
            <el-alert
              :title="rec.title"
              :description="rec.description"
              :type="rec.type"
              :closable="false"
              style="margin-bottom: 10px"
            />
          </div>
        </div>
      </div>

      <template #footer>
        <span class="dialog-footer">
          <el-button @click="showEvaluationDialog = false">关闭</el-button>
          <el-button v-if="evaluationResult" type="primary" @click="exportEvaluationReport">
            导出报告
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus, Search, Refresh, Document, View, VideoPlay, VideoPause,
  Edit, Delete, UploadFilled, DataAnalysis, QuestionFilled
} from '@element-plus/icons-vue'

definePageMeta({
  layout: 'default'
})

// API composable
const modelsApi = useModelsApi()

// 响应式数据
const loading = ref(false)
const searchQuery = ref('')
// statusFilter removed
const typeFilter = ref('')
const currentPage = ref(1)
const pageSize = ref(20)
const totalModels = ref(0)
const showAddDialog = ref(false)
const showDetailDialog = ref(false)
const showEvaluationDialog = ref(false)
const selectedModel = ref(null)
const evaluationResult = ref(null)
const evaluating = ref(false)
const evaluationProgress = ref(0)
const evaluationProgressText = ref('')
const addingModel = ref(false)
const modelFormRef = ref()

// 评估配置
const evaluationConfig = ref({
  dataset: '',
  type: 'comprehensive',
  sampleSize: '5000'
})

// 可用数据集
const availableDatasets = ref([
  {
    value: 'cifar10',
    label: 'CIFAR-10',
    description: '10类自然图像分类数据集',
    type: '图像分类',
    totalSamples: '60,000',
    classes: '10',
    suitableModels: '图像分类模型、CNN模型'
  },
  {
    value: 'mnist',
    label: 'MNIST',
    description: '手写数字识别数据集',
    type: '图像分类',
    totalSamples: '70,000',
    classes: '10',
    suitableModels: '图像分类模型、CNN模型'
  },
  {
    value: 'sentiment140',
    label: 'Sentiment140',
    description: '推特情感分析数据集',
    type: '文本分类',
    totalSamples: '1,600,000',
    classes: '2',
    suitableModels: '文本分类模型、NLP模型'
  },
  {
    value: 'imdb',
    label: 'IMDB Reviews',
    description: '电影评论情感分析数据集',
    type: '文本分类',
    totalSamples: '50,000',
    classes: '2',
    suitableModels: '文本分类模型、NLP模型'
  },
  {
    value: 'coco',
    label: 'MS COCO',
    description: '目标检测和图像分割数据集',
    type: '目标检测',
    totalSamples: '330,000',
    classes: '80',
    suitableModels: '目标检测模型、分割模型'
  },
  {
    value: 'squad',
    label: 'SQuAD 2.0',
    description: '阅读理解问答数据集',
    type: '问答系统',
    totalSamples: '150,000',
    classes: 'N/A',
    suitableModels: '问答模型、语言理解模型'
  }
])

// 模型数据
const models = ref([])

// 新模型表单
const newModel = ref({
  name: '',
  description: '',
  type: '',
  version: '',
  fileName: ''
})

// 表单验证规则
const modelRules = {
  name: [
    { required: true, message: '请输入模型名称', trigger: 'blur' }
  ],
  description: [
    { required: true, message: '请输入模型描述', trigger: 'blur' }
  ],
  type: [
    { required: true, message: '请选择模型类型', trigger: 'change' }
  ],
  version: [
    { required: true, message: '请输入版本号', trigger: 'blur' }
  ]
}

// 加载模型数据
const loadModels = async () => {
  try {
    loading.value = true
    const response = await modelsApi.getModels({
      page: currentPage.value,
      pageSize: pageSize.value,
      search: searchQuery.value,
      type: typeFilter.value
    })

    models.value = response.models
    totalModels.value = response.pagination.total
  } catch (error) {
    console.error('加载模型数据失败:', error)
    ElMessage.error('加载模型数据失败')
  } finally {
    loading.value = false
  }
}

// 计算属性 - 现在直接返回从API获取的数据
const filteredModels = computed(() => {
  return models.value
})

// 选中数据集的详细信息
const selectedDatasetInfo = computed(() => {
  if (!evaluationConfig.value.dataset) return null
  return availableDatasets.value.find(ds => ds.value === evaluationConfig.value.dataset)
})

// 获取数据集标签
const getDatasetLabel = (datasetValue) => {
  const dataset = availableDatasets.value.find(ds => ds.value === datasetValue)
  return dataset ? dataset.label : datasetValue
}

// 获取评估类型标签
const getEvaluationTypeLabel = (type) => {
  const typeMap = {
    'comprehensive': '全面评估',
    'accuracy': '准确率测试',
    'speed': '速度测试',
    'memory': '内存测试'
  }
  return typeMap[type] || type
}

// Status-related functions removed

const getTypeTagType = (type) => {
  const typeMap = {
    'text-generation': 'primary',
    'image-recognition': 'success',
    'speech-recognition': 'warning',
    'multimodal': 'danger'
  }
  return typeMap[type] || 'info'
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

const formatDate = (date) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 事件处理函数
const handleSearch = () => {
  currentPage.value = 1
  loadModels()
}

const handleFilter = () => {
  currentPage.value = 1
  loadModels()
}

// 分页相关方法已注释
// const handleSizeChange = (val) => {
//   pageSize.value = val
//   currentPage.value = 1
//   loadModels()
// }

// const handleCurrentChange = (val) => {
//   currentPage.value = val
//   loadModels()
// }

const refreshModels = () => {
  loadModels()
  ElMessage.success('刷新成功')
}

const viewModel = async (model) => {
  try {
    const modelDetail = await modelsApi.getModel(model.id)
    selectedModel.value = modelDetail
    showDetailDialog.value = true
  } catch (error) {
    console.error('获取模型详情失败:', error)
    ElMessage.error('获取模型详情失败')
  }
}

const deployModel = async (model) => {
  try {
    await ElMessageBox.confirm(
      `确定要部署模型 "${model.name}" 吗？`,
      '确认部署',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await modelsApi.deployModel(model.id)
    ElMessage.info('开始部署模型...')

    // 刷新模型列表以获取最新状态
    setTimeout(() => {
      loadModels()
      ElMessage.success('模型部署成功')
    }, 3000)
  } catch (error) {
    if (error.message) {
      ElMessage.error(error.message)
    }
  }
}

const stopModel = async (model) => {
  try {
    await ElMessageBox.confirm(
      `确定要停止模型 "${model.name}" 吗？`,
      '确认停止',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await modelsApi.stopModel(model.id)
    ElMessage.success('模型已停止')
    loadModels() // 刷新列表
  } catch (error) {
    if (error.message) {
      ElMessage.error(error.message)
    }
  }
}

const evaluateModel = (model) => {
  selectedModel.value = model
  evaluationResult.value = null
  evaluating.value = false
  evaluationProgress.value = 0
  evaluationProgressText.value = ''

  // 重置评估配置
  evaluationConfig.value = {
    dataset: '',
    type: 'comprehensive',
    sampleSize: '5000'
  }

  showEvaluationDialog.value = true
  ElMessage.info(`准备评估模型: ${model.name}`)
}

// 开始评估
const startEvaluation = async () => {
  if (!evaluationConfig.value.dataset) {
    ElMessage.warning('请选择评估数据集')
    return
  }

  try {
    evaluating.value = true
    evaluationProgress.value = 0
    evaluationProgressText.value = '准备评估环境...'

    // 模拟评估进度
    const progressSteps = [
      { progress: 10, text: '加载数据集...' },
      { progress: 30, text: '初始化模型...' },
      { progress: 50, text: '运行评估测试...' },
      { progress: 80, text: '计算性能指标...' },
      { progress: 95, text: '生成评估报告...' },
      { progress: 100, text: '评估完成' }
    ]

    for (const step of progressSteps) {
      await new Promise(resolve => setTimeout(resolve, 800))
      evaluationProgress.value = step.progress
      evaluationProgressText.value = step.text
    }

    // 调用API进行评估
    const result = await modelsApi.evaluateModel(selectedModel.value.id, {
      dataset: evaluationConfig.value.dataset,
      type: evaluationConfig.value.type,
      sampleSize: evaluationConfig.value.sampleSize
    })

    evaluationResult.value = result
    ElMessage.success('性能评估完成')
  } catch (error) {
    console.error('性能评估失败:', error)
    ElMessage.error('性能评估失败，请重试')
    showEvaluationDialog.value = false
  } finally {
    evaluating.value = false
  }
}

const exportEvaluationReport = () => {
  if (!evaluationResult.value) return

  const report = {
    modelName: selectedModel.value?.name,
    evaluationTime: evaluationResult.value.timestamp,
    score: evaluationResult.value.score,
    metrics: evaluationResult.value.metrics,
    benchmarks: evaluationResult.value.benchmarks,
    recommendations: evaluationResult.value.recommendations
  }

  const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${selectedModel.value?.name}_evaluation_report.json`
  a.click()
  URL.revokeObjectURL(url)

  ElMessage.success('评估报告已导出')
}

const editModel = (model) => {
  // 这里可以打开编辑对话框
  ElMessage.info('编辑功能开发中...')
}

const deleteModel = async (model) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除模型 "${model.name}" 吗？此操作不可恢复！`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await modelsApi.deleteModel(model.id)
    ElMessage.success('模型删除成功')
    loadModels() // 刷新列表
  } catch (error) {
    if (error.message) {
        ElMessage.error(error.message)
    }
  }
}

const handleFileChange = (file) => {
  newModel.value.fileName = file.name
}

const addModel = async () => {
  if (!modelFormRef.value) return

  try {
    await modelFormRef.value.validate()
    addingModel.value = true

    await modelsApi.createModel({
      name: newModel.value.name,
      description: newModel.value.description,
      type: newModel.value.type,
      version: newModel.value.version
    })

    // 重置表单
    newModel.value = {
      name: '',
      description: '',
      type: '',
      version: '',
      fileName: ''
    }

    addingModel.value = false
    showAddDialog.value = false
    ElMessage.success('模型添加成功')
    loadModels() // 刷新列表
  } catch (error) {
    addingModel.value = false
    if (error.message) {
      ElMessage.error(error.message)
    } else {
      console.error('表单验证失败:', error)
    }
  }
}

// 防抖函数
const debounceTimer = ref(null)

// 监听搜索和筛选条件变化
watch([searchQuery, typeFilter], () => {
  if (debounceTimer.value) {
    clearTimeout(debounceTimer.value)
  }
  debounceTimer.value = setTimeout(() => {
    if (currentPage.value) { // 确保组件还存在
      currentPage.value = 1
      loadModels()
    }
  }, 300)
})

// 生命周期
onMounted(() => {
  loadModels()
})

onUnmounted(() => {
  // 清理防抖定时器
  if (debounceTimer.value) {
    clearTimeout(debounceTimer.value)
    debounceTimer.value = null
  }

  // 重置所有状态
  loading.value = false
  showAddDialog.value = false
  showDetailDialog.value = false
  showEvaluationDialog.value = false
  evaluating.value = false
  addingModel.value = false
  selectedModel.value = null
  evaluationResult.value = null
})
</script>

<style scoped>
.models-page {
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
  color: #303133;
  font-size: 24px;
  font-weight: 600;
}

.search-section {
  margin-bottom: 20px;
  padding: 20px;
  background: #f8f9fa;
  border-radius: 8px;
}

.models-list {
  margin-bottom: 20px;
}

.model-name {
  display: flex;
  align-items: center;
  gap: 8px;
}

.model-icon {
  color: #409eff;
}

.pagination-section {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.uploaded-file {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  padding: 8px 12px;
  background: #f0f9ff;
  border: 1px solid #b3d8ff;
  border-radius: 4px;
  color: #409eff;
}

.model-detail {
  padding: 10px 0;
}

.model-metrics {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;
}

.model-metrics h3 {
  margin-bottom: 15px;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.el-button-group .el-button {
  margin: 0;
}

.el-button-group .el-button + .el-button {
  margin-left: 0;
}

.upload-demo {
  width: 100%;
}

.el-upload-dragger {
  width: 100%;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .models-page {
    padding: 10px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .search-section .el-row {
    flex-direction: column;
  }

  .search-section .el-col {
    width: 100%;
    margin-bottom: 10px;
  }

  .el-table {
    font-size: 12px;
  }

  .el-button-group .el-button {
    padding: 5px 8px;
  }
}

/* 表格样式优化 */
.el-table .el-table__header-wrapper th {
  background-color: #fafafa;
  color: #606266;
  font-weight: 600;
}

.el-table .el-table__row:hover {
  background-color: #f5f7fa;
}

/* 状态标签样式 */
.el-tag {
  font-weight: 500;
}

/* 统计数字样式 */
.el-statistic {
  text-align: center;
}

.el-statistic .el-statistic__content {
  font-size: 24px;
  font-weight: 600;
}

.el-statistic .el-statistic__title {
  font-size: 14px;
  color: #909399;
  margin-bottom: 8px;
}

/* 性能评估对话框样式 */
.evaluation-loading {
  text-align: center;
  padding: 40px 0;
}

.loading-text {
  margin-top: 20px;
  color: #909399;
  font-size: 14px;
}

.evaluation-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.evaluation-header h3 {
  margin: 0;
  color: #303133;
  font-size: 18px;
  font-weight: 600;
}

.evaluation-score {
  text-align: center;
}

.metrics-section,
.benchmarks-section,
.comparison-section,
.recommendations-section {
  margin-bottom: 30px;
}

.metrics-section h4,
.benchmarks-section h4,
.comparison-section h4,
.recommendations-section h4 {
  margin: 0 0 15px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.metric-card {
  text-align: center;
  height: 120px;
}

.metric-card .el-statistic {
  margin-bottom: 10px;
}

.metric-desc {
  font-size: 12px;
  color: #909399;
  line-height: 1.4;
}

/* 评估配置样式 */
.evaluation-config {
  padding: 20px 0;
}

.evaluation-config h3 {
  margin: 0 0 20px 0;
  color: #303133;
  font-size: 18px;
  font-weight: 600;
}

.dataset-option {
  padding: 5px 0;
}

.dataset-name {
  font-weight: 600;
  color: #303133;
}

.dataset-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.dataset-info {
  margin-top: 20px;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.dataset-info h4 {
  margin: 0 0 15px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.dataset-info-section {
  margin-bottom: 30px;
}

.dataset-info-section h4 {
  margin: 0 0 15px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.evaluation-progress {
  margin-top: 20px;
  text-align: center;
}

.progress-text {
  margin-top: 10px;
  color: #606266;
  font-size: 14px;
}
</style>
