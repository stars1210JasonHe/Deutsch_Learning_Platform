<template>
  <div class="flex flex-col h-full bg-gray-950/70 border border-gray-800 rounded-lg">
    <header class="p-4 border-b border-gray-800 flex items-center justify-between">
      <div>
        <h2 class="text-lg font-semibold text-white">RAG Chat</h2>
        <p v-if="activeDocumentName" class="text-xs text-gray-400 mt-1">
          Focused on: <span class="text-purple-300">{{ activeDocumentName }}</span>
        </p>
      </div>
      <button
        class="text-sm px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 text-gray-200"
        @click="$emit('clearChat')"
      >
        Clear
      </button>
    </header>

    <div ref="scrollEl" class="flex-1 overflow-y-auto px-4 py-6 space-y-6">
      <div
        v-for="(message, idx) in messages"
        :key="idx"
        :class="[
          'max-w-3xl mx-auto rounded-lg p-4 border',
          message.role === 'user'
            ? 'bg-purple-600/20 border-purple-500/30 text-white'
            : 'bg-gray-900/70 border-gray-800 text-gray-200'
        ]"
      >
        <p class="whitespace-pre-line leading-relaxed">{{ message.content }}</p>

        <div v-if="message.sources?.length" class="mt-4 space-y-3">
          <h4 class="text-xs uppercase tracking-wide text-gray-400">Cited sources</h4>
          <div
            v-for="source in message.sources"
            :key="source.chunk_id"
            class="text-xs bg-black/30 border border-gray-800 rounded p-3"
          >
            <div class="flex justify-between text-gray-400">
              <span>{{ source.source || source.metadata?.source_name }}</span>
              <span v-if="source.score">Score: {{ source.score.toFixed(3) }}</span>
            </div>
            <div v-if="source.metadata?.page" class="text-gray-500 mt-1">
              Page {{ source.metadata.page }}
            </div>
            <p v-if="source.metadata?.content" class="italic text-gray-300 mt-2">
              {{ source.metadata.content.slice(0, 220) }}{{ source.metadata.content.length > 220 ? '…' : '' }}
            </p>
          </div>
        </div>

        <div v-if="message.usage" class="mt-2 text-[11px] text-gray-500">
          Tokens: {{ message.usage.total_tokens }} (prompt {{ message.usage.prompt_tokens }}, completion {{ message.usage.completion_tokens }})
        </div>
      </div>
    </div>

    <footer class="p-4 border-t border-gray-800">
      <form class="flex gap-3" @submit.prevent="submitQuestion">
        <input
          v-model="draft"
          type="text"
          placeholder="Ask a question about the documents…"
          class="flex-1 bg-gray-900 border border-gray-800 rounded px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-purple-500"
        />
        <button
          type="submit"
          class="px-4 py-2 rounded bg-purple-600 hover:bg-purple-500 text-sm text-white"
        >
          Ask
        </button>
      </form>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import type { ChatMessage } from '@/stores/rag'

const props = defineProps<{
  messages: ChatMessage[]
  activeDocumentName?: string | null
}>()

const emit = defineEmits<{ (e: 'submit', question: string): void; (e: 'clearChat'): void }>()

const draft = ref('')
const scrollEl = ref<HTMLDivElement | null>(null)

const submitQuestion = () => {
  if (!draft.value.trim()) return
  emit('submit', draft.value.trim())
  draft.value = ''
}

const scrollToBottom = () => {
  nextTick(() => {
    if (scrollEl.value) {
      scrollEl.value.scrollTop = scrollEl.value.scrollHeight
    }
  })
}

watch(
  () => props.messages.length,
  () => {
    scrollToBottom()
  }
)

watch(draft, (value) => {
  if (value.length === 0) return
})
</script>
