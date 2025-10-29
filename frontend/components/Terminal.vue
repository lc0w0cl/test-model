<template>
  <div class="terminal-wrapper">
    <div class="terminal-header">
      <span class="terminal-title">{{ title }}</span>
      <el-button size="small" @click="clearTerminal">清空</el-button>
    </div>
    <div ref="terminalContainer" class="terminal-container"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, defineProps } from 'vue'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import '@xterm/xterm/css/xterm.css'

const props = defineProps({
  title: {
    type: String,
    default: '日志终端'
  }
})

// 终端实例
const terminalContainer = ref(null)
let terminal = null
let fitAddon = null

// 初始化终端
const initTerminal = () => {
  if (!terminalContainer.value) return

  // 创建终端实例（不要用const重新声明，直接赋值给外部变量）
  terminal = new Terminal({
    rendererType: "canvas", //渲染类型
    cursorBlink: true,
    fontSize: 16,
    fontFamily: 'Consolas, "Courier New", monospace',
    theme: {
      background: '#1a1a1a',
      foreground: '#ffffff',
      cursor: '#ffffff',
      selection: '#3e3e3e',
      // 添加标准ANSI颜色支持
      black: '#000000',
      red: '#ff0000',
      green: '#00ff00',
      yellow: '#ffff00',
      blue: '#0000ff',
      magenta: '#ff00ff',
      cyan: '#00ffff',
      white: '#ffffff',
      brightBlack: '#808080',
      brightRed: '#ff8080',
      brightGreen: '#80ff80',
      brightYellow: '#ffff80',
      brightBlue: '#8080ff',
      brightMagenta: '#ff80ff',
      brightCyan: '#80ffff',
      brightWhite: '#ffffff'
    },
    rows: 24,
    // 启用ANSI颜色支持
    allowTransparency: false,
    convertEol: true,
    // 支持256色
    allowProposedApi: true
  })

  // 创建适配插件（不要用const重新声明）
  fitAddon = new FitAddon()
  terminal.loadAddon(fitAddon)

  // 挂载到 DOM
  terminal.open(terminalContainer.value)
  
  // 自适应尺寸
  fitAddon.fit()

  // 欢迎信息
  terminal.writeln('暂无任务中...')
  terminal.writeln('')
}

// 写入一行数据
const writeln = (data) => {
  if (terminal) {
    terminal.writeln(data)
  }
}

// 写入数据(不换行)
const write = (data) => {
  if (terminal) {
    terminal.write(data)
  }
}

// 清空终端
const clearTerminal = () => {
  if (terminal) {
    terminal.clear()
    terminal.writeln('终端已清空')
    terminal.writeln('')
  }
}

// 窗口大小调整时重新适配
const handleResize = () => {
  if (fitAddon) {
    fitAddon.fit()
  }
}

const fit = () => {
  if (fitAddon) {
    fitAddon.fit()
  }
}

// 暴露方法给父组件
defineExpose({
  write,
  writeln,
  clear: clearTerminal,
  fit
})

onMounted(() => {
  initTerminal()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  if (terminal) {
    terminal.dispose()
  }
})
</script>

<style scoped>
.terminal-wrapper {
  display: flex;
  flex-direction: column;
  height: 100%;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  overflow: hidden;
  background-color: #1e1e1e;
}

.terminal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background-color: #2d2d2d;
  border-bottom: 1px solid #3e3e3e;
}

.terminal-title {
  color: #d4d4d4;
  font-size: 14px;
  font-weight: 600;
}

.terminal-container {
  flex: 1;
  padding: 8px;
  overflow: hidden;
}

/* 覆盖 xterm 默认样式 */
.terminal-container :deep(.xterm) {
  height: 100%;
}

.terminal-container :deep(.xterm-viewport) {
  overflow-y: auto !important;
}
</style>