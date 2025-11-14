import { ref, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'

/**
 * WebSocket 连接管理 Composable
 * @param {Object} options - 配置选项
 * @param {string} options.url - WebSocket 服务器地址
 * @param {Array} options.transports - 传输方式，默认为 ['websocket']
 * @param {boolean} options.autoConnect - 是否自动连接，默认为 false
 * @param {boolean} options.showMessages - 是否显示连接消息，默认为 true
 * @param {Object} options.events - 事件监听器配置
 */
export function useWebSocket(options = {}) {
  const {
    url,
    transports = ['websocket'],
    autoConnect = false,
    showMessages = true,
    events = {}
  } = options

  // 响应式状态
  const socket = ref(null)
  const isConnected = ref(false)
  const isConnecting = ref(false)

  // 添加消息日志函数
  function addMessage(message, type = 'info') {
    if (!showMessages) return
    
    const timestamp = new Date().toLocaleTimeString()
    const logMessage = `[${timestamp}] ${message}`
    
    // 根据消息类型显示不同的Element Plus消息
    switch (type) {
      case 'success':
        ElMessage.success(logMessage)
        break
      case 'error':
        ElMessage.error(logMessage)
        break
      case 'warning':
        ElMessage.warning(logMessage)
        break
      default:
        ElMessage.info(logMessage)
    }
    
    // 同时输出到控制台
    console.log(`WebSocket ${type.toUpperCase()}: ${logMessage}`)
  }

  // 更新连接状态
  function updateStatus(connected) {
    isConnected.value = connected
    isConnecting.value = false
    
    if (connected) {
      console.log(`WebSocket状态: 已连接到 ${url}`)
    } else {
      console.log(`WebSocket状态: 未连接到 ${url}`)
    }
  }

  // 建立WebSocket连接
  async function connect() {
    if (socket.value && socket.value.connected) {
      addMessage('WebSocket已经连接了！', 'info')
      return socket.value
    }
    
    if (isConnecting.value) {
      addMessage('WebSocket正在连接中...', 'info')
      return
    }

    if (!url) {
      addMessage('WebSocket URL未配置', 'error')
      return
    }
    
    try {
      isConnecting.value = true
      
      // 动态导入socket.io-client
      const { io } = await import('socket.io-client')
      
      // 连接到WebSocket服务器
      socket.value = io(url, {
        transports,
        upgrade: true,
        rememberUpgrade: true
      })
      
      // 基础事件监听
      socket.value.on('connect', function() {
        addMessage(`WebSocket连接成功！连接到 ${url}`, 'success')
        updateStatus(true)
        
        // 调用自定义连接事件
        if (events.onConnect) {
          events.onConnect(socket.value)
        }
      })
      
      socket.value.on('disconnect', function() {
        addMessage(`WebSocket连接断开！从 ${url}`, 'error')
        updateStatus(false)
        
        // 调用自定义断开事件
        if (events.onDisconnect) {
          events.onDisconnect()
        }
      })
      
      socket.value.on('message', function(data) {
        addMessage(`收到消息: ${data.message || data}`, 'info')
        
        // 调用自定义消息事件
        if (events.onMessage) {
          events.onMessage(data)
        }
      })
      
      socket.value.on('response', function(data) {
        addMessage(`服务器响应: ${data.message || data}`, 'success')
        
        // 调用自定义响应事件
        if (events.onResponse) {
          events.onResponse(data)
        }
      })
      
      socket.value.on('error', function(error) {
        addMessage(`WebSocket错误: ${error}`, 'error')
        updateStatus(false)
        
        // 调用自定义错误事件
        if (events.onError) {
          events.onError(error)
        }
      })

      // 注册自定义事件监听器
      if (events.customEvents) {
        Object.entries(events.customEvents).forEach(([eventName, handler]) => {
          socket.value.on(eventName, handler)
        })
      }
      
      return socket.value
      
    } catch (error) {
      addMessage(`WebSocket连接失败: ${error.message}`, 'error')
      updateStatus(false)
      isConnecting.value = false
      throw error
    }
  }

  // 断开WebSocket连接
  function disconnect() {
    if (socket.value) {
      socket.value.disconnect()
      socket.value = null
      updateStatus(false)
      addMessage(`主动断开WebSocket连接从 ${url}`, 'info')
    }
  }

  // 发送消息到WebSocket服务器
  function sendMessage(message, type = 'message') {
    if (!socket.value || !socket.value.connected) {
      addMessage('WebSocket未连接，无法发送消息', 'error')
      return false
    }
    
    try {
      const data = {
        message: message,
        timestamp: new Date().toISOString()
      }
      socket.value.emit(type, data)
      addMessage(`发送消息: ${message}`, 'info')
      return true
    } catch (error) {
      addMessage(`发送消息失败: ${error.message}`, 'error')
      return false
    }
  }

  // 发送自定义事件
  function emit(eventName, data) {
    if (!socket.value || !socket.value.connected) {
      addMessage('WebSocket未连接，无法发送事件', 'error')
      return false
    }
    
    try {
      socket.value.emit(eventName, data)
      console.log(`发送事件 ${eventName}:`, data)
      return true
    } catch (error) {
      addMessage(`发送事件失败: ${error.message}`, 'error')
      return false
    }
  }

  // 监听自定义事件
  function on(eventName, handler) {
    if (socket.value) {
      socket.value.on(eventName, handler)
    } else {
      console.warn(`WebSocket未初始化，无法监听事件 ${eventName}`)
    }
  }

  // 移除事件监听器
  function off(eventName, handler) {
    if (socket.value) {
      socket.value.off(eventName, handler)
    }
  }

  // 自动连接
  if (autoConnect && url) {
    connect()
  }

  // 页面卸载时自动断开连接
  onUnmounted(() => {
    disconnect()
  })

  return {
    // 状态
    socket,
    isConnected,
    isConnecting,
    
    // 方法
    connect,
    disconnect,
    sendMessage,
    emit,
    on,
    off,
    addMessage,
    updateStatus
  }
}

// 预定义的WebSocket配置
export const WebSocketConfigs = {
  // 主要的Socket.IO服务器
  main: {
    url: 'http://192.168.50.231:5001',
    transports: ['websocket'],
    showMessages: true
  },
  
  // 联邦学习服务器
  federation: {
    url: 'http://192.168.50.231:5002',
    transports: ['websocket'],
    showMessages: false // 联邦学习消息通过自定义处理
  }
}

// API 服务器配置（与 WebSocket 配置保持一致）
export const ApiServerConfigs = {
  MAIN_SERVER: 'http://192.168.50.231:5001',
  FEDERATION_SERVER: 'http://192.168.50.231:5002'
}