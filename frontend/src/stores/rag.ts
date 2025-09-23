import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'

export interface RagDocument {
  id: string
  name: string
  category: string
  tags: string[]
  chunkCount: number
  updatedAt?: string
}

export interface RagSource {
  chunk_id?: string
  source?: string
  score?: number
  metadata?: Record<string, any>
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  sources?: RagSource[]
  usage?: Record<string, any> | null
  createdAt: string
}

interface RagStatusResponse {
  vector_path: string
  document_count: number
  chunk_count: number
  manifest: Record<string, {
    checksum: string
    chunk_count: number
    updated_at?: string
    category?: string
    tags?: string[]
  }>
}

export const useRagStore = defineStore('rag', () => {
  const documents = ref<RagDocument[]>([])
  const selectedCategory = ref<string>('all')
  const selectedDocumentId = ref<string | null>(null)
  const isLoading = ref(false)
  const error = ref<string | null>(null)
  const chatHistory = ref<ChatMessage[]>([])

  const FALLBACK_RESPONSES = new Set([
    'i could not find supporting material for that request.',
    'i do not have enough information to answer that question.',
    'no supporting material found.'
  ])

  const categories = computed(() => {
    const counts: Record<string, number> = {}
    documents.value.forEach(doc => {
      counts[doc.category] = (counts[doc.category] || 0) + 1
    })

    return [
      { id: 'all', label: 'All Documents', count: documents.value.length },
      ...Object.entries(counts).map(([id, count]) => ({
        id,
        label: id.charAt(0).toUpperCase() + id.slice(1),
        count
      }))
    ]
  })

  const filteredDocuments = computed(() => {
    if (selectedCategory.value === 'all') {
      return documents.value
    }
    return documents.value.filter(doc => doc.category === selectedCategory.value)
  })

  const selectedDocument = computed(() => {
    if (!selectedDocumentId.value) return null
    return documents.value.find(doc => doc.id === selectedDocumentId.value) || null
  })

  const setCategory = (categoryId: string) => {
    selectedCategory.value = categoryId
  }

  const setDocument = (documentId: string | null) => {
    selectedDocumentId.value = documentId
  }

  const clearChat = () => {
    chatHistory.value = []
  }

  const fetchStatus = async () => {
    isLoading.value = true
    error.value = null
    try {
      const response = await axios.get<RagStatusResponse>('/api/rag/status')
      const manifest = response.data.manifest || {}
      documents.value = Object.entries(manifest).map(([key, value]) => {
        const pathParts = key.split('/')
        const name = pathParts[pathParts.length - 1]
        return {
          id: key,
          name,
          category: value.category || 'general',
          tags: value.tags || [],
          chunkCount: value.chunk_count,
          updatedAt: value.updated_at
        }
      })
    } catch (err: any) {
      console.error('Failed to fetch RAG status', err)
      error.value = err.response?.data?.detail || 'Failed to load RAG status'
    } finally {
      isLoading.value = false
    }
  }

  interface QueryOptions {
    filters?: Record<string, any>
    top_k?: number
    score_threshold?: number
  }

  const askQuestion = async (question: string, options: QueryOptions = {}) => {
    if (!question.trim()) return

    const payload: Record<string, any> = {
      question: question.trim()
    }

    if (options.filters) {
      payload.filters = options.filters
    }
    if (selectedDocumentId.value) {
      payload.filters = {
        ...(payload.filters || {}),
        source_path: selectedDocumentId.value
      }
    }
    payload.top_k = options.top_k ?? 8
    payload.score_threshold = options.score_threshold ?? 0.2

    chatHistory.value.push({
      role: 'user',
      content: question.trim(),
      createdAt: new Date().toISOString()
    })

    try {
      const response = await axios.post('/api/rag/query', payload)
      chatHistory.value.push({
        role: 'assistant',
        content: response.data.answer,
        sources: response.data.sources,
        usage: response.data.usage,
        createdAt: new Date().toISOString()
      })
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Query failed'
      chatHistory.value.push({
        role: 'assistant',
        content: `Sorry, I could not complete that request. ${message}`,
        createdAt: new Date().toISOString()
      })
      throw err
    }
  }

  return {
    documents,
    categories,
    filteredDocuments,
    selectedCategory,
    selectedDocument,
    selectedDocumentId,
    chatHistory,
    isLoading,
    error,
    setCategory,
    setDocument,
    clearChat,
    fetchStatus,
    askQuestion
  }
})



