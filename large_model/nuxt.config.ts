// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  ssr: false, // 禁用服务端渲染，切换为客户端渲染 (SPA) 模式
  css: [
    'element-plus/dist/index.css',
    '@/assets/css/global.css'
  ],
  build: {
    transpile: ['element-plus/es']
  },
  modules: [],
  app: {
    head: {
      title: '大模型推理平台',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' }
      ]
    },
    pageTransition: false,
    layoutTransition: false
  }
})
