<template>
  <div class="space-y-4">
    <div class="flex items-center justify-between">
      <h2 class="text-xl font-semibold text-white">Documents</h2>
      <button
        v-if="selectedDocumentId"
        class="px-3 py-1 text-sm rounded bg-slate-700 hover:bg-slate-600 text-white"
        @click="$emit('clearSelection')"
      >
        Clear selection
      </button>
    </div>

    <div v-if="documents.length === 0" class="text-gray-400 text-sm">
      No documents available.
    </div>

    <div class="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      <article
        v-for="doc in documents"
        :key="doc.id"
        :class="[
          'p-4 rounded-lg border transition-shadow bg-gray-900/70 border-gray-800 hover:border-purple-500/40 hover:shadow-lg',
          doc.id === selectedDocumentId ? 'border-purple-500 shadow-lg' : ''
        ]"
      >
        <div class="flex items-start justify-between mb-3">
          <h3 class="text-lg font-semibold text-white break-words">{{ doc.name }}</h3>
          <span class="text-xs uppercase tracking-wide px-2 py-1 rounded bg-purple-500/20 text-purple-200">
            {{ doc.category }}
          </span>
        </div>

        <p class="text-xs text-gray-400 mb-3">
          {{ doc.chunkCount }} chunks
          <span v-if="doc.updatedAt" class="ml-2 text-gray-500">
            Updated {{ formatDate(doc.updatedAt) }}
          </span>
        </p>

        <div v-if="doc.tags.length" class="flex flex-wrap gap-2 mb-4">
          <span
            v-for="tag in doc.tags"
            :key="tag"
            class="text-xs px-2 py-1 rounded-full bg-gray-800 text-gray-300"
          >
            #{{ tag }}
          </span>
        </div>

        <div class="flex gap-2">
          <button
            class="flex-1 px-3 py-2 rounded bg-slate-800 hover:bg-slate-700 text-white text-sm"
            @click="$emit('selectDocument', doc.id)"
          >
            View Chunks
          </button>
          <button
            class="flex-1 px-3 py-2 rounded bg-purple-600 hover:bg-purple-500 text-white text-sm"
            @click="$emit('askDocument', doc.id)"
          >
            Ask about this
          </button>
        </div>
      </article>
    </div>
  </div>
</template>

<script setup lang="ts">
interface RagDocument {
  id: string
  name: string
  category: string
  tags: string[]
  chunkCount: number
  updatedAt?: string
}

const props = defineProps<{
  documents: RagDocument[]
  selectedDocumentId: string | null
}>()

function formatDate(date?: string) {
  if (!date) return ''
  const parsed = new Date(date)
  if (Number.isNaN(parsed.getTime())) {
    return date
  }
  return parsed.toLocaleString()
}
</script>
