<template>
  <div class="home-container">
    <div class="content">
      <h1 class="title">欢迎使用</h1>
      <p class="subtitle">选择您需要的功能</p>
      
      <div class="buttons-container">
        <NuxtLink to="/compression" class="feature-button">
          <div class="icon">
            <Icon name="mdi:compress" size="32" />
          </div>
          <span>模型推理</span>
        </NuxtLink>
        
        <NuxtLink to="/workflow" class="feature-button">
          <div class="icon">
            <Icon name="mdi:workflow" size="32" />
          </div>
          <span>性能评估</span>
        </NuxtLink>
        
        <NuxtLink to="/federation" class="feature-button">
          <div class="icon">
            <Icon name="mdi:server-network" size="32" />
          </div>
          <span>模型压缩</span>
        </NuxtLink>
        
        <NuxtLink to="/inference" class="feature-button">
          <div class="icon">
            <Icon name="mdi:brain" size="32" />
          </div>
          <span>联邦学习</span>
        </NuxtLink>
        
        <NuxtLink to="/models" class="feature-button">
          <div class="icon">
            <Icon name="mdi:cube-outline" size="32" />
          </div>
          <span>智能学习推理</span>
        </NuxtLink>
      </div>
    </div>
  </div>
</template>

<script setup>
definePageMeta({
  layout: 'default'
})
</script>

<style scoped>
.home-container {
  height: calc(100vh - 40px);;
  display: flex;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  /* padding: 2rem; */
}

.content {
  text-align: center;
  max-width: 800px;
  background-color: white;
  border-radius: 16px;
  padding: 3rem;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
}

.title {
  font-size: 2.5rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
  background: linear-gradient(90deg, #4776E6 0%, #8E54E9 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.subtitle {
  font-size: 1.2rem;
  color: #666;
  margin-bottom: 3rem;
}

.buttons-container {
  display: flex;
  justify-content: center;
  gap: 2rem;
  flex-wrap: wrap;
}

.feature-button {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 1.5rem;
  width: 180px;
  border-radius: 12px;
  background-color: white;
  color: #333;
  text-decoration: none;
  transition: all 0.3s ease;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);
  border: 1px solid #eaeaea;
}

.feature-button:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 20px rgba(0, 0, 0, 0.1);
  background: linear-gradient(135deg, #4776E6 0%, #8E54E9 100%);
  color: white;
}

.feature-button .icon {
  margin-bottom: 1rem;
  color: #4776E6;
  transition: all 0.3s ease;
}

.feature-button:hover .icon {
  color: white;
}

.feature-button span {
  font-size: 1.1rem;
  font-weight: 600;
}

@media (max-width: 768px) {
  .content {
    padding: 2rem;
  }
  
  .buttons-container {
    flex-direction: column;
    align-items: center;
  }
  
  .feature-button {
    width: 100%;
    max-width: 250px;
  }
}
</style>