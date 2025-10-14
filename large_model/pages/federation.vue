<template>
  <div class="federation-container">
    <div class="page-header">
      <h1>联邦学习</h1>
    </div>

    <federated-learning source="federation" />
  </div>
</template>

<script setup>
import FederatedLearning from '~/components/FederatedLearning.vue'

definePageMeta({
  layout: 'default'
})
</script>

<style scoped>
.federation-container {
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

/* 响应式设计 */
@media (max-width: 768px) {
  .federation-container {
    padding: 10px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
}
</style>