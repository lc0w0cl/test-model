export default defineNuxtPlugin(() => {
  // 全局API配置
  $fetch.create({
    onResponseError({ response }) {
      // 统一处理API响应错误
      if (response.status === 401) {
        // 处理未授权错误
        console.warn('未授权访问')
      } else if (response.status === 403) {
        // 处理禁止访问错误
        console.warn('禁止访问')
      } else if (response.status === 404) {
        // 处理资源不存在错误
        console.warn('资源不存在')
      } else if (response.status >= 500) {
        // 处理服务器错误
        console.error('服务器错误')
      }
    },
    onRequestError({ error }) {
      // 处理请求错误
      console.error('请求错误:', error)
    }
  })
})
