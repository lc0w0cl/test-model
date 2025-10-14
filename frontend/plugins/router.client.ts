export default defineNuxtPlugin((nuxtApp) => {
  // 全局错误处理
  nuxtApp.vueApp.config.errorHandler = (error, instance, info) => {
    console.error('Vue Error:', error)
    console.error('Component:', instance)
    console.error('Info:', info)

    // 防止错误传播导致应用崩溃
    if (error.message && error.message.includes("Cannot read properties of null")) {
      console.warn('Caught null reference error, preventing crash')
      return false
    }
  }

  // 路由错误处理
  if (process.client) {
    const router = useRouter()

    router.onError((error) => {
      console.error('Router Error:', error)
    })

    // 路由切换前清理
    router.beforeEach((to, from, next) => {
      // 清理可能的定时器和状态
      if (window.debounceTimer) {
        clearTimeout(window.debounceTimer)
        window.debounceTimer = null
      }
      next()
    })
  }
})
