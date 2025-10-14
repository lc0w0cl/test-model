# 大模型推理平台

基于 Nuxt 3 + Element Plus 构建的大模型管理和推理平台，包含完整的 Mock 数据中心。

## 功能特性

- 🚀 **模型管理**: 完整的模型CRUD操作，支持模型部署、停止、删除等操作
- 🔍 **模型推理**: 支持文本推理和图像推理功能
- 📊 **数据可视化**: 模型性能指标展示和统计
- 🎨 **现代化UI**: 基于Element Plus的响应式界面设计
- 🔧 **Mock数据中心**: 完整的API模拟系统，支持开发和测试

## 技术栈

- **前端框架**: Nuxt 3 + Vue 3
- **UI组件库**: Element Plus
- **开发语言**: TypeScript/JavaScript
- **样式**: CSS3 + Element Plus主题
- **API**: Nuxt Server API (Mock数据)

## 项目结构

```
├── pages/                  # 页面组件
│   ├── index.vue          # 首页
│   ├── models.vue         # 模型管理页面
│   ├── inference.vue      # 模型推理页面
│   ├── compression.vue    # 模型压缩页面
│   └── federation.vue     # 联邦学习页面
├── server/                # 服务端API
│   ├── api/               # API路由
│   │   ├── models/        # 模型相关API
│   │   └── inference/     # 推理相关API
│   └── mock/              # Mock数据
├── composables/           # 组合式函数
│   ├── useModelsApi.ts    # 模型API封装
│   └── useInferenceApi.ts # 推理API封装
├── layouts/               # 布局组件
├── plugins/               # 插件配置
└── utils/                 # 工具函数
```

## Mock数据中心

### API接口

#### 模型管理API
- `GET /api/models` - 获取模型列表（支持分页、搜索、筛选）
- `POST /api/models` - 创建新模型
- `GET /api/models/:id` - 获取模型详情
- `PUT /api/models/:id` - 更新模型信息
- `DELETE /api/models/:id` - 删除模型
- `POST /api/models/:id/deploy` - 部署模型
- `POST /api/models/:id/stop` - 停止模型

#### 推理API
- `POST /api/inference/text` - 文本推理
- `POST /api/inference/image` - 图像推理

### 数据特性

- **真实模拟**: 模拟真实的API响应时间和数据结构
- **状态管理**: 支持模型状态变更（运行中、已停止、部署中、错误）
- **数据持久**: 在开发过程中保持数据状态
- **错误处理**: 完整的错误响应和边界情况处理

## 安装和运行

### 环境要求
- Node.js 16+
- npm/yarn/pnpm

### 安装依赖

```bash
npm install
# 或
yarn install
# 或
pnpm install
```

### 开发模式

```bash
npm run dev
# 或
yarn dev
# 或
pnpm dev
```

访问 http://localhost:3000 查看应用

### 生产构建

```bash
npm run build
# 或
yarn build
# 或
pnpm build
```

### 预览生产版本

```bash
npm run preview
# 或
yarn preview
# 或
pnpm preview
```

## 使用说明

### 模型管理
1. 访问"模型管理"页面查看所有模型
2. 使用搜索和筛选功能快速找到目标模型
3. 点击"添加模型"创建新模型
4. 使用操作按钮进行模型部署、停止、编辑、删除等操作

### 模型推理
1. 访问"模型推理"页面
2. 选择"文字推理"或"图片推理"标签
3. 输入相应的内容并点击"开始推理"
4. 查看推理结果

### API使用示例

```javascript
// 获取模型列表
const { getModels } = useModelsApi()
const response = await getModels({
  page: 1,
  pageSize: 20,
  search: 'GPT',
  status: 'running'
})

// 文本推理
const { inferText } = useInferenceApi()
const result = await inferText({
  text: '你好，世界！',
  modelId: 1
})
```

## 开发指南

### 添加新的API接口
1. 在 `server/api/` 目录下创建新的API文件
2. 在 `composables/` 目录下创建对应的API封装
3. 在页面中使用封装好的API函数

### 扩展Mock数据
1. 修改 `server/mock/` 目录下的数据文件
2. 更新对应的API接口以支持新的数据结构
3. 更新前端页面以展示新的数据

## 贡献

欢迎提交Issue和Pull Request来改进这个项目！

## 许可证

MIT License
