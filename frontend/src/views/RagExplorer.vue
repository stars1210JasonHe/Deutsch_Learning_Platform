<template>
  <div class="grid gap-6 lg:grid-cols-[240px_1fr_400px] min-h-[calc(100vh-120px)]">
    <div class="lg:sticky top-6 h-fit">
      <RagCategorySidebar
        :categories="ragStore.categories"
        v-model="selectedCategory"
        @select="handleCategorySelect"
      />
    </div>

    <div class="space-y-6">
      <div class="flex items-center justify-between">
        <h1 class="text-2xl font-semibold text-white">Knowledge Library</h1>
        <button
          class="px-3 py-1 text-sm rounded bg-slate-800 hover:bg-slate-700 text-gray-200"
          @click="ragStore.fetchStatus"
        >
          Refresh
        </button>
      </div>

      <div v-if="ragStore.error" class="border border-red-500/40 bg-red-500/10 text-red-200 p-4 rounded">
        {{ ragStore.error }}
      </div>

      <RagDocumentCatalog
        :documents="ragStore.filteredDocuments"
        :selected-document-id="ragStore.selectedDocumentId"
        @selectDocument="handleDocumentSelect"
        @askDocument="handleAskDocument"
        @clearSelection="ragStore.setDocument(null)"
      />
    </div>

    <RagChatPanel
      :messages="ragStore.chatHistory"
      :active-document-name="ragStore.selectedDocument?.name || null"
      @submit="handleAsk"
      @clearChat="ragStore.clearChat"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRagStore } from '@/stores/rag'
import RagCategorySidebar from '@/components/RagCategorySidebar.vue'
import RagDocumentCatalog from '@/components/RagDocumentCatalog.vue'
import RagChatPanel from '@/components/RagChatPanel.vue'

const ragStore = useRagStore()

const selectedCategory = computed({
  get: () => ragStore.selectedCategory,
  set: (value: string) => ragStore.setCategory(value)
})

const handleCategorySelect = (categoryId: string) => {
  ragStore.setCategory(categoryId)
}

const handleDocumentSelect = (documentId: string) => {
  ragStore.setDocument(documentId)
}

const handleAskDocument = (documentId: string) => {
  ragStore.setDocument(documentId)
}

const handleAsk = async (question: string) => {
  if (!question.trim()) return
  try {
    await ragStore.askQuestion(question)
  } catch (err) {
    console.error('RAG query failed', err)
  }
}

onMounted(() => {
  ragStore.fetchStatus()
})
</script>
