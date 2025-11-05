export default defineNuxtRouteMiddleware((to, from) => {
  // 仅在客户端执行
  if (process.client) {
    const isLoggedIn = localStorage.getItem('isLoggedIn') === 'true'
    
    // 如果访问登录页面且已登录，重定向到首页
    if (to.path === '/login' && isLoggedIn) {
      return navigateTo('/')
    }
    
    // 如果访问其他页面但未登录，重定向到登录页
    if (to.path !== '/login' && !isLoggedIn) {
      return navigateTo('/login')
    }
  }
})