<template>
  <NuxtLayout>
    <NuxtPage :key="$route.fullPath" />
  </NuxtLayout>
</template>

<script setup>
import { onMounted } from 'vue'
import { useWebSocket, WebSocketConfigs } from '~/composables/useWebSocket'

// 使用主要的WebSocket连接
const {
  socket,
  isConnected,
  connect,
  disconnect,
  sendMessage,
  addMessage
} = useWebSocket(WebSocketConfigs.main)

// 页面加载时自动连接
onMounted(() => {
  // 延迟一点时间再连接，确保页面完全加载
  setTimeout(() => {
    connect()
  }, 1000)
})

// 将WebSocket相关函数暴露给全局，供其他组件使用
if (process.client) {
  window.$websocket = {
    socket,
    isConnected,
    connect,
    disconnect,
    sendMessage,
    addMessage
  }
}
</script>
