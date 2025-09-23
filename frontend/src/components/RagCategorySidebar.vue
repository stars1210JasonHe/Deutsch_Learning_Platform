<template>
  <aside class="w-full md:w-64 space-y-4">
    <h2 class="text-lg font-semibold text-white">Categories</h2>
    <div class="flex md:flex-col gap-3">
      <button
        v-for="category in categories"
        :key="category.id"
        @click="selectCategory(category.id)"
        :class="[
          'px-4 py-2 rounded-full transition-colors text-sm font-medium border',
          modelValue === category.id
            ? 'bg-purple-600 text-white border-purple-500 shadow'
            : 'bg-gray-800/60 text-gray-200 border-gray-700 hover:bg-gray-700/60'
        ]"
      >
        <span class="mr-2">{{ category.label }}</span>
        <span class="text-xs bg-black/40 rounded-full px-2 py-0.5">{{ category.count }}</span>
      </button>
    </div>
  </aside>
</template>

<script setup lang="ts">
interface CategoryOption {
  id: string
  label: string
  count: number
}

const props = defineProps<{
  categories: CategoryOption[]
  modelValue: string
}>()

const emit = defineEmits<{ (e: 'update:modelValue', value: string): void; (e: 'select', value: string): void }>()

const selectCategory = (id: string) => {
  emit('update:modelValue', id)
  emit('select', id)
}
</script>
